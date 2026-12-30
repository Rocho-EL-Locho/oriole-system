#!/bin/sh
# Tests for src/oriole-access with stand-ins for busctl and nft. The rules and the USB service itself: see tests/usb-vm.
#   sh tests/test-access.sh
set -u
R="$(cd "$(dirname "$0")/.." && pwd)"
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
fail=0
check() { n=$1; shift; if "$@"; then echo "ok   $n"; else echo "FAIL $n"; fail=1; fi; }
has() { grep -qF -- "$2" "$1"; }

mkdir "$T/bin"
cat > "$T/bin/busctl" <<EOF
#!/bin/sh
echo "busctl \$*" >> "$T/calls"
[ -e "$T/no-usb" ] && exit 1
case "\$*" in *mode_request*) echo 's "charging_only"' ;; *) echo 's "ok"' ;; esac
EOF
cat > "$T/bin/nft" <<EOF
#!/bin/sh
echo "nft \$*" >> "$T/calls"; cat >> "$T/calls"
[ ! -e "$T/no-nft" ]
EOF
chmod 755 "$T/bin/busctl" "$T/bin/nft"
export PATH="$T/bin:$PATH" ORIOLE_ACCESS_USB="$T/etc/usb/90.toml" ORIOLE_ACCESS_WIFI="$T/etc/access/ssh-wifi.nft" ORIOLE_ACCESS_RULES="$T/rules.nft" ORIOLE_ACCESS_ROOT=0
run() { : > "$T/calls"; sh "$R/src/oriole-access" "$@" > "$T/out" 2>&1; rc=$?; }

run
check "status: off by default" has "$T/out" "developer mode on the USB cable: off"
check "status: mode of the port" has "$T/out" "USB port now: charging_only"
check "status: no Wi-Fi" has "$T/out" "SSH on Wi-Fi: off"

run developer on
check "developer on: exit status" [ $rc -eq 0 ]
check "developer on: file" has "$T/etc/usb/90.toml" 'default_mode="developer_mode"'
check "developer on: right away" has "$T/calls" "set_mode s developer_mode"
run
check "status: on" has "$T/out" "developer mode on the USB cable: on"
run developer off
check "developer off: file gone" [ ! -e "$T/etc/usb/90.toml" ]
check "developer off: right away" has "$T/calls" "set_mode s charging_only"
run developer off
check "developer off twice" [ $rc -eq 0 ]

touch "$T/no-usb"
run developer on
check "without usb-signaller: still set" has "$T/etc/usb/90.toml" developer_mode
check "without usb-signaller: says so" has "$T/out" "after the next restart"
run status
check "without usb-signaller: status works" [ $rc -eq 0 ]

run ssh-wifi on
check "ssh-wifi on: file" has "$T/etc/access/ssh-wifi.nft" "tcp dport 22 accept"
check "ssh-wifi on: only our own table" has "$T/calls" "delete table inet oriole_access"
check "ssh-wifi on: never flushes the rest" sh -c "! grep -q 'flush ruleset' '$T/calls'"
run ssh-wifi off
check "ssh-wifi off: file gone" [ ! -e "$T/etc/access/ssh-wifi.nft" ]
touch "$T/no-nft"
run ssh-wifi on
check "firewall refuses: exit status" [ $rc -ne 0 ]
rm "$T/no-nft"

for args in "developer" "developer maybe" "ssh-wifi" "ssh-wifi on now" "wifi on" "status now"; do
	run $args
	check "refuses '$args'" [ $rc -eq 2 ]
	check "'$args' changes nothing" [ ! -s "$T/calls" ]
done
ORIOLE_ACCESS_ROOT=1000 run developer on
check "not without root" [ $rc -eq 1 ]
check "not without root: nothing done" [ ! -s "$T/calls" ]

[ $fail -eq 0 ] && echo "ALL TESTS OK" || { echo "TESTS FAILED"; exit 1; }
