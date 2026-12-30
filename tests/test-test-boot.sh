#!/bin/sh
# Tests for src/oriole-test-boot, paths overridden (the reboot path is not exercised).
#   sh tests/test-test-boot.sh
set -u
R="$(cd "$(dirname "$0")/.." && pwd)"
S="$R/src/oriole-test-boot"
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
fail=0
check() { n=$1; shift; if "$@"; then echo "ok   $n"; else echo "FAIL $n"; fail=1; fi; }

export ORIOLE_TEST_BOOT_MARKER="$T/marker" ORIOLE_TEST_BOOT_UDC="$T/udc" ORIOLE_TEST_BOOT_UPTIME="$T/uptime"
mkdir -p "$T/udc/a"; echo "10.5 20.1" > "$T/uptime"
# usb-signaller answers only the second time, as if it was still starting
cat > "$T/busctl" <<EOF
#!/bin/sh
echo "\$*" >> "$T/calls"; [ "\$(wc -l < "$T/calls")" -ge 2 ]
EOF
chmod 755 "$T/busctl"; export ORIOLE_TEST_BOOT_BUSCTL="$T/busctl"

# 1. without a marker: exit 0 at once, silent
out=$(sh "$S"); rc=$?
check "1 exit status 0" [ $rc -eq 0 ]
check "1 silent" [ -z "$out" ]
check "1 USB port untouched" [ ! -e "$T/calls" ]

# 2. marker and configured gadget: marker deleted once, "USB set up"
touch "$T/marker"; echo configured > "$T/udc/a/state"
out=$(sh "$S"); rc=$?
check "2 exit status 0" [ $rc -eq 0 ]
check "2 message" sh -c "echo \"$out\" | grep -q 'oriole-test-boot: USB set up'"
check "2 marker deleted" [ ! -e "$T/marker" ]
check "2 developer mode" sh -c "echo \"$out\" | grep -q 'developer mode on'"
check "2 asked again" sh -c "tail -1 '$T/calls' | grep -q 'set_mode s developer_mode'"

[ $fail -eq 0 ] && echo "ALL TESTS OK" || { echo "TESTS FAILED"; exit 1; }
