#!/usr/bin/env python3
"""Runs as the only program in the virtual machine, see run.sh."""
import glob
import os
import socket
import struct
import subprocess
import time
import unittest

GADGETS = '/sys/kernel/config/usb_gadget'
STATE = '/sys/class/udc/dummy_udc.0/state'


def sh(cmd, check=True):
	p = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=40)
	if check and p.returncode:
		raise RuntimeError('%s: %s%s' % (cmd, p.stdout, p.stderr))
	return p.stdout.strip()


def read(path):
	with open(path) as f:
		return f.read().strip()


def wait(what, seconds=8):
	end = time.monotonic() + seconds
	while time.monotonic() < end:
		if what():
			return True
		time.sleep(0.1)
	return False


def device():
	"""what the computer sees: (product, interface classes, configured current)"""
	for path in glob.glob('/sys/bus/usb/devices/*'):
		if os.path.exists(path + '/idVendor') and read(path + '/idVendor') == '1d6b' and read(path + '/idProduct') in ('0103', '0104'):
			classes = [read(i) for i in sorted(glob.glob(path + ':*/bInterfaceClass'))]
			return read(path + '/product'), classes, read(path + '/bMaxPower')
	return None


def bus(*args):
	return sh('dbus-send --system --print-reply --dest=com.meego.usb_moded /com/meego/usb_moded com.meego.usb_moded.' + ' '.join(args))


def mode():
	return bus('mode_request').split('"')[1]


def murmur2(data):
	m, h = 0x5bd1e995, len(data)
	while len(data) >= 4:
		k = struct.unpack('<I', data[:4])[0] * m & 0xffffffff
		k = (k ^ k >> 24) * m & 0xffffffff
		h = (h * m & 0xffffffff) ^ k
		data = data[4:]
	if data:
		for i, b in enumerate(data):
			h ^= b << 8 * i
		h = h * m & 0xffffffff
	h = (h ^ h >> 13) * m & 0xffffffff
	return h ^ h >> 15


def typec(action, name):
	"""what udevd sends when something is plugged in or out of a USB-C port (libudev's format, there is no port here)"""
	props = b''.join(p.encode() + b'\0' for p in ('ACTION=' + action, 'DEVPATH=/devices/platform/tcpc/typec/port0/' + name, 'SUBSYSTEM=typec', 'SEQNUM=9999'))
	head = struct.pack('=8sIIII', b'libudev\0', socket.htonl(0xfeedcafe), 40, 40, len(props)) + struct.pack('>I', murmur2(b'typec')) + bytes(12)
	s = socket.socket(socket.AF_NETLINK, socket.SOCK_RAW, 15)
	s.sendto(head + props, (0, 2))
	s.close()


def start(cmd, log):
	return subprocess.Popen(cmd, shell=True, stdout=open('/tmp/%s.log' % log, 'w'), stderr=subprocess.STDOUT, start_new_session=True)


def port_open(ns, address):
	p = subprocess.run(['ip', 'netns', 'exec', ns, 'python3', '-c', 'import socket,sys\ns = socket.create_connection((sys.argv[1], 22), 2)\n'
		's.settimeout(3)\nsys.exit(not s.recv(9).startswith(b"SSH-2.0"))', address], capture_output=True, timeout=20)
	return p.returncode == 0


class Phone(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		os.makedirs('/run/dbus', exist_ok=True)
		sh('udevd --daemon; mkdir -p /etc/oriole-access; adduser -D tester; echo tester:tester | chpasswd; dbus-uuidgen --ensure; dbus-daemon --system --fork')
		# systemd of the phone: note what is asked for, and give the developer mode its address
		with open('/usr/bin/systemctl', 'w') as f:
			f.write('#!/bin/sh\necho "$*" >> /tmp/systemctl.log\ncase "$*" in\n"start usb-signaller-developer-mode") ip addr add 172.16.42.1/16 dev usb0; ip link set usb0 up ;;\nesac\n')
		with open('/usr/bin/busctl', 'w') as f:	# only the calls of oriole-access
			f.write('#!/bin/sh\nshift 2; [ "$1" = call ] && shift; m=$4; [ $# -gt 5 ] && a="string:$6"\ndbus-send --system --print-reply=literal --dest=$1 $2 $3.$m $a | sed \'s/^ *\\(.*\\)/s "\\1"/\'\n')
		sh('chmod 755 /usr/bin/systemctl /usr/bin/busctl')
		# usb-signaller reads the name of the board from the device tree
		sh('mkdir -p /pr/sys /pr/device-tree /pr/self; printf "google,gs101-oriole\\0google,gs101\\0" > /pr/device-tree/compatible')
		# networks: a computer on the USB cable, a computer in the Wi-Fi
		sh('ip link set lo up; ip netns add pc; ip netns add wifi; ip link add wlan0 type veth peer name w0 netns wifi; ip addr add 10.0.0.1/24 dev wlan0; ip link set wlan0 up;'
			'ip -n wifi addr add 10.0.0.2/24 dev w0; ip -n wifi link set w0 up')
		sh('mkdir -p /etc/nftables.d /var/lib/nftables')
		with open('/etc/nftables.d/50_sshd.nft', 'w') as f:	# postmarketOS: SSH and the USB cable are open
			f.write('table inet filter {\n\tchain input {\n\t\ttcp dport 22 accept\n\t\tiifname "usb*" accept\n\t}\n}\n')
		sh('nft \'flush ruleset; include "/etc/nftables.nft"\'')
		sh('ssh-keygen -A; mkdir -p /run/sshd')
		cls.sshd = start('/usr/sbin/sshd.pam -D -e', 'sshd')
		cls.boot_gadget()
		cls.start_signaller()

	@classmethod
	def boot_gadget(cls):
		"""the network gadget the initramfs of postmarketOS leaves behind"""
		g = GADGETS + '/g1'
		sh('mkdir -p {0}/strings/0x409 {0}/functions/ncm.usb0 {0}/configs/c.1/strings/0x409; cd {0}; echo 0x18d1 > idVendor; echo 0xd001 > idProduct;'
			'echo a > strings/0x409/manufacturer; echo b > strings/0x409/product; echo c > strings/0x409/serialnumber; echo d > configs/c.1/strings/0x409/configuration;'
			'ln -s {0}/functions/ncm.usb0 configs/c.1/; echo dummy_udc.0 > UDC'.format(g))
		assert wait(lambda: read(STATE) == 'configured')

	@classmethod
	def start_signaller(cls):
		cls.signaller = start('unshare -m sh -c "mount --bind /proc/sys /pr/sys; mount --rbind /pr /proc; exec /usr/bin/usb-signaller"', 'signaller')
		assert wait(lambda: 'Running udev monitor' in read('/tmp/signaller.log'), 15), read('/tmp/signaller.log')

	def setUp(self):
		sh('oriole-access developer off')

	def tearDown(self):
		warnings = sh('dmesg | grep -E "WARNING|BUG|Oops" || true')
		self.assertEqual(warnings, '')

	def pc(self):
		"""give the computer its end of the USB cable"""
		self.assertTrue(wait(lambda: any(os.path.realpath(p + '/device/driver').endswith('cdc_ncm') for p in glob.glob('/sys/class/net/*'))))
		for p in glob.glob('/sys/class/net/*'):
			if os.path.realpath(p + '/device/driver').endswith('cdc_ncm'):
				sh('ip link set %s netns pc name eth0; ip -n pc addr add 172.16.42.2/16 dev eth0; ip -n pc link set eth0 up' % os.path.basename(p))
		time.sleep(0.5)

	def test_01_after_the_start_it_only_charges(self):
		self.assertEqual(mode(), 'charging_only')
		self.assertEqual(os.listdir(GADGETS), ['usb-signaller-charging'])

	def test_02_the_computer_grants_current_and_gets_nothing_else(self):
		self.assertTrue(wait(lambda: read(STATE) == 'configured' and device() and device()[1]), sh('dmesg | tail -n 15'))
		product, classes, power = device()
		self.assertEqual((product, classes), ('USB gadget (charging)', ['03']))
		self.assertEqual(int(power.rstrip('mA')), int(read(GADGETS + '/usb-signaller-charging/configs/c.1/MaxPower')))
		self.assertEqual([p for p in glob.glob('/sys/class/net/usb*')], [])
		self.assertEqual(glob.glob('/sys/class/input/event*/device/name') and [n for n in glob.glob('/sys/class/input/event*/device/name') if 'gadget' in read(n)], [])

	def test_03_developer_mode_and_back(self):
		self.assertIn(': on', sh('oriole-access developer on'))
		self.assertEqual(mode(), 'developer_mode')
		self.pc()
		self.assertTrue(port_open('pc', '172.16.42.1'))
		sh('oriole-access developer off')
		self.assertEqual(mode(), 'charging_only')
		self.assertTrue(wait(lambda: device() and device()[1] == ['03']), sh('dmesg | tail -n 15'))

	def test_04_a_chosen_mode_ends_with_the_cable(self):
		bus('set_mode', 'string:developer_mode')
		self.assertEqual(mode(), 'developer_mode')
		typec('remove', 'port0-partner.0')	# an alternate mode, the computer is still there
		time.sleep(0.7)
		self.assertEqual(mode(), 'developer_mode')
		typec('remove', 'port0-partner')
		self.assertTrue(wait(lambda: mode() == 'charging_only'), read('/tmp/signaller.log')[-900:])

	def test_05_developer_mode_as_default_stays(self):
		sh('oriole-access developer on')
		typec('remove', 'port0-partner')
		time.sleep(1)
		self.assertEqual(mode(), 'developer_mode')
		os.killpg(self.signaller.pid, 15)
		self.signaller.wait(timeout=15)
		type(self).start_signaller()
		self.assertTrue(wait(lambda: mode() == 'developer_mode'))

	def test_06_the_hotspot_survives(self):
		sh('oriole-access developer on')
		sh('echo 1 > /proc/sys/net/ipv4/ip_forward; : > /tmp/systemctl.log')
		self.assertEqual(mode(), 'developer_mode')
		sh('oriole-access developer off')
		self.assertEqual(read('/tmp/systemctl.log'), 'stop usb-signaller-developer-mode')
		sh('echo 0 > /proc/sys/net/ipv4/ip_forward')

	def test_07_ssh_on_wifi_only_when_switched_on(self):
		self.assertTrue(wait(lambda: 'SSH-2.0' in sh('printf "" | timeout 2 nc 127.0.0.1 22 || true', False)))
		self.assertFalse(port_open('wifi', '10.0.0.1'))
		sh('nft add table inet modem_guard')	# rules of others
		sh('oriole-access ssh-wifi on')
		self.assertTrue(port_open('wifi', '10.0.0.1'))
		self.assertIn('modem_guard', sh('nft list tables'))
		sh('nft \'flush ruleset; include "/etc/nftables.nft"\'')	# restart
		self.assertTrue(port_open('wifi', '10.0.0.1'))
		sh('oriole-access ssh-wifi off')
		self.assertFalse(port_open('wifi', '10.0.0.1'))
		os.rmdir('/etc/oriole-access')	# never switched on: the folder is not there
		sh('nft \'flush ruleset; include "/etc/nftables.nft"\'')
		self.assertFalse(port_open('wifi', '10.0.0.1'))

	def test_08_ssh_wants_a_key(self):
		out = subprocess.run('ssh -o StrictHostKeyChecking=no -o PreferredAuthentications=password,keyboard-interactive -o BatchMode=yes tester@127.0.0.1 true',
			shell=True, capture_output=True, text=True, timeout=20).stderr
		self.assertIn('Permission denied (publickey)', out)
		sh('mkdir -p ~tester/.ssh; ssh-keygen -q -t ed25519 -N "" -f /root/key; cp /root/key.pub ~tester/.ssh/authorized_keys; chown -R tester ~tester/.ssh')
		self.assertEqual(sh('ssh -i /root/key -o StrictHostKeyChecking=no tester@127.0.0.1 id -un'), 'tester')

	def test_09_test_boot_switches_the_developer_mode_on(self):
		sh('touch /var/lib/oriole-test-boot')
		self.assertIn('developer mode on', sh('/usr/lib/oriole-system/oriole-test-boot'))
		self.assertEqual(mode(), 'developer_mode')

	def test_10_status(self):
		out = sh('oriole-access')
		for line in ('developer mode on the USB cable: off', 'USB port now: charging_only', 'SSH on Wi-Fi: off', 'SSH with a password: no'):
			self.assertIn(line, out)


if __name__ == '__main__':
	if unittest.main(exit=False, verbosity=2, failfast=False).result.wasSuccessful():
		print('ALL TESTS OK')
	else:
		print('TESTS FAILED\n' + sh('tail -n 30 /tmp/signaller.log /tmp/sshd.log', False))
