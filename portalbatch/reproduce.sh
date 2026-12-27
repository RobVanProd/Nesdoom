#!/bin/bash
# V35 bounded native geometry path study. Original owner-supplied WAD,
# earlier reproducible generated V30/G/V34 inputs, no public game data.
set -euo pipefail
[ "$#" = 8 ] || { echo "usage: $0 OWNER_WAD V31G_ROM V30_GENERATED V31G_GENERATED SOURCE_TEXTURES V34_ROOT V34_NATIVE_DATA OUT";exit 2; }
WAD="$(realpath "$1")"; ROM="$(realpath "$2")"; GB="$(realpath "$3")"; FB="$(realpath "$4")"; TEX="$(realpath "$5")"; VR="$(realpath "$6")"; VD="$(realpath "$7")"; O="$(realpath -m "$8")"; ROOT="$PWD"; mkdir -p "$O"/{timing,heldout}
# VR contains earlier source-only geometry export and labels (see V34
# segmentview/reproduce.sh). TEX contains earlier owner-only textures.
g++ -O3 -std=c++17 -fopenmp portalbatch/src/compile_paths.cpp -o "$O/compiler"
OMP_NUM_THREADS=3 "$O/compiler" "$VR/geometry" 8 "$O/path8" >"$O/path8.json"
for spec in 'initial pack_paths_initial.py native_paths_initial.s' 'fast pack_paths_fast.py native_paths_fast.s' 'batch pack_paths.py native_paths.s --signed-depth' 'overlay pack_plane_overlay.py native_paths_overlay.s'; do
 set -- $spec; NAME="$1"; PACK="$2"; ASM="$3";shift 3; D="$O/data-$NAME"
 extra=(); if [ "$NAME" = overlay ]; then extra=(--parent-geometry-build "$GB"); fi
 OPENBLAS_NUM_THREADS=2 python3 "portalbatch/src/$PACK" "$VR/geometry" "$VD" "$O/path8" "$D" --texture-source "$TEX" --parent-rom "$ROM" --parent-build "$FB" "${extra[@]}" "$@" >"$O/$NAME-pack.log"
 cat >"$D/native.cfg" <<'CFG'
MEMORY { B: start=$8000,size=$2000,file=%O,fill=yes,fillval=$ff; }
SEGMENTS { CODE: load=B,type=ro,align=$100; }
CFG
 (cd "$D";ca65 -I . "$ROOT/portalbatch/src/$ASM" -o renderer.o -l renderer.lst;ld65 -C native.cfg renderer.o -o renderer.bin -m renderer.map)
 python3 segmentview/src/patch_rom.py "$ROM" "$D" "$VR/labels.lbl" "$O/native-$NAME" >"$O/$NAME-rom.log"
 sha256sum "$O/native-$NAME/"{segment,control}.nes
done
# Prior authoritative core/observer builds and compile instructions in
# phase/verify/README.md. Original V34 short pad fixtures privately
# retained. The actual held-out and primary waypoint specs are public
# source-only physical coordinates, not hidden replayed frames.
runroute(){
 local name="$1" q="$2" route="$3" park="$4"
 mkdir -p "$q";:>"$q/initial.pad"
 local rom="$O/native-$name/segment.nes" control="$O/native-$name/control.nes"
 MAX_FRAMES=8000 PARK_YAW="$park" RAYDUMP="$q/long-pilot-ram.bin" tools/headless-fullram "$rom" "$q/initial.pad" "$q/long-pilot.csv" no "$route" "$q/long.pad" >"$q/long-pilot.log" 2>&1
 RAYDUMP="$q/long-fce-ram.bin" tools/fce-headless-fullram "$rom" "$q/long.pad" "$q/long-fce.csv" no >"$q/long-fce.log" 2>&1
 CYCLES=1 tools/verifycycle "$rom" "$q/long.pad" "$q/long-cycle.csv" no >"$q/long-cycle.log" 2>&1
 python3 segmentview/verify/matched_pads.py "$q/long-pilot.csv" "$q/matched-pilot.pad"
 python3 segmentview/verify/matched_pads.py "$q/long-fce.csv" "$q/matched-fce.pad"
 RAYDUMP="$q/matched-pilot-control-ram.bin" tools/headless-fullram "$control" "$q/matched-pilot.pad" "$q/matched-pilot-control.csv" no >"$q/matched-pilot-control.log" 2>&1
 RAYDUMP="$q/matched-fce-control-ram.bin" tools/fce-headless-fullram "$control" "$q/matched-fce.pad" "$q/matched-fce-control.csv" no >"$q/matched-fce-control.log" 2>&1
 python3 segmentview/verify/world_cadence.py "$q" "$q/world-cadence.json"
 python3 segmentview/verify/timing_audit.py "$O/timing" "$q" "$q/native-timing.json"
 python3 portalbatch/verify/source_collision.py "$WAD" "$q" "$q/source-collision.json"
}
for name in fast overlay; do
 Q="$O/qualification-$name";runroute "$name" "$Q" "$ROOT/portalbatch/evidence/waypoints.txt" 0
 python3 portalbatch/verify/native_source_audit.py "$Q" "$O/native-$name/control.nes" "$O/native-$name/segment.nes" "$FB" "$Q/source-audit" --stride 7 --wad "$WAD" --label "V35 $name"
 python3 portalbatch/verify/native_video.py "$O/native-$name/segment.nes" "$Q/long.pad" "$Q/long-pilot.csv" "$Q/media" --label "V35 ${name^^}" --filename "Nesdoom-v35-$name-native.mp4"
 runroute "$name" "$O/heldout/$name" "$ROOT/portalbatch/evidence/heldout-waypoints.txt" 37
done
python3 portalbatch/verify/native_path_audit.py "$O/qualification-fast" "$O/data-fast" "$O/native-fast/segment.nes" "$O/path8" "$VD/layout.json" "$O/qualification-fast/physical-projection.json"
python3 portalbatch/verify/plane_native_parity.py "$O/qualification-fast" "$O/qualification-overlay" "$O/native-fast/segment.nes" "$O/native-overlay/segment.nes" "$FB" "$O/qualification-overlay/plane-native-parity.json"
python3 portalbatch/verify/plane_native_parity.py "$O/heldout/fast" "$O/heldout/overlay" "$O/native-fast/segment.nes" "$O/native-overlay/segment.nes" "$FB" "$O/heldout/plane-native-parity.json"
