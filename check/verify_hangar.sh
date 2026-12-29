#!/bin/sh
# Capture the current NTSC build and an optional published baseline.
# LIGHTS=1 also checks the moving-light ROM on the emulated CPU.
# Inputs are paths to complete build/sectors folders, with labels and constants.
set -eu
cd "$(dirname "$0")/.."
py=${PYTHON:-python3}
bin=${TOOLS:-"$PWD/build/tools"}
name=sectors
out=${BUILD:-build}/comparison
if [ "${LIGHTS:-0}" = 1 ]; then
    name=sectors-lit
    out="$out-lit"
    export LIGHTS=1
else
    unset LIGHTS
fi
current=${1:-"${BUILD:-build}/$name"}
baseline=${2:-}
capture() {
    f="$out/$1"
    mkdir -p "$f"
    "$py" verify/cartridge.py "$2/Nesdoom.nes" >"$f/board.json"
    for movie in demo corridor sweep overlook; do
        echo "$1 · $movie"
        "$bin/profile" "$2/Nesdoom.nes" "check/inputs/$movie.pad" "$f/$movie.csv" no 2>"$f/$movie.trace"
    done
}
capture hangar "$current"
if [ -n "$baseline" ]; then
    capture baseline "$baseline"
    "$py" check/hangar.py "$out/hangar" --baseline "$out/baseline" > "$out/routes.json"
    export OMP_NUM_THREADS=${OMP_NUM_THREADS:-2}
    compare() {
        "$bin/arc-equivalence" "$current/Nesdoom.nes" "$current/game.lbl" 5 16 1 \
            "$baseline/Nesdoom.nes" "$baseline/game.lbl"
    }
    export ACTUATORS=1
    unset TURN REVERSE
    compare > "$out/cold.txt"
    export TURN=1 REVERSE=1
    compare > "$out/reverse.txt"
    unset TURN REVERSE ACTUATORS
    for burst in 0 2 3 4; do
        for movie in demo corridor sweep overlook; do
            BATCH="$burst" STREAM="check/inputs/$movie.pad" compare
        done > "$out/stream-$burst.txt"
    done
else
    "$py" check/hangar.py "$out/hangar" > "$out/routes.json"
fi
if [ "$name" = sectors-lit ]; then
    "$py" check/cast.py "$current" --binary "$bin/arc-equivalence" > "$out/shadows.json"
    "$py" check/gallery.py "$current/Nesdoom.nes" "$out/gallery" \
        --frontend "$bin/nestopia" > "$out/gallery.json"
fi
echo "Timing and height report in $out/routes.json"
