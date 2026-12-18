# Changelog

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
