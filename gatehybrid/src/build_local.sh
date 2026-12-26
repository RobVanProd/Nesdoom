#!/bin/bash
set -eu
# Run from repository-relative reproduction directory. Exact V21 artifact
# source inputs and authorized WAD are prepared by earlier documented build.
B=$1
D=$2
ROM=$3
python gatehybrid/src/pack_radial.py gatehybrid-build "$B" "$D"
cp gatehybrid/src/local-render.inc "$D/"
(
 cd "$D"
 ../deps/cc65/bin/ca65 -I . ../gatehybrid/src/game.s -o game.o
 ../deps/cc65/bin/ld65 -C ../gatehybrid/src/cart.cfg -m game.map game.o -o "../$ROM.base"
)
python - "$ROM" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1]);b=bytearray(Path(str(p)+'.base').read_bytes());a=bytes.fromhex('a92d8d0720a9008d0720a9178d0720');i=b.find(a);assert i>=0
for k,v in enumerate([7,23,39]):b[i+5*k+1]=v
p.write_bytes(b)
PY
