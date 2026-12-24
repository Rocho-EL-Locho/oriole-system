#!/bin/sh
# Do our units start without an ordering cycle? systemd breaks a cycle by leaving out a unit or a whole target.
command -v systemd-analyze > /dev/null || { echo "unit order: skipped, no systemd-analyze"; exit 0; }
P=$(cd "$(dirname "$0")/.." && pwd); D=$(mktemp -d); trap "rm -rf $D" EXIT
make -s -C "$P" install DESTDIR="$D" PREFIX=/usr > /dev/null || { echo "FAILED unit order: make install"; exit 1; }
[ -e "$D/usr/lib/systemd/system/multi-user.target.wants/oriole-suspend.service" ] || { echo "FAILED unit order: no units installed"; exit 1; }
bad=0
for t in multi-user.target oriole-charging.target; do
	c=$(SYSTEMD_UNIT_PATH=$D/usr/lib/systemd/system:/usr/lib/systemd/system systemd-analyze --man=no verify $t 2>&1 | grep -i 'cycle' | sort -u)
	[ -z "$c" ] || { echo "FAILED unit order of $t: $c"; bad=1; }
done
[ $bad = 0 ] && echo "unit order: 2 targets without a cycle"; exit $bad
