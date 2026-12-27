#!/bin/bash
# From parent repo root after earlier source-only V30/V31G/V34/V35 builds.
set -euo pipefail
[ "$#" = 7 ] || { echo "usage: $0 OWNER_WAD V31G_ROM V30_GENERATED V31G_GENERATED V34_ROOT V35_ROOT OUT";exit 2; }
WAD="$(realpath "$1")"; ROM="$(realpath "$2")"; GB="$(realpath "$3")"; FB="$(realpath "$4")"; V34="$(realpath "$5")"; V35="$(realpath "$6")"; O="$(realpath -m "$7")"; ROOT="$PWD"; mkdir -p "$O/timing"
export OPENBLAS_NUM_THREADS=2
P="$V35/path8"; D="$V35/data-fast"; L="$V34/data-factored/layout.json"
python3 hardwarecolumn/src/study_columns.py "$P" "$D" "$L" "$O/study4" --step 4 >"$O/study4.log"
for b in 2 3 4; do python3 hardwarecolumn/src/make_vocabulary.py "$O/study4" "$P" "$D" "$O/vocab$b" --phase-bits "$b" >"$O/vocab$b.log"; done
V="$O/vocab-sparse"; python3 hardwarecolumn/src/make_vocabulary.py "$O/study4" "$P" "$D" "$V" --sparse >"$O/vocab-sparse.log"
for spec in 'uncached native_direct_uncached.s -' 'radialcache native_direct_radialcache.s -' 'directcache native_completecache.s -' 'hybrid native_hybrid_warm.s native_cold_uncached.s' 'translation native_direct.s native_cold.s'; do
 set -- $spec; N="$1"; ASM="$2"; COLD="$3"; B="$O/data-$N"
 python3 hardwarecolumn/src/pack_direct.py "$P" "$D" "$O/study4" "$V" "$B" >"$O/$N-pack.log"
 cat >"$B/native.cfg" <<'CFG'
MEMORY { B: start=$8000,size=$2000,file=%O,fill=yes,fillval=$ff; }
SEGMENTS { CODE: load=B,type=ro,align=$100; }
CFG
 (cd "$B";ca65 -I . "$ROOT/hardwarecolumn/src/$ASM" -o renderer.o -l renderer.lst;ld65 -C native.cfg renderer.o -o renderer.bin -m renderer.map)
 flags=()
 if [ "$COLD" != "-" ]; then
  (cd "$B";ca65 -I . "$ROOT/hardwarecolumn/src/$COLD" -o cold.o -l cold.lst;ld65 -C native.cfg cold.o -o bank-104.bin -m cold.map)
  python3 - "$B/layout.json" <<'PY'
import json,sys
p=sys.argv[1];r=json.load(open(p));assert 104 not in r['allocated_banks'];r['allocated_banks'].append(104);r['allocated_bytes']+=8192;r['cold_physical_pose_bank']=104;open(p,'w').write(json.dumps(r,indent=2))
PY
  flags=(--cold-bank 104)
 fi
 python3 hardwarecolumn/src/patch_direct.py "$ROM" "$B" "$V34/labels.lbl" "$O/native-$N" "${flags[@]}" >"$O/$N-rom.log"
 python3 - "$O/native-$N/segment.nes" "$ROOT/hardwarecolumn/evidence/rom-$N.json" <<'PY'
import hashlib,json,sys
h=hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest();assert h==json.load(open(sys.argv[2]))['candidate_sha256'],h
print(h,sys.argv[1])
PY
done
for spec in 'uncached sparse' 'radialcache cache' 'directcache direct' 'hybrid hybrid'; do
 set -- $spec;N="$1";tag="$2"
 for k in gate turn; do
  CYCLES=1 tools/verifycycle "$O/native-$N/segment.nes" "$V34/inputs/$k.pad" "$O/timing/$tag-$k.csv" no >"$O/timing/$tag-$k.log" 2>&1
 done
done
runroute(){
 local n="$1" q="$2" route="$3" park="$4";mkdir -p "$q";:>"$q/initial.pad";cp "$route" "$q/waypoints.txt"
 local rom="$O/native-$n/segment.nes" control="$O/native-$n/control.nes"
 MAX_FRAMES=8000 PARK_YAW="$park" RAYDUMP="$q/long-pilot-ram.bin" tools/headless-fullram "$rom" "$q/initial.pad" "$q/long-pilot.csv" no "$route" "$q/long.pad" >"$q/long-pilot.log" 2>&1
 RAYDUMP="$q/long-fce-ram.bin" tools/fce-headless-fullram "$rom" "$q/long.pad" "$q/long-fce.csv" no >"$q/long-fce.log" 2>&1
 CYCLES=1 tools/verifycycle "$rom" "$q/long.pad" "$q/long-cycle.csv" no >"$q/long-cycle.log" 2>&1
 python3 segmentview/verify/matched_pads.py "$q/long-pilot.csv" "$q/matched-pilot.pad"
 python3 segmentview/verify/matched_pads.py "$q/long-fce.csv" "$q/matched-fce.pad"
 RAYDUMP="$q/matched-pilot-control-ram.bin" tools/headless-fullram "$control" "$q/matched-pilot.pad" "$q/matched-pilot-control.csv" no >"$q/matched-pilot-control.log" 2>&1
 RAYDUMP="$q/matched-fce-control-ram.bin" tools/fce-headless-fullram "$control" "$q/matched-fce.pad" "$q/matched-fce-control.csv" no >"$q/matched-fce-control.log" 2>&1
 python3 segmentview/verify/world_cadence.py "$q" "$q/world-cadence.json"
 python3 hardwarecolumn/verify/timing_audit.py "$O/timing" "$q" "$q/native-timing.json"
 python3 portalbatch/verify/source_collision.py "$WAD" "$q" "$q/source-collision.json"
 python3 hardwarecolumn/verify/native_direct_audit.py "$q" "$rom" "$O/data-$n" "$O/study4" "$V" "$P" "$D" "$q/native-direct-audit.json"
}
for N in hybrid translation; do
 Q="$O/qualification-$N";runroute "$N" "$Q" "$ROOT/hardwarecolumn/evidence/primary-waypoints.txt" 0
 python3 hardwarecolumn/verify/native_source_audit.py "$Q" "$O/native-$N/control.nes" "$O/native-$N/segment.nes" "$FB" "$Q/source-audit" --stride 7 --wad "$WAD" --label "V36 $N" --layout "$O/data-$N/layout.json"
done
runroute translation "$O/heldout-translation" "$ROOT/hardwarecolumn/evidence/heldout-waypoints.txt" 37
python3 hardwarecolumn/verify/native_video.py "$O/native-translation/segment.nes" "$O/qualification-translation/long.pad" "$O/qualification-translation/long-pilot.csv" "$O/qualification-translation/media" --label "V36 HARDWARE-DIRECT" --filename "Nesdoom-v36-hardware-direct-native.mp4"
python3 hardwarecolumn/verify/dirty_distribution.py "$V35/qualification-fast" "$V35/native-fast/segment.nes" "$FB" "$O/dirty-distribution.json"
python3 hardwarecolumn/verify/plane_vocabulary_bound.py "$P" "$O/study4" "$V" "$ROM" "$GB" "$FB" "$O/data-translation/layout.json" "$O/common-plane-capacity.json"
python3 hardwarecolumn/verify/matched_gallery.py "$WAD" "$O/qualification-translation" "$O/native-translation/segment.nes" "$V35/qualification-fast" "$V35/native-fast/segment.nes" "$V35/qualification-overlay" "$V35/native-overlay/segment.nes" "$V35/native-fast/control.nes" "$O/gallery"
