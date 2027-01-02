# Changelog

## 1.14.0 (2027-01-02)

- **Changed defaults:** the USB port of the running phone only charges until you choose something else, SSH is no longer reachable over
  Wi-Fi, and it takes keys only. postmarketOS gives every computer on the cable a network connection to the phone, also while it is locked,
  and the password for SSH was the PIN of the lock screen. New `oriole-access` switches the network over USB and SSH on Wi-Fi on for good:
  **do that before the restart if you need them** (`sudo oriole-access developer on`). Without a key in
  `~/.ssh/authorized_keys` nobody gets in over SSH any more. `oriole-test-boot` switches developer mode on for
  its boot. Goes with `usb-signaller` 0.4.3-r100 from pmaports-oriole. Tried in a virtual machine with a simulated USB port, the real
  firewall and the real SSH server (`tests/usb-vm`), and on the phone: only charging at a computer, at most 500 mA, no network and no
  SSH; "Developer" in the notification "USB mode" brings the network until the cable is unplugged; no SSH over Wi-Fi.
  **Not tried on the phone: whether a running hotspot survives the switch of the USB mode, and a restart with developer mode off.**

## 1.13.0 (2026-12-31)

- New: `oriole-nfc` for NFC tags, needs a kernel with the driver (from r340) and `neard`. The phone looks for tags while the screen
  is on and unlocked. A link or the access data of a Wi-Fi network shows as a notification and is used when you tap it.
  A link shows the name of its server in plain letters, and there is no button if it tries to hide it. `oriole-nfc write` writes links
  and texts and reads them again to be sure. Needs our build of `neard`: 0.20 crashes if a tag is taken away while it is read. Tried
  in a virtual machine with neard 0.20 and a simulated NTAG215, on the phone with a bank card: found every time, also after sleep and
  next to camera and flashlight. **Reading and writing a tag is not tried on the phone yet.**
- `oriole-suspend` stays awake with a dark display while something plays or records, like Android: music, podcasts and internet calls
  were cut off by sleep after a minute at the latest, because the programs only tell PowerDevil about it, if at all. Also over
  Bluetooth. Switch: `AWAKE_WITH_SOUND`. The service runs on the phone, **whether the music goes on there is not tried yet.**
- Firefox prefers the hardware encoder for the video of internet calls, with the values it has on Android. **Not tried on the phone
  yet.**
- New dependency: `neard`.

## 1.12.0 (2026-12-25)

- `rtkit-daemon` no longer dies after a few days with many suspends. It limits its own real-time CPU time to 200 ms, and the
  kernel only resets that counter when a thread wakes up while it is real-time. rtkit goes back to normal scheduling before it
  sleeps, so the time added up over the suspends until the kernel killed it. A drop-in for `rtkit-daemon.service` leaves this one
  limit out and keeps the others; systemd also restarts the service if it fails. Load test on the phone: the old service was
  killed after 418 requests, the new one answered all 1589.

## 1.11.0 (2026-12-24)

- WiFi hotspot, tried with a second phone: `oriole-suspend` keeps the phone awake while NetworkManager shares a connection
  over WiFi (logind sleep lock, so the desktop does not suspend either), and switches the hotspot off after 10 minutes without a
  connected device like Android. New setting `HOTSPOT_OFF_AFTER`.
- `wlan1` can be used for a hotspot next to the WiFi connection; the hotspot button of Plasma picks it. Needs the
  `networkmanager` fork r104 or later and kernel r338. It is unmanaged otherwise, and `oriole-suspend` closes it again
  15 s after the hotspot has ended.
- `oriole-kernel-update` has `--help` and rejects unknown options. Before, any unknown option (also `--help`) wrote the kernel
  into the other slot and switched to it.

## 1.10.0 (2026-12-24)

- New `oriole-charge-limit`: a charge limit set in the energy settings of Plasma stays after a restart, also in the
  charging mode of the powered-off phone. Needs kernel r337 or later; on older kernels the units do nothing.

## 1.9.0 (2026-12-22)

- `oriole-upgrade --rollback` works. It looked for the old packages in the apk cache, but apk only keeps the new ones there
  and the mirrors of edge delete old versions: of 97 packages in a real plan one could have been put back. Now every
  upgrade first keeps the packages it replaces or removes, packed again from the installed files if necessary, and does not
  start if that fails. **Upgrades made with 1.8.0 or older cannot be undone.**
- The rollback undoes exactly the last upgrade. Before, it would also have removed what was installed since then, left the
  packages pinned in `/etc/apk/world` (they would never have been upgraded again) and not put a changed kernel into a slot.
- Tested on a phone: an upgrade with 119 changes in 80 s, the rollback in 27 s. Afterwards all 107,546 packaged files and the
  contents of the initramfs were the same as before the upgrade, and the phone booted from both states.
- New `make check-container`: upgrade and rollback with the real apk in a throwaway container (docker or podman).

## 1.8.0 (2026-12-22)

- `oriole-upgrade` rejects unknown options and has `--help`. Before, any unknown option (also `--help`) started a real
  upgrade.
- New `oriole-boot-log`: saves the bootloader's log of each boot, with the reset and power-off reasons of the PMICs, to
  `/var/log/oriole-boot-log` and prints the reasons to the journal. It only reads.

## 1.7.0 (2026-12-22)

- `oriole-video.js`: Firefox no longer offers AV1 and VP9 to pages that stream video (Media Source Extensions), so
  they send H.264, which the video codec decodes in hardware with kernel r331 and later. YouTube otherwise sends AV1,
  which the CPU has to decode. Playing 1080p60 H.264 in hardware takes about 740 mW (28 %) less than in software.
  Video files that exist only in AV1 do not play any more; `media.av1.enabled` in `about:config` brings them back.

## 1.6.0 (2026-12-20)

- `90-oriole-wifi.conf`: NetworkManager keeps an activated Wi-Fi connection across system sleep (`keep-on-suspend` of
  our networkmanager fork, r100 and later), as it already did for the modem. Needs that fork.
- `oriole-sleep`: the hook no longer switches WoWLAN off for 3 s after every wakeup. That trick kept NetworkManager from
  taking the "Wake-on-LAN device" down after waking, but when the phone went back to sleep within those 3 s,
  NetworkManager saw no WoWLAN and disconnected Wi-Fi (twice in ten minutes on 2026-12-20).

## 1.5.0 (2026-12-20)

- `10-oriole-keep-names.link`: the Wi-Fi and modem interfaces keep their driver names (`wlan0`, `rmnet0` …). From
  kernel r330 on, bcmdhd and cpif hang their interfaces below their device in sysfs, like mainline drivers, so that
  user space recognises a wake-up by Wi-Fi or modem as a network wake-up (PowerDevil then keeps the display off, like
  Android). Without the file systemd's default policy would rename `wlan0` to a path name. Install before kernel r330.

## 1.4.0 (2026-12-19)

- `oriole-kernel-update` also goes through the other slot when only `vendor_boot` changed (initramfs, kernel command
  line) and the kernel stayed the same, like Android, which always updates the boot images through the inactive slot.
  Before, it reported "nothing to do" as long as the kernel was unchanged.
- `oriole-upgrade` calls it after every upgrade that rebuilt the initramfs (for example a new mkinitfs hook such as
  `oriole-fde`, or a device package with a new kernel command line). Before, such an initramfs stayed in `/boot` and the
  phone kept booting the old one.

## 1.3.0 (2026-12-18)

- `oriole-kernel-update` switches slots like Android's bootctrl for gs101: besides devinfo it switches the UFS boot
  LU (`boot_lun_enabled`), otherwise the bootloader of the old boot LU kept starting the old slot; the target slot
  loses `fastboot_ok` like on Android. If the boot LU cannot be written (kernels before linux-gs101 7.3.9-r326), it
  changes nothing; if writing it fails, devinfo is restored.
- It puts back missing modules of the running kernel from the kernel package's copy, with `depmod`.
- `--status` shows the running slot, the slot for the next boot and the boot LU.

## 1.2.0 (2026-12-18)

- New `oriole-kernel-update`: kernel updates through the A/B slots. It writes the installed kernel into the inactive
  slot, verifies it and switches the slot for the next boot (three tries); the running slot stays as fallback.
- `oriole-upgrade` now accepts kernel updates and hands them to `oriole-kernel-update`.

## 1.1.0 (2026-12-18)

- New `oriole-upgrade`: safe system upgrades on postmarketOS edge. It plans with `apk upgrade --simulate`, lists
  changes to the boot chain (kernel, initramfs, systemd, udev, musl, apk, firmware, device packages), asks before
  large plans, lets apk download everything before changing anything (a package missing on the mirror stops it
  cleanly), saves the installed versions for `--rollback`, never upgrades the kernel (it must match the flashed one)
  and checks afterwards that the files needed to boot are still there. `--check` only shows the plan.

## 1.0.0 (2026-12-18)

First release as a separate repository. The system services moved out of the device package
(`device-google-oriole`, package release r70) and were translated to English: code comments, log
messages, file and service names, configuration keys. Behaviour is unchanged.

Renamed:

| Old | New |
|---|---|
| `einschlafen` (`/usr/lib/oriole/einschlafen`) | `oriole-suspend` (`/usr/lib/oriole-system/oriole-suspend`) |
| `oriole-einschlafen.service` | `oriole-suspend.service` |
| `oriole-s2idle.sleep` (`/usr/lib/systemd/system-sleep/oriole-s2idle`) | `oriole-sleep-hook` (`/usr/lib/systemd/system-sleep/oriole-sleep`) |
| `/etc/oriole-s2idle.conf` | `/etc/oriole-suspend.conf` (keys and values in English) |
| `wlan-schlafmodus` | `wifi-sleep-mode` |
| `oriole-wlan-heilung` (+ `.service`, test argument `absturz`) | `oriole-wifi-recovery` (+ `.service`, test argument `crash`) |
| `90-oriole-wlan.conf` | `90-oriole-wifi.conf` |
| `oriole-lademodus`, `oriole-lademodus-generator`, `oriole-laden.target`, `oriole-laden.service` | `oriole-charging-mode`, `oriole-charging-mode-generator`, `oriole-charging.target`, `oriole-charging.service` |
| `/etc/oriole-lademodus-aus` | `/etc/oriole-charging-mode-off` |
| `oriole-zeit` (+ `.service`, `.timer`) | `oriole-time` (+ `.service`, `.timer`) |
| `oriole-testboot` (+ `.service`), marker `/var/lib/oriole-testboot` | `oriole-test-boot` (+ `.service`), marker `/var/lib/oriole-test-boot` |
| `oriole-haptik-kal` (+ `.service`), `71-oriole-haptik.rules` | `oriole-haptics-calibration` (+ `.service`), `71-oriole-haptics.rules` |
| `tuned-ruhig` | `tuned-quiet` |
| tuned profile `oriole-sparsam` | `oriole-powersave` |
| `/run/oriole-schlaeft`, `/run/oriole-aufgewacht`, `/run/oriole-schlafbilanz` | `/run/oriole-suspending`, `/run/oriole-woke`, `/run/oriole-sleep-balance` |
| `/run/oriole-s2idle-wlan`, `-c2`, `-wowlan` | `/run/oriole-sleep-wifi`, `-c2`, `-wowlan` |
| `/run/oriole-wlan-heilung` | `/run/oriole-wifi-recovery` |
| `/run/oriole-zeit` | `/run/oriole-time` |
| `/run/oriole-lademodus`, `/run/oriole-lademodus-ende`, `/var/lib/oriole-lademodus-probe` | `/run/oriole-charging-mode`, `/run/oriole-charging-mode-end`, `/var/lib/oriole-charging-mode-probe` |
| `/var/lib/oriole/haptik.cal` | `/var/lib/oriole/haptics.cal` |
| `ORIOLE_TESTBOOT_{MARKE,UDC,UPTIME,FRIST}` | `ORIOLE_TEST_BOOT_{MARKER,UDC,UPTIME,TIMEOUT}` |

Programs that lived in `/usr/lib/oriole/` and `/usr/libexec/` are all installed to `/usr/lib/oriole-system/` now.
Log messages and configuration keys are English; `[Bilanz …]` in the "woke up" line is now `[balance …]` and the
decimal separator of the sleep balance is a dot.
- `oriole-haptics-calibration` takes over the existing copy `/var/lib/oriole/haptik.cal` (now `haptics.cal`) and reads
  the factory calibration with `debugfs` when `persist` is already mounted read-write by another service.
