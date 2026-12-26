#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -lt 1 ]; then echo 'Usage: depthrow/build.sh owner DOOM1.WAD or doom-box.zip [out] [previous verified V23 build directory]' >&2;exit 2;fi
here=$(cd "$(dirname "$0")";pwd)
wad=$(realpath "$1");out=$(realpath -m "${2:-$here/build}");mkdir -p "$out"
base=$(realpath -m "${3:-$out/v23-baseline}")
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
if [ "$#" -lt 3 ];then "$here/../scrollroom/build.sh" "$wad" "$base";fi
cd "$here"
python3 src/build_anchors.py "$wad" "$base" "$out" --workers "${WORKERS:-7}" >"$out/anchor-summary.json"
python3 src/encode_anchors.py "$base" "$out" --workers "${WORKERS:-4}" >"$out/encode.json"
"${CA65:-ca65}" -D PAN_CORRECT=1 -D DEPTH_ANCHOR=1 -I "$out" --bin-include-dir "$out" -o "$out/depth.o" src/room.s
"${LD65:-ld65}" -C "$out/cart.cfg" -m "$out/depth.map" -Ln "$out/depth.lbl" -o "$out/Nesdoom-v24-depth-anchors.nes" "$out/depth.o"
echo "bde106845f39fcc6915ad386adc9be1e0a6bb42804cd571eb547be64245e727a  $out/Nesdoom-v24-depth-anchors.nes" | sha256sum -c -
