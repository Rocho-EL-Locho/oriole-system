#!/usr/bin/python3
# Tests for the pure parts of oriole-suspend: settings file and sleep balance
import contextlib
import importlib.machinery
import importlib.util
import io
import os
import tempfile
import unittest

loader = importlib.machinery.SourceFileLoader('suspend', os.path.join(os.path.dirname(__file__), '..', 'src', 'oriole-suspend'))
s = importlib.util.module_from_spec(importlib.util.spec_from_loader('suspend', loader))
loader.exec_module(s)


class Settings(unittest.TestCase):
	def setUp(self):
		folder = tempfile.TemporaryDirectory()
		self.addCleanup(folder.cleanup)
		self.folder = folder.name
		s.CONF = self.folder + '/conf'

	def test_defaults_without_file(self):
		v = s.settings()
		self.assertEqual((v['SUSPEND_AFTER_WAKEUP'], v['SUSPEND_AFTER_SCREEN_OFF']), (2, 5))
		self.assertEqual((v['SUSPEND_LATEST_AFTER_WAKEUP'], v['SUSPEND_LATEST_AFTER_SCREEN_OFF']), (20, 60))
		self.assertEqual((v['ACTIVITY_THRESHOLD'], v['SUSPEND_ON_CABLE'], v['WIFI_IN_SLEEP']), (10, 'no', 'on'))
		self.assertEqual(v['HOTSPOT_OFF_AFTER'], 600)

	def test_file_with_comments_and_quotes(self):
		with open(s.CONF, 'w') as f:
			f.write('# comment\nSUSPEND_AFTER_WAKEUP=7  # trailing\nSUSPEND_ON_CABLE="yes"\nWIFI_IN_SLEEP=off\n'
				'ACTIVITY_THRESHOLD=abc\nUNKNOWN=1\n')
		v = s.settings()
		self.assertEqual(v['SUSPEND_AFTER_WAKEUP'], 7)
		self.assertEqual(v['SUSPEND_ON_CABLE'], 'yes')
		self.assertEqual(v['WIFI_IN_SLEEP'], 'off')
		self.assertEqual(v['ACTIVITY_THRESHOLD'], 10)	# not a number: default stays
		self.assertNotIn('UNKNOWN', v)

	def test_shipped_file_matches_defaults(self):
		s.CONF = os.path.join(os.path.dirname(__file__), '..', 'config', 'oriole-suspend.conf')
		v = s.settings()
		self.assertEqual(v['SUSPEND_AFTER_WAKEUP'], 2)
		self.assertEqual(v['SUSPEND_LATEST_AFTER_SCREEN_OFF'], 60)
		self.assertEqual(v['SUSPEND_ON_CABLE'], 'no')
		self.assertEqual(v['HOTSPOT_OFF_AFTER'], 600)


class Balance(unittest.TestCase):
	def balance(self, text):
		folder = tempfile.TemporaryDirectory()
		self.addCleanup(folder.cleanup)
		s.BALANCE = folder.name + '/balance'
		if text is not None:
			with open(s.BALANCE, 'w') as f:
				f.write(text)
		return s.sleep_balance()

	def test_long_phase(self):
		self.assertEqual(self.balance('100.0 5000000 0 7300.0 4900000 0\n'),
				 ', 2.00 h, 100 mAh, avg 50.0 mA [balance 100 5000 0 7300 4900 0]')

	def test_short_phase_without_current(self):
		self.assertEqual(self.balance('100.0 5000000 0 160.0 4999000 0'),
				 ', 60 s, 1 mAh [balance 100 5000 0 160 4999 0]')

	def test_on_cable(self):
		self.assertIn(', on cable', self.balance('0.0 5000000 1 7200.0 5001000 1'))

	def test_incomplete(self):
		self.assertEqual(self.balance(None), '')
		self.assertEqual(self.balance('100.0 - 0 200.0 5000 0'), '')


class Hotspot(unittest.TestCase):
	# iw, nmcli and systemd-inhibit are small scripts; the "inhibitor" writes down when it starts and ends
	def setUp(self):
		folder = tempfile.TemporaryDirectory()
		self.addCleanup(folder.cleanup)
		self.folder = folder.name
		self.addCleanup(setattr, s, 'SHARED', s.SHARED)
		s.SHARED = self.folder + '/nm-dnsmasq-wlan*.pid'
		self.addCleanup(setattr, s, 'SPARE_FLAGS', s.SPARE_FLAGS)
		s.SPARE_FLAGS = self.folder + '/flags'
		self.addCleanup(os.environ.__setitem__, 'PATH', os.environ['PATH'])
		os.environ['PATH'] = self.folder + '/bin:' + os.environ['PATH']
		os.mkdir(self.folder + '/bin')
		self.program('iw', f'cat {self.folder}/stations')
		self.program('nmcli', f'echo "$*" >> {self.folder}/nmcli.log\n[ "$2" = down ] || printf "u-0:wlan0\\nu-1:wlan1\\n"')
		self.program('ip', f'echo "ip $*" >> {self.folder}/nmcli.log\necho 0x1002 > {self.folder}/flags')
		self.program('systemd-inhibit', f'echo on >> {self.folder}/lock\ncat\necho off >> {self.folder}/lock')
		self.stations(0)
		self.h = s.Hotspot()
		self.addCleanup(self.h.release)

	def program(self, name, text):
		with open(f'{self.folder}/bin/{name}', 'w') as f:
			f.write('#!/bin/sh\n' + text + '\n')
		os.chmod(f.name, 0o755)

	def stations(self, n):
		with open(self.folder + '/stations', 'w') as f:
			f.write('Station (address) (on wlan1)\n\tinactive time:\t10 ms\n' * n)

	def share(self, pid):
		with open(self.folder + '/nm-dnsmasq-wlan1.pid', 'w') as f:
			f.write(f'{pid}\n')

	def read(self, name):
		try:
			with open(f'{self.folder}/{name}') as f:
				return f.read().split('\n')[:-1]
		except FileNotFoundError:
			return []

	def run_until(self, start, end, off_after=600):
		with contextlib.redirect_stdout(io.StringIO()):
			for now in range(start, end, 2):
				self.h.tick(now, off_after)

	def downs(self):
		return [x for x in self.read('nmcli.log') if 'connection down' in x]

	def spare(self, up):
		with open(self.folder + '/flags', 'w') as f:
			f.write('0x1003\n' if up else '0x1002\n')

	def test_no_hotspot_no_lock(self):
		self.run_until(0, 10)
		self.assertIsNone(self.h.lock)

	def test_leftover_file_does_not_count(self):
		self.share(2 ** 22 + 1)		# above the highest possible pid
		self.run_until(0, 10)
		self.assertIsNone(self.h.iface)

	def test_lock_as_long_as_the_hotspot(self):
		self.share(os.getpid())
		self.run_until(0, 10)
		self.assertIsNone(self.h.lock.poll())
		os.remove(self.folder + '/nm-dnsmasq-wlan1.pid')
		self.run_until(10, 12)
		self.assertIsNone(self.h.lock)
		self.assertEqual(self.read('lock'), ['on', 'off'])

	def test_refused_lock_is_requested_again(self):
		self.program('systemd-inhibit', 'exit 1')
		self.share(os.getpid())
		self.run_until(0, 2)
		first = self.h.lock
		first.wait()
		self.run_until(2, 4)
		self.assertIsNot(self.h.lock, first)

	def test_off_after_ten_minutes_without_devices(self):
		self.share(os.getpid())
		self.run_until(0, 600)
		self.assertEqual(self.downs(), [])
		self.run_until(600, 612)
		self.assertEqual(self.downs(), ['connection down uuid u-1'])

	def test_device_restarts_the_time(self):
		self.share(os.getpid())
		self.run_until(0, 500)
		self.stations(1)
		self.run_until(500, 2000)
		self.stations(0)
		self.run_until(2000, 2580)
		self.assertEqual(self.downs(), [])
		self.run_until(2580, 2612)
		self.assertEqual(len(self.downs()), 1)

	def test_spare_interface_is_given_back(self):
		self.spare(True)
		self.share(os.getpid())
		self.run_until(0, 100)
		self.assertEqual(self.read('nmcli.log')[0], 'device set wlan1 autoconnect no')
		self.assertNotIn('ip link set wlan1 down', self.read('nmcli.log'))
		os.remove(self.folder + '/nm-dnsmasq-wlan1.pid')
		self.run_until(100, 114)
		self.assertNotIn('ip link set wlan1 down', self.read('nmcli.log'))
		self.run_until(114, 200)
		self.assertEqual(self.read('nmcli.log')[-2:], ['device set wlan1 managed no', 'ip link set wlan1 down'])
		self.assertEqual(self.read('nmcli.log').count('ip link set wlan1 down'), 1)

	def test_spare_interface_while_the_hotspot_starts(self):
		self.spare(True)
		self.run_until(0, 10)
		self.share(os.getpid())
		self.run_until(10, 60)
		self.assertNotIn('ip link set wlan1 down', self.read('nmcli.log'))

	def test_closed_spare_interface_is_left_alone(self):
		self.spare(False)
		self.run_until(0, 60)
		self.assertEqual(self.read('nmcli.log'), [])

	def test_never_off_with_zero_or_unknown_count(self):
		self.share(os.getpid())
		self.run_until(0, 2000, off_after=0)
		self.program('iw', 'exit 1')
		self.run_until(2000, 4000)
		self.assertEqual(self.downs(), [])


if __name__ == '__main__':
	unittest.main()
