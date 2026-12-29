#!/bin/sh
# Controller replays, TV self-tests, map coverage and observer. No GUI required.
set -eu
cd "$(dirname "$0")/.."
export PATH="$PWD/build/tools:$PATH"
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-2}"
export PYTHON="${PYTHON:-python3}"
export BUILD="${BUILD:-build}"
for tool in ca65 ld65 nestopia fceumm mesen observer; do
    if [ ! -x "build/tools/$tool" ]; then
        echo "Missing $tool. First run sh verify/tools.sh test" >&2
        exit 1
    fi
done
# LIGHTS=1 tests the optional edition without overwriting standard captures.
if [ "${LIGHTS:-0}" = 1 ]; then
    cart=sectors-lit
    set -- verify-sectors-lit verify-sectors-lit-pal verify-sectors-test-lit \
        verify-sectors-test-lit-pal check-map-lit
else
    cart=sectors
    set -- all verify verify-sectors-pal verify-sectors-test verify-sectors-test-pal \
        check-map replays
fi
make -j"${JOBS:-2}" "$@" OPENMP=-fopenmp FRONTEND=build/tools/nestopia \
    OTHER_FRONTEND=build/tools/fceumm THIRD_FRONTEND=build/tools/mesen
if [ "$cart" = sectors ]; then
    for file in Nesdoom.nes game.lbl game.map constants.inc; do
        cmp "$BUILD/$file" "$BUILD/sectors/$file"
    done
fi
"$PYTHON" verify/cartridge.py "$BUILD/$cart/Nesdoom.nes"
for dir in "$cart" "$cart-pal"; do
    "$PYTHON" verify/sector_timing.py "$BUILD/$dir" build/tools/observer
    "$PYTHON" verify/overlook.py "$BUILD/$dir" build/tools/nestopia build/tools/fceumm \
        build/tools/mesen --observer build/tools/observer
    "$PYTHON" verify/one_button.py "$BUILD/$dir/Nesdoom.nes" "$BUILD/$dir/choice" \
        build/tools/nestopia build/tools/fceumm build/tools/mesen
    # The movies in replays/ carry the standard cartridge checksums.
    if [ "$cart" = sectors-lit ]; then continue; fi
    region=NTSC
    if [ "$dir" = sectors-pal ]; then region=PAL; fi
    for action in open closed; do
        cmp "$BUILD/$dir/choice/$action.fm2" "replays/Door-$action-$region.fm2"
    done
    cmp "$BUILD/$dir/Hangar.fm2" "replays/Hangar-$region.fm2"
    cmp "$BUILD/$dir/Hangar-29.fm2" "replays/Hangar-29-$region.fm2"
done
