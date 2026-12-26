#!/bin/bash
# From this repository's root, with existing exact V21 authorized artifacts
# prepared per the root V21 README. No original WAD or audio shipped here.
set -euo pipefail
[ "$#" -eq 4 ] || { echo "usage: $0 OWNER_DOOM1.WAD_OR_ZIP V21_LOCAL_ROM V21_GENERATED_BUILD OUTPUT_DIRECTORY"; exit 2; }
WAD="$(realpath "$1")"
V21="$(realpath "$2")"
V21BUILD="$(realpath "$3")"
O="$(realpath -m "$4")"
mkdir -p "$O"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 gatehybrid/src/compact_runs.py "$V21BUILD" "$O/compact"
python3 gatehybrid/src/radial_gate.py "$WAD" "$V21" "$O/radial"
python3 gatehybrid/src/dual_codebook.py "$O/radial" "$V21" "$V21BUILD" "$O/dual"
python3 gatehybrid/src/pack_dual.py "$O/compact" "$O/dual" "$O/build"
cp gatehybrid/src/local-render.inc "$O/build/"
src="$(realpath gatehybrid/src/game.s)";cfg="$(realpath gatehybrid/src/cart.cfg)"
CA65="$(command -v "${CA65:-ca65}")";LD65="$(command -v "${LD65:-ld65}")"
(
 cd "$O/build"
 "$CA65" -I . "$src" -o game.o
 "$LD65" -C "$cfg" game.o -o "$O/radial-base.nes"
)
python3 - "$O" <<'PY'
from pathlib import Path
import sys,hashlib
O=Path(sys.argv[1]);b=bytearray((O/'radial-base.nes').read_bytes());pat=bytes.fromhex('a92d8d0720a9008d0720a9178d0720');i=b.find(pat);assert i>=0
for k,v in enumerate([7,23,39]):b[i+5*k+1]=v
(O/'Nesdoom-v27-gate-research.nes').write_bytes(b)
print(hashlib.sha256(b).hexdigest())
assert hashlib.sha256(b).hexdigest()=='73716c67ea2a34edb536304f70d3b1515cb7d15aad9d85679e5158d14fb4a040'
PY
