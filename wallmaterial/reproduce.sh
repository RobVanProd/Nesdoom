#!/bin/bash
# Source research controls only. V31G stays the qualified integrated ROM.
# Reproduce V30 and V31G first from the owner's locally supplied WAD.
set -euo pipefail
[ "$#" = 6 ] || { echo "usage: $0 V31G.nes V30_GENERATED V31G_GENERATED V30_SOURCE V31G_SOURCE OUT";exit 2; }
G="$(realpath "$1")"; B="$(realpath "$2")"; F="$(realpath "$3")"; W="$(realpath "$4")"; P="$(realpath "$5")"; O="$(realpath -m "$6")";mkdir -p "$O";SRC="$(realpath wallmaterial/src/game.s)";CFG="$(realpath wallmaterial/src/cart.cfg)";CA="$(command -v "${CA65:-ca65}")";LD="$(command -v "${LD65:-ld65}")"
[ "$(sha256sum "$G"|cut -d' ' -f1)" = cf4e3ef41a63d161ef28d66432380e50b5f56cb980b17592bb2ac20ed46f9b3c ]
OPENBLAS_NUM_THREADS=4 python3 wallmaterial/src/fit_wall.py "$P" "$W" "$G" "$B" "$F" "$O/fit"
OPENBLAS_NUM_THREADS=4 python3 wallmaterial/src/fit_wall.py "$P" "$W" "$G" "$B" "$F" "$O/contrast" --texture-medoid .45 --edge-weight 20 --edge-min .85 --structure-gradient .65 --continuity .20 --max-a 3 --max-b 3 --max-c 2
python3 wallmaterial/src/relocate_bottom.py "$G" "$O/relocation.nes" --report "$O/relocation.json"
python3 wallmaterial/src/phase_groups.py "$W" "$P" "$B" "$O/phase" --min-center 8 --min-actual 2
OPENBLAS_NUM_THREADS=4 python3 wallmaterial/src/select_phase.py "$P" "$B" "$F" "$O/phase" "$O/fit/B.nes" "$O/fit/B-columns.npy" "$O/phase-selection"
OPENBLAS_NUM_THREADS=3 python3 wallmaterial/src/strip_bound.py "$P" "$W" "$G" "$B" "$F" "$O/strip-center" --mode center --max-a 3 --max-b 2
OPENBLAS_NUM_THREADS=3 python3 wallmaterial/src/strip_bound.py "$P" "$W" "$G" "$B" "$F" "$O/strip-true" --mode true --max-a 3 --max-b 2
OPENBLAS_NUM_THREADS=1 python3 wallmaterial/src/sidecar_frontier.py "$W" "$B" "$O/sidecar-frontier.json"
OPENBLAS_NUM_THREADS=4 python3 wallmaterial/src/patch_material.py "$W" "$P" "$B" "$F" "$O/fit/C.nes" "$O/fit/C-columns.npy" "$O/patch-material"
OPENBLAS_NUM_THREADS=4 python3 wallmaterial/src/patch_material.py "$W" "$P" "$B" "$F" "$G" "$F/columns.npy" "$O/phase-only"
OPENBLAS_NUM_THREADS=2 python3 wallmaterial/src/guard_phase.py "$G" "$B" "$F" "$O/phase-only" "$P" "$O/phase-guard"
assemble() { local mode="$1" base="$2" cols="$3"; python3 wallmaterial/src/pack_phase.py "$B" "$O/$mode/selection.npz" "$O/$mode-build" "$base" "$cols" "$F"; (cd "$O/$mode-build"; "$CA" -I . "$SRC" -o game.o; "$LD" -C "$CFG" game.o -o "$O/$mode-base.nes" -m game.map); python3 gatehybrid/compact/patch_palette.py "$O/$mode-base.nes" "$O/$mode-pre.nes"; }
assemble phase-selection "$O/fit/B.nes" "$O/fit/B-columns.npy";cp "$O/phase-selection-pre.nes" "$O/D.nes"
assemble patch-material "$O/fit/C.nes" "$O/fit/C-columns.npy";python3 wallmaterial/src/apply_patch_material.py "$O/patch-material-pre.nes" "$O/patch-material" "$O/E.nes" --report "$O/E-ROM.json"
assemble phase-only "$G" "$F/columns.npy";python3 wallmaterial/src/apply_patch_material.py "$O/phase-only-pre.nes" "$O/phase-only" "$O/P.nes" --report "$O/P-ROM.json"
assemble phase-guard "$G" "$F/columns.npy";python3 wallmaterial/src/apply_patch_material.py "$O/phase-guard-pre.nes" "$O/phase-guard" "$O/J.nes" --report "$O/J-ROM.json"
sha256sum "$O/fit/C.nes" "$O/relocation.nes" "$O/D.nes" "$O/E.nes" "$O/P.nes" "$O/J.nes"
