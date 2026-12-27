#!/bin/bash
# Bounded, not promoted. Rebuild owner-private source geometry and final
# V34 physical segment ROM from the same immutable V31G and source WAD.
set -euo pipefail
[ "$#" = 7 ] || { echo "usage: $0 OWNER_WAD V31G.nes V30_GENERATED V31G_GENERATED V30_SOURCE V31G_SOURCE OUT";exit 2; }
WAD="$(realpath "$1")"; ROM="$(realpath "$2")"; GB="$(realpath "$3")"; FB="$(realpath "$4")"; WS="$(realpath "$5")"; PS="$(realpath "$6")"; O="$(realpath -m "$7")";mkdir -p "$O"/{data,qualification,timing}
python3 segmentview/src/export_bsp.py "$WAD" "$PS" "$O/geometry"
g++ -O3 -fopenmp segmentview/src/bsp_segment_oracle.cpp -o "$O/bsp-oracle"
OMP_NUM_THREADS=4 "$O/bsp-oracle" "$O/geometry" "$WS/tasks.bin" pvs "$O/pvs.bin" >"$O/pvs-build.json"
OPENBLAS_NUM_THREADS=3 python3 segmentview/src/build_geometry_data.py "$O/geometry" "$PS" "$O/pvs.bin" "$ROM" "$FB" "$O/data"
# Exact symbol addresses verified against immutable V31G runtime.
cp worldmaterial/src/game.s "$O/labels.s"
echo '.export getfloor,loadSpan,render,expand,switch,fresh,vwrite_scene,vwrite_status,vwrite_floorOnly,vwrite_titleScene,vwrite' >>"$O/labels.s"
(cd "$GB"; ca65 -I . "$O/labels.s" -o "$O/labels.o"; ld65 -C "$(realpath -m "$OLDPWD/worldmaterial/src/cart.cfg")" "$O/labels.o" -o "$O/labels.nes" -Ln "$O/labels.lbl")
cat >"$O/data/native.cfg" <<'CFG'
MEMORY { B: start=$8000,size=$2000,file=%O,fill=yes,fillval=$ff; }
SEGMENTS { CODE: load=B,type=ro,align=$100; }
CFG
(cd "$O/data"; ca65 -I . "$OLDPWD/segmentview/src/native_segments.s" -o renderer.o -l renderer.lst;ld65 -C native.cfg renderer.o -o renderer.bin -m renderer.map)
python3 segmentview/src/patch_rom.py "$ROM" "$O/data" "$O/labels.lbl" "$O/native"
sha256sum "$O/native/"{segment,control}.nes
# For actual long-route capture use stored waypoint spec. Earlier native
# frontends are rebuilt as described in phase/verify/README.md.
Q="$O/qualification"
cp segmentview/evidence/waypoints.txt "$Q/waypoints.txt"
: >"$Q/initial.pad"
MAX_FRAMES=9000 PARK_YAW=0 RAYDUMP="$Q/long-pilot-ram.bin" tools/headless-fullram "$O/native/segment.nes" "$Q/initial.pad" "$Q/long-pilot.csv" no "$Q/waypoints.txt" "$Q/long.pad" >"$Q/long-pilot.log" 2>&1
RAYDUMP="$Q/long-fce-ram.bin" tools/fce-headless-fullram "$O/native/segment.nes" "$Q/long.pad" "$Q/long-fce.csv" no >"$Q/long-fce.log" 2>&1
CYCLES=1 tools/verifycycle "$O/native/segment.nes" "$Q/long.pad" "$Q/long-cycle.csv" no >"$Q/long-cycle.log" 2>&1
python3 segmentview/verify/matched_pads.py "$Q/long-pilot.csv" "$Q/matched-pilot.pad"
python3 segmentview/verify/matched_pads.py "$Q/long-fce.csv" "$Q/matched-fce.pad"
RAYDUMP="$Q/matched-pilot-control-ram.bin" tools/headless-fullram "$O/native/control.nes" "$Q/matched-pilot.pad" "$Q/matched-pilot-control.csv" no >"$Q/matched-pilot-control.log" 2>&1
RAYDUMP="$Q/matched-fce-control-ram.bin" tools/fce-headless-fullram "$O/native/control.nes" "$Q/matched-fce.pad" "$Q/matched-fce-control.csv" no >"$Q/matched-fce-control.log" 2>&1
python3 segmentview/verify/world_cadence.py "$Q" "$Q/world-cadence.json"
python3 segmentview/verify/timing_audit.py "$O/timing" "$Q" "$Q/native-timing.json"
# Source audit expects owner WAD locally named doom-box.zip and the
# earlier scalar source oracle / FastWad imports in repository.
# Run without renaming the installed owner's private file; the default
# local reference below must resolve to the owner's supplied WAD.
python3 segmentview/verify/native_source_audit.py "$Q" "$O/native/control.nes" "$O/native/segment.nes" "$FB" "$Q/source-audit" --stride 7 --wad "$WAD"
