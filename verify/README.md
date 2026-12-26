# Reproduce with authentic emulators

Build Nestopia UE at d071ee07c39b5501bb7de5122beae05e11649fc6 and FCEUmm at
b931a1e327064cd62df9f46ef9263172b8f58ef5. No observer or emulated-memory
writes in the acceptance and capture builds.

    git clone https://github.com/libretro/nestopia deps/nestopia
    git -C deps/nestopia checkout d071ee07c39b5501bb7de5122beae05e11649fc6
    make -C deps/nestopia/libretro -j4
    git clone https://github.com/libretro/libretro-fceumm deps/fceumm
    git -C deps/fceumm checkout b931a1e327064cd62df9f46ef9263172b8f58ef5
    make -C deps/fceumm -j4
    make WAD=/path/to/DOOM1.WAD
    INC=deps/nestopia/libretro/libretro-common/include
    cc -O2 -I"$INC" verify/headless.c "$PWD/deps/nestopia/libretro/nestopia_libretro.so" -o build/nestopia-check
    cc -O2 -I"$INC" verify/headless.c "$PWD/deps/fceumm/fceumm_libretro.so" -o build/fceumm-check
    python verify/waypoints.py build --tour
    : > build/unused.pad
    build/nestopia-check build/Nesdoom-v10-pickups.nes build/unused.pad build/tour.csv no build/way.txt build/tour.pad
    build/nestopia-check build/Nesdoom-v10-pickups.nes build/tour.pad build/replay.csv no
    cmp build/tour.csv build/replay.csv
    build/fceumm-check build/Nesdoom-v10-pickups.nes build/unused.pad build/fce.csv no build/way.txt build/fce.pad

The optional waypoint pilot reads current position/orientation and emits normal
controller bytes; it cannot write game memory. Each core independently
consumes the waypoint plan. A line "-1 256" in the route requests a full turn
with controller buttons. For the exact stress panel use the five-spin plan in
the delivered proof archive. Replay reproduces fixed input streams per core.

Alternative source-space route to sector 13's nukage/bridge area (generated
from source geometry, never packed into the ROM):

    python verify/zigzag_way.py /path/to/DOOM1.WAD build build/zigzag-way.txt
    PARK_YAW=128 build/nestopia-check build/Nesdoom-v10-pickups.nes build/unused.pad build/zig.csv no build/zigzag-way.txt build/zig.pad
    PARK_YAW=128 build/fceumm-check build/Nesdoom-v10-pickups.nes build/unused.pad build/zig-fce.csv no build/zigzag-way.txt build/zig-fce.pad

Record actual pixels without the pilot:

    build/nestopia-check build/Nesdoom-v10-pickups.nes build/tour.pad build/video.csv - | ffmpeg -f rawvideo -pix_fmt rgb24 -s 256x240 -framerate 60098814/1000000 -i - -an -vf scale=768:720:flags=neighbor -c:v libx264 -crf 19 -pix_fmt yuv420p -movflags +faststart tour.mp4

Actual NMI/simulation/publication counts are the cadence measure. The older
headless view/scenery hash rectangle remains fixed for cross-version trace
compatibility; it is not a full wider-viewport hash. The independent raster
audit below explicitly covers the new 144-pixel scene. Source geometry
cross-check uses the owner WAD and comparison V1 trace:

    python verify/geometry_check.py /path/to/DOOM1.WAD build/layout.json build/tour.csv /path/to/v1-tour.csv build/geometry-evidence

Build a separate read-only ray dump executable:

    cc -O2 -I"$INC" verify/headless-raydump.c "$PWD/deps/nestopia/libretro/nestopia_libretro.so" -o build/nestopia-rays
    cc -O2 -I"$INC" verify/headless-raydump.c "$PWD/deps/fceumm/fceumm_libretro.so" -o build/fceumm-rays
    RAYDUMP=build/rays.bin build/nestopia-rays build/Nesdoom-v10-pickups.nes build/tour.pad build/ray-trace.csv no
    RAYDUMP=build/fce-rays.bin build/fceumm-rays build/Nesdoom-v10-pickups.nes build/fce.pad build/fce-raytrace.csv no
    BASE=$(sed -n 's/^APPEARBASE=//p' build/region.inc)
    OUTER=$(sed -n 's/^OUTERBASE=//p' build/region.inc)
    python verify/compare_extended.py /path/to/DOOM1.WAD build/layout.json /path/V7.nes /path/V7.csv /path/V7-rays.bin build/Nesdoom-v10-pickups.nes build/tour.csv build/rays.bin build/exram-row-tiles.json --base "$BASE" --outer "$OUTER"
    python verify/raster_audit.py build/nestopia-check build/Nesdoom-v10-pickups.nes build/tour.pad build/tour.csv build/rays.bin --base "$BASE" --outer "$OUTER" --height 18
    python verify/raster_audit.py build/fceumm-check build/Nesdoom-v10-pickups.nes build/fce.pad build/fce.csv build/fce-rays.bin --base "$BASE" --outer "$OUTER" --height 18

The actual CHR bytes, selected live strip IDs, row-bank selector and palette
are independent of the source-linedef reference. The reference is not an
original Doom executable or host-supplied gameplay. The raster audit trains
on every fourth sampled core RGB capture, tests on disjoint captures, excludes
enemy-visible frames, potential player/muzzle/crosshair regions and last
two dynamically sampled floor rows. A fixed one-callback lag is observed,
not chosen separately per frame. No assertion of untested physical hardware.

The optional Nestopia cycle observer patch belongs on a separate profiling
core with CYCLES=1. RAM $004A phases 1 logic entry, 2 render start, 7 spatial/gate
resolution complete, 8 strip dirty update, 9 floor complete, 3 sprite entry,
4 pre-publish complete, 5 publish start, 6 upload complete, 10 deferred restore
complete. No observer in the accepted ROM capture cores.

Material fit is automatically rebuilt by make using src/tune_art.py --rich.
The generated appearance-training.npz is strictly an offline list of reusable
column appearance selections at reachable cell-centres; no training frame
is entered into cartridge data. The fitter modifies only CHR tile bits, and
the signed-off gameplay palette accent is ordinary PPU palette color $17.

To compare actual source-wall RGB between prior V8 and V9, use
landmark_art_comparison.py with the original V8 trace/pad/dump plus V9's
trace/pad and build/exram-row-tiles.json. See --help. It computes original
source-linedef reference views at the preceding published controller pose
(the measured raster presentation lag), only compares overlapping wall
regions, and separately includes 48 fresh poses outside every fitting cell.
Use --alternate for the separate sector13 route. The original source and
actual NES RGB galleries are visibly distinguished. Running source/render
comparison requires numpy and Pillow.

## Pickup and fresh-controller panel

Build headless-fullram.c exactly like headless.c against each core.
The RAYDUMP option is a **read-only** full 2048-byte internal RAM snapshot.
Generate source-aware pickup waypoint plans without reference to any
desired video: python verify/pickup_routes.py build build/zigzag-way.txt.
Use the waypoint pilot with PARK_YAW=128 to capture the four actual hit/miss
streams, then use python verify/panel_inputs.py build to derive the
two controlled reset/re-entry streams and three arbitrary seeded streams.
Replay each exact stream on both independently compiled cores.

The privately delivered proof zip includes the actual tested inputs, raw
CSV trace and full RAM data. For each route name in qualification.py the
capture directory should contain NAME.csv / NAME-fce.csv and
NAME-ram.bin / NAME-fce-ram.bin.

    python verify/pickup_qualification.py /path/to/DOOM1.WAD build/layout.json captures build/Nesdoom-v10-pickups.nes

For the raster audit, add --bottom-base value from BOTTOMBASE in region.inc
and --pickup-ram captures/tour-ram.bin (respective core RAM) to the previous
commands. The first 15 rows' attribute bytes remain in the old appearance
bank; the exact lower-three-row triple dictionary is decoded separately.
