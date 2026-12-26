#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -lt 1 ];then echo 'Usage: sharedroom/build.sh owner DOOM1.WAD or doom-box.zip [out] [verified V23 build] [verified V24 build]' >&2;exit 2;fi
here=$(cd "$(dirname "$0")";pwd)
wad=$(realpath "$1");out=$(realpath -m "${2:-$here/build}");mkdir -p "$out"
base=$(realpath -m "${3:-$out/v23-baseline}");depth=$(realpath -m "${4:-$out/v24-baseline}")
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
if [ "$#" -lt 3 ];then "$here/../scrollroom/build.sh" "$wad" "$base";fi
if [ "$#" -lt 4 ];then "$here/../depthrow/build.sh" "$wad" "$depth" "$base";fi
cd "$here"
python3 src/build_atlas.py "$wad" "$base" "$depth" "$out" --workers "${WORKERS:-7}" >"$out/atlas-summary.json"
python3 src/encode_atlas.py "$base" "$out" --workers "${WORKERS:-7}" >"$out/encode.json"
python3 src/fit_blocks.py "$out" --workers "${WORKERS:-7}" >"$out/fit-blocks.json"
python3 src/native_layout.py "$base" "$out" >"$out/native-layout.json"
"${CA65:-ca65}" -I "$out" --bin-include-dir "$out" -o "$out/shared.o" src/room.s
"${LD65:-ld65}" -C "$out/cart.cfg" -m "$out/shared.map" -Ln "$out/shared.lbl" -o "$out/Nesdoom-v25-shared-view-room.nes" "$out/shared.o"
echo "62b511bb614029f390326208efd50d97dcfcedcfa722d327b5902ae3e82cb7f0  $out/Nesdoom-v25-shared-view-room.nes" | sha256sum -c -
