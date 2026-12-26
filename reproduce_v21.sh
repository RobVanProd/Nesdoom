#!/bin/bash
# User-owned WAD required locally; all generated source art stays local.
set -euo pipefail
if [ "$#" -lt 1 ]; then echo "Usage: $0 owner-Doom-WAD-or-ZIP [workdir]" >&2; exit 2; fi
here=$(cd "$(dirname "$0")";pwd)
wad=$(realpath "$1")
work=$(realpath -m "${2:-$here/build-v21}")
mkdir -p "$work/base" "$work/uv" "$work/variant" "$work/study"
base="$work/base"; uv="$work/uv"; var="$work/variant"; study="$work/study"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
cd "$here"
# V20 parent build and verified art fit; standard ca65/ld65 or env choices.
make -j2 BUILD="$base" WAD="$wad" v20 CA65="${CA65:-ca65}" LD65="${LD65:-ld65}"
v20="$base/Nesdoom-v20-family.nes"
echo "9b68394cb29981db4583cc50dc9ff3720272f4baaf990483f310a7bcc5edac43  $v20" | sha256sum -c -
# Separate offline source UV extraction. Parent geometry not modified.
cp "$base"/{layout.json,physics.bin,floorH.txt,texture-origin.txt} "$uv/"
python3 src/uv_phase_source_geometry.py "$wad" "$uv" > "$study/uv-source-geometry.json"
"${CXX:-c++}" -O3 src/uv_phase_lineprofiles.cpp -o "$uv/lineprofiles-uv"
"$uv/lineprofiles-uv" "$uv" > "$study/uv-profile-study.json"
python3 verify/uv_recoverability.py "$uv" "$base/perspective-art" "$study/uv-recovery.npz" > "$study/uv-recoverability.json"
python3 verify/uv_storage_sparse.py "$base" "$uv" "$study/uv-recovery.npz" "$study/sparse-state-candidate.npz" > "$study/uv-storage-sparse.json"
cp "$base"/{tables.inc,region.inc,hud.inc,enemygraph.inc,enemygraph-constants.inc,tiles-exram-hud.chr,map.bin,physics.bin,surface.bin,free-art0.bin,free-art1.bin,desc-bank.bin,desc-slot.bin,dense-group.bin,region-index.bin,los-visible.bin,packing.json,layout.json,use.inc,pickup.inc,enemygraph-preview.json,pursuit-control.json,enemygraph.json,hud-preview.json,hud-generation.json} "$var/"
cp "$base"/raw*.bin "$var/"
art=nearphase_art.py
sha=4946f47d17dc55c06f642217ad256ef17aece5442114f6c9d2417059ea8c58bd
if [ "${V21_LOCAL:-1}" = 1 ]; then art=nearphase_local_palette.py; sha=4680f3525218124bc8dc53766fcb4c8b48e7ead3640b9a79c3524338e3e318aa; fi
python3 "src/$art" "$wad" "$v20" "$base" "$base/perspective-art" "$uv" "$study/uv-recovery.npz" "$study/sparse-state-candidate.npz" "$var" "$study" > "$study/nearphase-art.json"
"${CA65:-ca65}" -I "$var" --bin-include-dir "$var" --debug-info -o "$var/game.o" src/game.s
"${LD65:-ld65}" -C src/cart.cfg -m "$var/game.map" -Ln "$var/game.lbl" -o "$var/Nesdoom-v21-world-phase-base.nes" "$var/game.o"
python3 - "$var" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1]);r=bytearray((p/'Nesdoom-v21-world-phase-base.nes').read_bytes())
seq=bytes.fromhex('a92d8d0720a9008d0720a9178d0720');q=r.find(seq);assert q>=0 and r.count(seq)==1
for j,c in enumerate((7,23,39)):r[q+1+5*j]=c
(p/'Nesdoom-v21-world-phase.nes').write_bytes(r)
PY
echo "$sha  $var/Nesdoom-v21-world-phase.nes" | sha256sum -c -
