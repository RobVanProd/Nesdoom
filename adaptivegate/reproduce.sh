#!/bin/bash
# From repository root. Original V21 local ROM and generated inputs are
# built with the earlier V21 source README, from the owner's WAD only.
# This script regenerates V27 single-dictionary control and V28A exact
# adaptive source anchors. No generated art, WAD or ROM shipped in Git.
set -euo pipefail
[ "$#" = 4 ] || { echo "usage: $0 owner.zip V21_LOCAL.nes V21_GENERATED_DIR OUT"; exit 2; }
WAD="$(realpath "$1")"; ROM="$(realpath "$2")"; BASE="$(realpath "$3")"; O="$(realpath -m "$4")"
mkdir -p "$O"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 gatehybrid/src/radial_gate.py "$WAD" "$ROM" "$O/radial"
python3 gatehybrid/src/fit_transition_partial.py "$O/radial" "$ROM" "$BASE" "$O/feather"
python3 gatehybrid/src/compact_runs.py "$BASE" "$O/compact"
python3 adaptivegate/src/build_adaptive.py "$WAD" "$O/radial" "$O/feather" "$ROM" "$BASE" "$O/adaptive" --bands 3
python3 adaptivegate/src/pack_adaptive.py "$O/compact" "$O/adaptive" "$O/build"
cp adaptivegate/src/local-render-base.inc "$O/build/local-render.inc"
SRC="$(realpath adaptivegate/src/game.s)"; CFG="$(realpath adaptivegate/src/cart.cfg)"
CA65="$(command -v "${CA65:-ca65}")"; LD65="$(command -v "${LD65:-ld65}")"
(cd "$O/build"; "$CA65" -I . "$SRC" -o game.o; "$LD65" -C "$CFG" game.o -o "$O/base.nes")
python3 gatehybrid/compact/patch_palette.py "$O/base.nes" "$O/Nesdoom-v28-adaptive-research.nes"
python3 - "$O/Nesdoom-v28-adaptive-research.nes" <<'PY'
from pathlib import Path
import hashlib,sys
assert hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest()=='866d80be91286dd8a856dabe48260fc783eb13cd70988fee0fc68fbfd1ae14d8'
print("Exact V28A ROM reproduction")
PY
