#!/bin/sh
# oriole-charge-limit with a copy of the two sysfs files
P=$(cd "$(dirname "$0")/.." && pwd)/src/oriole-charge-limit; D=$(mktemp -d); trap "rm -rf $D" EXIT
export ORIOLE_BATTERY=$D/battery ORIOLE_CHARGE_LIMIT_FILE=$D/limit
S=$D/battery/charge_control_start_threshold; E=$D/battery/charge_control_end_threshold
n=0; bad=0
is() { n=$((n + 1)); [ "$2" = "$3" ] || { echo "FAILED $1: \"$2\" instead of \"$3\""; bad=1; }; }
now() { echo "$(cat $S)/$(cat $E)"; }
boot() { echo 0 > $S; echo 100 > $E; sh $P restore > /dev/null 2>&1; r=$?; }

sh $P restore > /dev/null; is "old kernel, restore" $? 0
sh $P save > /dev/null; is "old kernel, save" "$? $(ls $D)" "0 "
mkdir $D/battery
boot; is "nothing saved" "$r $(now)" "0 0/100"
echo 80 > $E; sh $P save > /dev/null; is "saved" "$? $(cat $D/limit)" "0 0 80"
boot; is "restored" "$r $(now)" "0 0/80"
echo 70 > $S; sh $P save > /dev/null; boot; is "with start" "$r $(now)" "0 70/80"
i=$(ls -i $D/limit); sh $P save > /dev/null; is "unchanged, not written again" "$(ls -i $D/limit)" "$i"
echo 100 > $E; echo 0 > $S; sh $P save > /dev/null; boot; is "limit removed" "$r $(now) $(cat $D/limit)" "0 0/100 0 100"
for x in "" "80" "0 0" "0 101" "101 100" "-1 80" "a 80" "0 80 5" "0 0080" "0 80; reboot"; do
	echo "$x" > $D/limit; boot; is "damaged: \"$x\"" "$r $(now)" "1 0/100"
done
sh $P nonsense > /dev/null 2>&1; is "unknown command" $? 2
is "no leftovers" "$(ls $D | tr "\n" " ")" "battery limit "
[ $bad = 0 ] && echo "charge limit: $n tests passed"; exit $bad
