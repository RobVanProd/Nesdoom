#!/bin/sh
# Cold boots only. Do not load the host that authored the controller recordings.
set -eu
cd "$(dirname "$0")/.."
base=${BUILD:-build}
py=${PYTHON:-python3}
bin=${TOOLS:-"$PWD/build/tools"}
arc="$base/arc"
pad=check/inputs/arc
if [ "$#" = 0 ]; then set -- vault; fi
"$py" check/register_faults.py
for variant do
    mode=30
    layout=
    reload=06
    case "$variant" in
        vault|meter) layout=--instruments; reload=16 ;;
        lit20|lit25|lit30) mode=${variant#lit} ;;
        *) echo "Expected vault, meter, lit20, lit25 or lit30" >&2; exit 2 ;;
    esac
    movie="$pad/lit$mode.pad"
    rom="$arc/$variant.nes"
    out="$base/check/$variant"
    mkdir -p "$out"
    echo "Testing $variant from power-on"
    sha256sum "$rom" "$movie" > "$out/inputs.sha256"
    "$py" verify/cartridge.py "$rom" > "$out/board.json"
    run_profile() {
        "$bin/profile" "$rom" "$1" "$out/$2.csv" no 2>"$out/$2.trace"
        "$py" check/stat.py "$out/$2" > "$out/$2-cycles.json"
        "$py" check/circuit.py "$1" "$out/$2.csv" --mode "$mode" --route "$2" > "$out/$2.json"
    }
    run_profile "$movie" tour
    for name in nestopia bus-observer mesen fceumm; do
        raw=no
        if [ "$name" = nestopia ] && [ -n "${RGB_DIR:-}" ]; then
            mkdir -p "$RGB_DIR"
            raw="$RGB_DIR/$variant.rgb"
        fi
        "$bin/$name" "$rom" "$movie" "$out/$name.csv" "$raw" 2>"$out/$name.log"
        if [ "$raw" != no ] && [ "$reload" = 16 ]; then
            "$py" check/gauges.py "$rom" "$out/$name.csv" "$raw" >"$out/gauges.json"
        fi
    done
    cmp "$out/nestopia.csv" "$out/bus-observer.csv"
    cmp "$out/nestopia.csv" "$out/tour.csv"
    grep '^W ' "$out/bus-observer.log" | gzip -n > "$out/writes.log.gz"
    origin=$(awk -v r="$reload" '$1=="W" && $3=="C000" && $4==r {print int($2 / 29780.5); exit}' "$out/bus-observer.log")
    "$py" verify/registers.py "$out/writes.log.gz" $layout --cold --compare "$out/nestopia.csv" \
        --first-hud "$origin" --output "$out/ppu.csv" > "$out/ppu.json"
    "$py" check/circuit.py "$movie" "$out/nestopia.csv" "$out/bus-observer.csv" \
        "$out/mesen.csv" "$out/fceumm.csv" --mode "$mode" > "$out/compare.json"
    if [ "$mode" = 30 ]; then
        for sample in light dark tap; do
            "$bin/nestopia" "$rom" "$pad/$sample.pad" "$out/$sample.csv" no 2>"$out/$sample.log"
        done
        "$py" check/lamps.py "$out" > "$out/lamps.json"
        for route in hold wag; do run_profile "$pad/$route.pad" "$route"; done
    fi
    "$py" check/padcheck.py "$arc" --out "$out/cases" --core "$bin/nestopia" --roms "$variant" >"$out/controls"
    cat "$out/ppu.json" "$out/controls"
    echo "Passed $variant. Results in $out"
done
