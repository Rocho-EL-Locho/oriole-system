#!/bin/sh
# USB port, firewall and SSH of the locked phone, tried in a virtual machine: dummy_hcd plays the USB port and the computer.
#   tests/usb-vm/run.sh <usb-signaller source folder>
# Needs docker, qemu with KVM and a kernel with dummy_hcd (CONFIG_USB_DUMMY_HCD, Arch has it). Touches nothing on this computer.
set -eu
here=$(cd "$(dirname "$0")" && pwd); repo=$(cd "$here/../.." && pwd); src=${1:?usb-signaller source folder}
k=${KERNEL:-$(uname -r)}; mods=/usr/lib/modules/$k
t=$(mktemp -d "${TMPDIR:-/tmp}/usb-vm.XXXXXX"); trap 'chmod -R u+w "$t"; rm -rf "$t"' EXIT
docker build -q --build-context signaller="$src" -t oriole-usb-vm "$here" > "$t/image"
c=$(docker create oriole-usb-vm); mkdir "$t/root"
docker export "$c" | tar x -C "$t/root" --exclude='dev/*'; docker rm "$c" >/dev/null
make -s -C "$repo" install DESTDIR="$t/root" >/dev/null
install -m755 "$here/init.sh" "$t/root/vm-init"; cp "$here/probe.py" "$t/root/probe.py"
for m in $(for n in dummy_hcd usb_f_hid usb_f_ncm libcomposite cdc_ncm nft_ct nft_reject_inet veth; do
	modprobe -S "$k" --show-depends $n | awk '$1 == "insmod" { print $2 }'; done | sort -u); do install -Dm644 "$m" "$t/root/lib/modules/${m#*/lib/modules/}"; done
cp "$mods"/modules.order "$mods"/modules.builtin* "$t/root/lib/modules/$k/"; docker run --rm -v "$(cd "$t/root/lib/modules" && pwd -P)":/lib/modules -u "$(id -u)" oriole-usb-vm depmod "$k"
(cd "$t/root" && find . | cpio -o -H newc --quiet -R 0:0 | gzip -1) > "$t/initrd"
timeout 120 qemu-system-x86_64 -accel kvm -cpu host -m 1536 -smp 2 -nographic -no-reboot -nic none -kernel "$mods/vmlinuz" -initrd "$t/initrd" \
	-append "console=ttyS0 quiet loglevel=4 rdinit=/vm-init panic=-1" < /dev/null > "$t/log" 2>&1 || true
tr -d '\r' < "$t/log" | sed -n '/^== start/,$p'
grep -q "ALL TESTS OK" "$t/log"
