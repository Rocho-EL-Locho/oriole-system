# oriole-system - system services for the Pixel 6 (google-oriole)
PREFIX     ?= /usr
SYSCONFDIR ?= /etc
LIBDIR     ?= $(PREFIX)/lib
PROGDIR     = $(LIBDIR)/oriole-system
UNITDIR     = $(LIBDIR)/systemd/system

I755 = install -Dm755
I644 = install -Dm644

.PHONY: all install check check-container

all:
	@echo "nothing to build; use 'make install DESTDIR=...' or 'make check'"

install:
	# programs
	$(I755) src/oriole-suspend                   $(DESTDIR)$(PROGDIR)/oriole-suspend
	$(I755) src/oriole-upgrade                   $(DESTDIR)$(PREFIX)/bin/oriole-upgrade
	$(I755) src/oriole-kernel-update             $(DESTDIR)$(PREFIX)/bin/oriole-kernel-update
	$(I755) src/wifi-sleep-mode                  $(DESTDIR)$(PROGDIR)/wifi-sleep-mode
	$(I755) src/oriole-wifi-recovery             $(DESTDIR)$(PROGDIR)/oriole-wifi-recovery
	$(I755) src/oriole-charging-mode             $(DESTDIR)$(PROGDIR)/oriole-charging-mode
	$(I755) src/oriole-time                      $(DESTDIR)$(PROGDIR)/oriole-time
	$(I755) src/oriole-test-boot                 $(DESTDIR)$(PROGDIR)/oriole-test-boot
	$(I755) src/oriole-mark-boot-successful      $(DESTDIR)$(PROGDIR)/oriole-mark-boot-successful
	$(I755) src/oriole-boot-log                  $(DESTDIR)$(PROGDIR)/oriole-boot-log
	$(I755) src/oriole-charge-limit              $(DESTDIR)$(PROGDIR)/oriole-charge-limit
	$(I755) src/oriole-haptics-calibration       $(DESTDIR)$(PROGDIR)/oriole-haptics-calibration
	$(I755) src/tuned-quiet                      $(DESTDIR)$(PROGDIR)/tuned-quiet
	$(I644) config/tuned-ppd.conf                $(DESTDIR)$(PROGDIR)/tuned-ppd.conf
	$(I755) src/oriole-nfc                       $(DESTDIR)$(PREFIX)/bin/oriole-nfc
	$(I755) src/oriole-access                    $(DESTDIR)$(PREFIX)/bin/oriole-access
	$(I755) src/oriole-sleep-hook                $(DESTDIR)$(LIBDIR)/systemd/system-sleep/oriole-sleep
	$(I755) src/oriole-charging-mode-generator   $(DESTDIR)$(LIBDIR)/systemd/system-generators/oriole-charging-mode-generator
	# units
	$(I644) systemd/oriole-suspend.service              $(DESTDIR)$(UNITDIR)/oriole-suspend.service
	$(I644) systemd/oriole-mark-boot-successful.service $(DESTDIR)$(UNITDIR)/oriole-mark-boot-successful.service
	$(I644) systemd/oriole-boot-log.service             $(DESTDIR)$(UNITDIR)/oriole-boot-log.service
	$(I644) systemd/oriole-wifi-recovery.service        $(DESTDIR)$(UNITDIR)/oriole-wifi-recovery.service
	$(I644) systemd/oriole-test-boot.service            $(DESTDIR)$(UNITDIR)/oriole-test-boot.service
	$(I644) systemd/oriole-haptics-calibration.service  $(DESTDIR)$(UNITDIR)/oriole-haptics-calibration.service
	$(I644) systemd/oriole-charging.service             $(DESTDIR)$(UNITDIR)/oriole-charging.service
	$(I644) systemd/oriole-charging.target              $(DESTDIR)$(UNITDIR)/oriole-charging.target
	$(I644) systemd/oriole-charge-limit.service         $(DESTDIR)$(UNITDIR)/oriole-charge-limit.service
	$(I644) systemd/oriole-charge-limit-save.path       $(DESTDIR)$(UNITDIR)/oriole-charge-limit-save.path
	$(I644) systemd/oriole-charge-limit-save.service    $(DESTDIR)$(UNITDIR)/oriole-charge-limit-save.service
	$(I644) systemd/oriole-time.service                 $(DESTDIR)$(UNITDIR)/oriole-time.service
	$(I644) systemd/oriole-time.timer                   $(DESTDIR)$(UNITDIR)/oriole-time.timer
	$(I644) systemd/oriole-nfc.service                  $(DESTDIR)$(LIBDIR)/systemd/user/oriole-nfc.service
	mkdir -p $(DESTDIR)$(LIBDIR)/systemd/user/graphical-session.target.wants
	ln -sf ../oriole-nfc.service $(DESTDIR)$(LIBDIR)/systemd/user/graphical-session.target.wants/oriole-nfc.service
	# configuration
	$(I644) config/50-oriole-usb.toml            $(DESTDIR)$(LIBDIR)/usb-signaller/usb-signaller.toml.d/50-oriole.toml
	$(I644) config/40_oriole_ssh.nft             $(DESTDIR)$(SYSCONFDIR)/nftables.d/40_oriole_ssh.nft
	$(I644) config/40-oriole-keys-only.conf      $(DESTDIR)$(SYSCONFDIR)/ssh/sshd_config.d/40-oriole-keys-only.conf
	$(I644) config/90-oriole-nfc.rules           $(DESTDIR)$(LIBDIR)/udev/rules.d/90-oriole-nfc.rules
	$(I644) config/oriole-nfc-dbus.conf          $(DESTDIR)$(PREFIX)/share/dbus-1/system.d/oriole-nfc.conf
	$(I644) config/neard-oriole.conf             $(DESTDIR)$(UNITDIR)/neard.service.d/50-oriole.conf
	$(I644) config/oriole-suspend.conf           $(DESTDIR)$(SYSCONFDIR)/oriole-suspend.conf
	$(I644) config/90-google-oriole-suspend.conf $(DESTDIR)$(LIBDIR)/systemd/sleep.conf.d/90-google-oriole-suspend.conf
	$(I644) config/90-oriole-wakeup.rules        $(DESTDIR)$(LIBDIR)/udev/rules.d/90-oriole-wakeup.rules
	$(I644) config/71-oriole-haptics.rules       $(DESTDIR)$(LIBDIR)/udev/rules.d/71-oriole-haptics.rules
	$(I644) config/90-oriole-wifi.conf           $(DESTDIR)$(LIBDIR)/NetworkManager/conf.d/90-oriole-wifi.conf
	$(I644) config/10-oriole-keep-names.link     $(DESTDIR)$(LIBDIR)/systemd/network/10-oriole-keep-names.link
	$(I644) config/90-oriole-resolved.conf       $(DESTDIR)$(LIBDIR)/systemd/resolved.conf.d/90-oriole.conf
	$(I644) config/50-oriole-watchdog.conf       $(DESTDIR)$(LIBDIR)/systemd/system.conf.d/50-oriole-watchdog.conf
	$(I644) config/90-oriole-panic.conf          $(DESTDIR)$(LIBDIR)/sysctl.d/90-oriole-panic.conf
	$(I644) config/tuned-oriole.conf             $(DESTDIR)$(UNITDIR)/tuned.service.d/50-oriole.conf
	$(I644) config/rtkit-oriole.conf             $(DESTDIR)$(UNITDIR)/rtkit-daemon.service.d/50-oriole.conf
	$(I644) config/tuned-ppd-oriole.conf         $(DESTDIR)$(UNITDIR)/tuned-ppd.service.d/50-oriole.conf
	$(I644) config/oriole-powersave.conf         $(DESTDIR)$(LIBDIR)/tuned/profiles/oriole-powersave/tuned.conf
	$(I644) config/oriole-video.js               $(DESTDIR)$(LIBDIR)/firefox-esr/defaults/pref/oriole-video.js
	$(I644) config/oriole-video.js               $(DESTDIR)$(LIBDIR)/firefox/defaults/pref/oriole-video.js
	# enable the services (wants symlinks)
	mkdir -p $(DESTDIR)$(UNITDIR)/multi-user.target.wants $(DESTDIR)$(UNITDIR)/timers.target.wants $(DESTDIR)$(UNITDIR)/oriole-charging.target.wants
	ln -sf ../oriole-charge-limit.service         $(DESTDIR)$(UNITDIR)/multi-user.target.wants/oriole-charge-limit.service
	ln -sf ../oriole-charge-limit.service         $(DESTDIR)$(UNITDIR)/oriole-charging.target.wants/oriole-charge-limit.service
	ln -sf ../oriole-charge-limit-save.path       $(DESTDIR)$(UNITDIR)/multi-user.target.wants/oriole-charge-limit-save.path
	ln -sf ../oriole-mark-boot-successful.service $(DESTDIR)$(UNITDIR)/multi-user.target.wants/oriole-mark-boot-successful.service
	ln -sf ../oriole-boot-log.service             $(DESTDIR)$(UNITDIR)/multi-user.target.wants/oriole-boot-log.service
	ln -sf ../oriole-suspend.service              $(DESTDIR)$(UNITDIR)/multi-user.target.wants/oriole-suspend.service
	ln -sf ../oriole-wifi-recovery.service        $(DESTDIR)$(UNITDIR)/multi-user.target.wants/oriole-wifi-recovery.service
	ln -sf ../oriole-test-boot.service            $(DESTDIR)$(UNITDIR)/multi-user.target.wants/oriole-test-boot.service
	ln -sf ../oriole-time.timer                   $(DESTDIR)$(UNITDIR)/timers.target.wants/oriole-time.timer
	# gvfs asks for an iPhone every second otherwise
	mkdir -p $(DESTDIR)$(SYSCONFDIR)/systemd/user
	ln -sf /dev/null $(DESTDIR)$(SYSCONFDIR)/systemd/user/gvfs-afc-volume-monitor.service

check:
	for f in src/oriole-sleep-hook src/oriole-haptics-calibration src/oriole-charging-mode-generator \
		src/oriole-time src/oriole-test-boot src/oriole-mark-boot-successful src/oriole-charge-limit src/oriole-access; do sh -n $$f || exit 1; done
	for f in src/oriole-suspend src/oriole-upgrade src/oriole-kernel-update src/wifi-sleep-mode src/oriole-wifi-recovery src/oriole-charging-mode src/tuned-quiet src/oriole-boot-log \
		tests/*.py; do python3 -I -c 'import ast, sys; ast.parse(open(sys.argv[1]).read(), sys.argv[1])' $$f || exit 1; done
	sh tests/test-mark-boot-successful.sh
	sh tests/test-test-boot.sh
	sh tests/test-charge-limit.sh
	sh tests/test-access.sh
	sh tests/test-unit-order.sh
	python3 tests/test_oriole_suspend.py
	python3 tests/test_wifi_recovery.py
	python3 -W ignore tests/test_nfc.py
	python3 tests/test_oriole_upgrade.py
	python3 tests/test_kernel_update.py
	python3 tests/test_boot_log.py

# upgrade and rollback with the real apk; needs docker (or CONTAINER=podman) and network
check-container:
	tests/container/rollback.sh $(or $(CONTAINER),docker)
