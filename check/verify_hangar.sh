#!/bin/sh
# Capture the current NTSC build and, optionally, compact-hud with identical pads.
# Inputs are paths to complete build/sectors folders, with labels and constants.
set -eu
cd "$(dirname "$0")/.."
py=${PYTHON:-python3}
bin=${TOOLS:-"$PWD/build/tools"}
out=${BUILD:-build}/comparison
current=${1:-"${BUILD:-build}/sectors"}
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
    capture compact-hud "$baseline"
    "$py" check/hangar.py "$out/hangar" --baseline "$out/compact-hud" > "$out/routes.json"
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
else
    "$py" check/hangar.py "$out/hangar" > "$out/routes.json"
fi
echo "Timing and height report in $out/routes.json"
