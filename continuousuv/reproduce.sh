#!/bin/bash
# Source/research proof only; V31G stays the recommended playable ROM.
# Reproduce V30 and V31G first from the owner's legally supplied WAD.
set -euo pipefail
[ "$#" = 9 ] || { echo "usage: $0 V31G.nes V30_GENERATED V31G_GENERATED V30_SOURCE V31G_SOURCE BASELINE_CAPTURE BASELINE_CYCLES HARD_PAD OUT"; exit 2; }
G="$(realpath "$1")"; B="$(realpath "$2")"; F="$(realpath "$3")"; W="$(realpath "$4")"; P="$(realpath "$5")"; BASE="$(realpath "$6")"; CYCLE="$(realpath "$7")"; PAD="$(realpath "$8")"; O="$(realpath -m "$9")";mkdir -p "$O"
[ "$(sha256sum "$G" | cut -d' ' -f1)" = cf4e3ef41a63d161ef28d66432380e50b5f56cb980b17592bb2ac20ed46f9b3c ]
[ "$(sha256sum "$PAD" | cut -d' ' -f1)" = c4ed37dc91dc40d61d3c2d0fdb4fe6dcb14a302faa777ff7e7ed5efc1e6c5cae ]
g++ -O3 -fopenmp continuousuv/src/line_oracle.cpp -o "$O/oracle"
OMP_NUM_THREADS=4 "$O/oracle" "$P" view "$O/view-lines.bin" >"$O/view-oracle.json"
OMP_NUM_THREADS=4 "$O/oracle" "$W" radial "$O/radial-lines.bin" >"$O/radial-oracle.json"
python3 continuousuv/src/center_view_tasks.py "$P" "$W" "$O/center-view"
OMP_NUM_THREADS=4 "$O/oracle" "$O/center-view" view "$O/center-view-lines.bin" >"$O/center-view-oracle.json"
OPENBLAS_NUM_THREADS=1 python3 continuousuv/src/analyze_line_factorization.py "$P" "$W" "$B" "$O" "$O/line-factorization.json"
python3 continuousuv/src/visibility_compress.py "$O" "$W" "$P" "$O/visibility-compression.json"
OPENBLAS_NUM_THREADS=1 python3 continuousuv/src/candidate_wall.py "$P" "$W" "$O" "$O/candidate-wall.json"
OPENBLAS_NUM_THREADS=1 python3 continuousuv/src/projection_precision.py "$P" "$W" "$O" "$O/precision.json"
python3 continuousuv/src/span_source.py "$W" "$P" "$O/span-source"
OMP_NUM_THREADS=4 "$O/oracle" "$O/span-source" view "$O/span-lines.bin" >"$O/span-oracle.json"
python3 continuousuv/src/span_interpolation.py "$O/span-source" "$O/span-lines.bin" "$O/span-interpolation.json"
OPENBLAS_NUM_THREADS=3 python3 continuousuv/src/projection_rgb_bound.py "$P" "$O" "$G" "$B" "$F" "$O/projection-rgb-bound.json"
for n in 1 4 8 32; do
 python3 continuousuv/src/build_probe.py "$G" "$P/source.txt" "$O/probe-$n" --cols "$n"
 python3 continuousuv/src/build_lookup.py "$G" "$P/source.txt" "$O/lookup-$n" --cols "$n"
done
# The stock headless tools and cycle observer are reproduced as in the
# earlier phase/verify and planematerial evidence. No host art injection.
mkdir -p "$O"/{cycles,native,lookup-cycles,lookup-native}
for n in 1 4 8 32; do
 for kind in probe lookup; do
  d="$O/native";c="$O/cycles"
  if [ "$kind" = lookup ];then d="$O/lookup-native";c="$O/lookup-cycles";fi
  R="$O/$kind-$n/probe.nes"
  CYCLES=1 tools/verifycycle "$R" "$PAD" "$c/probe$n.csv" no >"$c/probe$n.log" 2>&1
  RAYDUMP="$d/probe$n-ram.bin" tools/headless-fullram "$R" "$PAD" "$d/probe$n.csv" no >"$d/probe$n.log" 2>&1
  RAYDUMP="$d/probe$n-fce-ram.bin" tools/fce-headless-fullram "$R" "$PAD" "$d/probe$n-fce.csv" no >"$d/probe$n-fce.log" 2>&1
 done
done
python3 continuousuv/verify/probe_audit.py "$BASE" "$CYCLE" "$O" "$O/probe-audit.json"
python3 continuousuv/verify/native_stage_budget.py "$CYCLE/combat-type1-9" "$O/native-stage-budget.json"
sha256sum "$O"/{probe,lookup}-*/probe.nes
