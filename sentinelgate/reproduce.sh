#!/bin/bash
# Repository root; owner-supplied WAD only. Build V21 local and its
# generated source data per prior reproduction instructions first.
set -euo pipefail
[ "$#" = 4 ] || { echo "usage: $0 owner.zip V21_LOCAL.nes V21_GENERATED_DIR OUT"; exit 2; }
WAD="$(realpath "$1")"; ROM="$(realpath "$2")"; BASE="$(realpath "$3")"; O="$(realpath -m "$4")"
mkdir -p "$O"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 gatehybrid/src/radial_gate.py "$WAD" "$ROM" "$O/radial"
python3 gatehybrid/src/fit_transition_partial.py "$O/radial" "$ROM" "$BASE" "$O/feather"
python3 gatehybrid/src/compact_runs.py "$BASE" "$O/compact"
python3 adaptivegate/src/build_adaptive.py "$WAD" "$O/radial" "$O/feather" "$ROM" "$BASE" "$O/adaptive" --bands 3
OPENBLAS_NUM_THREADS=3 OMP_NUM_THREADS=3 python3 adaptivegate/src/fullpixel_graph.py "$WAD" "$O/radial" "$O/adaptive" "$ROM" "$BASE" "$O/fullpixel"
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 python3 sentinelgate/src/compile_sentinel.py "$WAD" "$O/radial" "$O/adaptive" "$O/fullpixel" "$ROM" "$BASE" "$O/sentinel" --rounds 2 --lambda-x 3.2 --boundary-weight 2.0
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 python3 sentinelgate/src/compile_boundary.py "$WAD" "$O/radial" "$O/adaptive" "$O/sentinel" "$ROM" "$BASE" "$O/boundary" --rounds 2 --lambda-x 2.4 --boundary-weight 3 --excess 16 --baseline-ramp 40
SRC="$(realpath sentinelgate/src/game.s)"; CFG="$(realpath sentinelgate/src/cart.cfg)"
CA65="$(command -v "${CA65:-ca65}")"; LD65="$(command -v "${LD65:-ld65}")"
for mode in sentinel boundary; do
 python3 sentinelgate/src/pack_sentinel.py "$O/compact" "$O/$mode" "$O/$mode-build"
 cp sentinelgate/src/local-render.inc "$O/$mode-build/"
 (cd "$O/$mode-build"; "$CA65" -I . "$SRC" -o game.o; "$LD65" -C "$CFG" game.o -o "$O/$mode-base.nes")
 python3 gatehybrid/compact/patch_palette.py "$O/$mode-base.nes" "$O/$mode.nes"
done
python3 - "$O" <<'PY'
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1]);checks={'sentinel.nes':'951fa842484fdd52d606010402428c7c5581d7806c1e963c75fd7224b6e75464','boundary.nes':'217d13d4f735cc11ae379ba2482ab6f32ee58edef380fe84a3239ab6d359ac2e'}
for name,expected in checks.items():
 got=hashlib.sha256((p/name).read_bytes()).hexdigest();print(name,got);assert got==expected
PY
