#!/bin/bash
# From repository root. Owner supplies original WAD locally, V21 ROM
# and its prior generated source data. No WAD/music fetched or shipped.
set -euo pipefail
[ "$#" = 4 ] || { echo "usage: $0 owner.zip V21_LOCAL.nes V21_GENERATED_DIR OUT"; exit 2; }
WAD="$(realpath "$1")"; ROM="$(realpath "$2")"; BASE="$(realpath "$3")"; O="$(realpath -m "$4")"
mkdir -p "$O"
python3 gatehybrid/compact/compact_runs.py "$BASE" "$O/compact"
g++ -O3 -fopenmp -std=c++17 worldmaterial/src/render_source.cpp -o "$O/project"
python3 worldmaterial/src/export_source.py "$WAD" "$ROM" "$BASE" "$O/source"
OMP_NUM_THREADS=8 "$O/project" "$O/source"
OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 python3 worldmaterial/src/fit_global.py "$O/source" "$ROM" "$BASE" "$O/fit" --min-count 20
OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 python3 worldmaterial/src/select_world.py "$O/source" "$O/fit" "$ROM" "$O/compact" "$O/selection"
SRC="$(realpath worldmaterial/src/game.s)"; CFG="$(realpath worldmaterial/src/cart.cfg)"
CA65="$(command -v "${CA65:-ca65}")"; LD65="$(command -v "${LD65:-ld65}")"
for mode in base candidate; do
 sel=selection.npz; [ "$mode" = base ] && sel=base-control.npz
 python3 worldmaterial/src/pack_world.py "$O/compact" "$O/selection/$sel" "$O/$mode-build"
 (cd "$O/$mode-build"; "$CA65" -I . "$SRC" -o game.o; "$LD65" -C "$CFG" game.o -o "$O/$mode-base.nes")
 python3 gatehybrid/compact/patch_palette.py "$O/$mode-base.nes" "$O/$mode.nes"
done
python3 - "$O" <<'PY'
import hashlib,sys
from pathlib import Path
O=Path(sys.argv[1]);expected={'candidate.nes':'23d520901978ef55a92389b866926e0770233823fe8b1eeff969f6881181bb17','base.nes':'60d4dc5835745b3c70bda0c0fbe8fd86e7c282043c6643bc216a9c436997a734'}
for n,h in expected.items():
 got=hashlib.sha256((O/n).read_bytes()).hexdigest();print(n,got);assert got==h
PY
