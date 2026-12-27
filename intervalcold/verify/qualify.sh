#!/bin/bash
set -euo pipefail
# arguments: final experiment root, variant, native ROM, data root, primary or heldout
F="$1";N="$2";ROM="$3";D="$4";MODE="$5";Q="$F/qualification-$N";if [ "$MODE" = heldout ];then Q="$F/heldout-$N";fi
C="$F/native-$N/control.nes";W="${OWNER_WAD:-doom-box.zip}";FB="${V31G_GENERATED:-planematerial-final/floor-final}";V36="${V36_GENERATED:-hardwarecolumn-final}";V35="${V35_GENERATED:-portalbatch-final}"
mkdir -p "$Q"
if [ ! -s "$Q/long.pad" ];then
 :>"$Q/initial.pad";if [ "$MODE" = primary ];then P=0;WAY=hardwarecolumn/evidence/primary-waypoints.txt;[ -e "$WAY" ]||WAY="$V36/qualification-translation/waypoints.txt";else P=37;WAY=hardwarecolumn/evidence/heldout-waypoints.txt;[ -e "$WAY" ]||WAY="$V36/heldout-translation/waypoints.txt";fi
 MAX_FRAMES=8000 PARK_YAW="$P" RAYDUMP="$Q/long-pilot-ram.bin" tools/headless-fullram "$ROM" "$Q/initial.pad" "$Q/long-pilot.csv" no "$WAY" "$Q/long.pad" >"$Q/long-pilot.log" 2>&1
 RAYDUMP="$Q/long-fce-ram.bin" tools/fce-headless-fullram "$ROM" "$Q/long.pad" "$Q/long-fce.csv" no >"$Q/long-fce.log" 2>&1
 CYCLES=1 tools/verifycycle "$ROM" "$Q/long.pad" "$Q/long-cycle.csv" no >"$Q/long-cycle.log" 2>&1
 python3 hardwarecolumn/verify/timing_audit.py "$F/timing-$N" "$Q" "$Q/native-timing.json" >"$Q/timing-summary.log"
 python3 hardwarecolumn/verify/native_direct_audit.py "$Q" "$ROM" "$D" "$V36/study4" "$V36/vocab-sparse" "$V35/path8" "$V35/data-fast" "$Q/native-direct-audit.json" >"$Q/native-direct-audit.log"
fi
for c in pilot fce; do
 python3 segmentview/verify/matched_pads.py "$Q/long-$c.csv" "$Q/matched-$c.pad"
 if [ "$c" = pilot ];then TOOL=tools/headless-fullram;else TOOL=tools/fce-headless-fullram;fi
 RAYDUMP="$Q/matched-$c-control-ram.bin" "$TOOL" "$C" "$Q/matched-$c.pad" "$Q/matched-$c-control.csv" no >"$Q/matched-$c-control.log" 2>&1
done
python3 segmentview/verify/world_cadence.py "$Q" "$Q/world-cadence.json" >"$Q/world-cadence.log"
python3 portalbatch/verify/source_collision.py "$W" "$Q" "$Q/source-collision.json" >"$Q/source-collision.log"
if [[ "$N" == scripts* || "$N" == plane ]];then
 python3 intervalcold/verify/plane_parity.py "$Q" "$ROM" "$D/layout.json" "$V36/vocab-sparse" "$FB" "$Q/plane-parity.json" >"$Q/plane-parity.log"
fi
python3 intervalcold/verify/native_source_audit.py "$Q" "$C" "$ROM" "$FB" "$Q/source-audit" --stride 7 --wad "$W" --label "V37 $N $MODE" --layout "$D/layout.json" >"$Q/source-audit.log"
