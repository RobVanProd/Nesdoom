#!/usr/bin/env bash
set -euo pipefail
if [ $# -lt 1 ]; then echo 'Usage: build.sh path-to-owned-DOOM1.WAD-or-doom-box.zip [build-directory]' >&2; exit 2; fi
here=$(cd "$(dirname "$0")";pwd)
wad=$(realpath "$1"); out=$(realpath -m "${2:-$here/build}")
mkdir -p "$out"
cd "$here"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 src/build_views.py "$wad" "$out" --positions 30 --yaws 56 --workers "${WORKERS:-7}" > "$out/views.json"
python3 src/native_layout.py "$out"
case "${ENCODING:-dither}" in
 raw) fit=fit_tiles.py;sha=39c1d097b19315b1b1b8b57b23561ebae0216b63c5709ac2a29c2193a3859bec;;
 tone) fit=fit_tiles_tone.py;sha=22273e74e87a22390ee0f2d459d8805fff1461dd7a4ffb66f8f34690e646cbda;;
 dither) fit=fit_tiles_dither.py;sha=8c6bd536744a45221e5ceceeaa869290b8d3d039f036e4b9e86d7ab7c8d1c3ad;;
 *) echo 'Unknown ENCODING; use raw, tone, dither' >&2;exit 2;;
esac
python3 "src/$fit" "$out" --workers "${WORKERS:-7}" > "$out/fit.json"
"${CA65:-ca65}" -I "$out" --bin-include-dir "$out" --debug-info -o "$out/room.o" src/room.s
"${LD65:-ld65}" -C "$out/cart.cfg" -m "$out/room.map" -Ln "$out/room.lbl" -o "$out/Nesdoom-room-atlas.nes" "$out/room.o"
echo "$sha  $out/Nesdoom-room-atlas.nes"|sha256sum -c -
