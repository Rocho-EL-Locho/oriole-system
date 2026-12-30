#!/bin/sh
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
mount -t proc proc /proc; mount -t sysfs sys /sys; mount -t devtmpfs dev /dev; mkdir -p /dev/pts; mount -t devpts pts /dev/pts
mount -t tmpfs run /run; mount -t tmpfs tmp /tmp; mount -t configfs none /sys/kernel/config 2>/dev/null
for m in dummy_hcd libcomposite cdc_ncm nft_ct nft_reject_inet veth; do modprobe $m || echo "no module $m"; done
mount -t configfs none /sys/kernel/config 2>/dev/null
echo "== start"
NO_COLOR=1 python3 -W ignore /probe.py 2>&1
sync; echo o > /proc/sysrq-trigger; sleep 5
