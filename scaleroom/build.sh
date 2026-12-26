#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -lt 1 ];then echo 'Usage: scaleroom/build.sh owner DOOM1.WAD or doom-box.zip [out] [verified V25 build]' >&2;exit 2;fi
here=$(cd "$(dirname "$0")";pwd);wad=$(realpath "$1");out=$(realpath -m "${2:-$here/build}");mkdir -p "$out"
base=$(realpath -m "${3:-$out/v25-baseline}");export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
if [ "$#" -lt 3 ];then "$here/../sharedroom/build.sh" "$wad" "$base";fi
cd "$here"
python3 src/geometry.py "$wad" "$base" "$out" >"$out/geometry-summary.json"
python3 src/build_atlas.py "$wad" "$base" "$out" --workers "${WORKERS:-7}" >"$out/atlas-summary.json"
python3 src/encode_atlas.py "$base" "$out" --workers "${WORKERS:-7}" >"$out/encode.json"
python3 src/fit_blocks.py "$out" --workers "${WORKERS:-7}" >"$out/fit-blocks.json"
python3 src/native_layout.py "$out" >"$out/native-layout.json"
"${CA65:-ca65}" -I "$out" --bin-include-dir "$out" -o "$out/scale.o" src/room.s
"${LD65:-ld65}" -C "$out/cart.cfg" -m "$out/scale.map" -Ln "$out/scale.lbl" -o "$out/Nesdoom-v26-connected-corridor.nes" "$out/scale.o"
echo "25c6d207d5340736bd62de8a7bb6c5060f1bfc48a1e22fabdba3a6556d1f6e91  $out/Nesdoom-v26-connected-corridor.nes" | sha256sum -c -
