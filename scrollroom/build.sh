#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -lt 1 ];then echo 'Usage: build.sh owner DOOM1.WAD or doom-box.zip [out]' >&2;exit 2;fi
here=$(cd "$(dirname "$0")";pwd)
wad=$(realpath "$1");out=$(realpath -m "${2:-$here/build}");mkdir -p "$out";cd "$here"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 src/build_views.py "$wad" "$out" --positions 36 --yaws 40 --workers "${WORKERS:-7}" >"$out/views.json"
python3 src/native_layout.py "$out"
python3 src/fit_tiles_dither.py "$out" --workers "${WORKERS:-7}" >"$out/fit.json"
for v in yaw lateral snap; do
 case "$v" in
 yaw) flags=();sha=4dedcb01d9f238405b58a5df4a57165cf77da38c5a2409c84255918dae8c1a3e;;
 lateral) flags=(-D PAN_CORRECT=1);sha=47aa90fae265698c3d04478ec4b960e422bcb03a3015f77a38f2d6df8e4176c4;;
 snap) flags=(-D PAN_DISABLE=1);sha=dbb818587df807296f668cd3be797e099bf8bac3bf74d2bd511589be5fc06f52;;
 esac
 "${CA65:-ca65}" "${flags[@]}" -I "$out" --bin-include-dir "$out" --debug-info -o "$out/$v.o" src/room.s
 "${LD65:-ld65}" -C "$out/cart.cfg" -m "$out/$v.map" -Ln "$out/$v.lbl" -o "$out/Nesdoom-v23-$v.nes" "$out/$v.o"
 echo "$sha  $out/Nesdoom-v23-$v.nes" | sha256sum -c -
done
