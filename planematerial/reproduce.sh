#!/bin/bash
# From repository root; owner supplied WAD only, no proprietary asset fetch.
# V30 source tree and generated prerequisites are produced by
# worldmaterial/reproduce.sh from V21; see planematerial/README.md.
set -euo pipefail
[ "$#" = 7 ] || { echo "usage: $0 owner.zip V21.nes V21_GENERATED V30.nes V30_GENERATED V30_SOURCE OUT"; exit 2; }
WAD="$(realpath "$1")"; OLD="$(realpath "$2")"; OLD_B="$(realpath "$3")"; ROM="$(realpath "$4")"; B="$(realpath "$5")"; P="$(realpath "$6")"; O="$(realpath -m "$7")"
mkdir -p "$O"
[ "$(sha256sum "$ROM" |cut -d' ' -f1)" = 23d520901978ef55a92389b866926e0770233823fe8b1eeff969f6881181bb17 ] || { echo 'Use exact V30B parent ROM';exit 1; }
python3 planematerial/src/export_plane.py "$WAD" "$OLD" "$OLD_B" "$B" "$P" "$O/source"
g++ -O3 -fopenmp -std=c++17 planematerial/src/render_plane.cpp -o "$O/render_plane"
OMP_NUM_THREADS=4 "$O/render_plane" "$O/source"
OPENBLAS_NUM_THREADS=1 python3 planematerial/src/fit_planes_source_hue.py "$O/source" "$ROM" "$B" "$O/source-hue"
OPENBLAS_NUM_THREADS=1 python3 planematerial/src/split_floor.py "$O/source" "$ROM" "$B" "$O/split" --seed-rom "$O/source-hue/floor-structured.nes"
sha256sum "$O/split/split.nes"
[ "$(sha256sum "$O/split/split.nes" |cut -d' ' -f1)" = cf4e3ef41a63d161ef28d66432380e50b5f56cb980b17592bb2ac20ed46f9b3c ]
