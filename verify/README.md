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
    build/nestopia-check build/Nesdoom-v17-source-materials.nes build/unused.pad build/tour.csv no build/way.txt build/tour.pad
    build/nestopia-check build/Nesdoom-v17-source-materials.nes build/tour.pad build/replay.csv no
    cmp build/tour.csv build/replay.csv
    build/fceumm-check build/Nesdoom-v17-source-materials.nes build/unused.pad build/fce.csv no build/way.txt build/fce.pad

The optional waypoint pilot reads current position/orientation and emits normal
controller bytes; it cannot write game memory. Each core independently
consumes the waypoint plan. A line "-1 256" in the route requests a full turn
with controller buttons. For the exact stress panel use the five-spin plan in
the delivered proof archive. Replay reproduces fixed input streams per core.

Alternative source-space route to sector 13's nukage/bridge area (generated
from source geometry, never packed into the ROM):

    python verify/zigzag_way.py /path/to/DOOM1.WAD build build/zigzag-way.txt
    PARK_YAW=128 build/nestopia-check build/Nesdoom-v17-source-materials.nes build/unused.pad build/zig.csv no build/zigzag-way.txt build/zig.pad
    PARK_YAW=128 build/fceumm-check build/Nesdoom-v17-source-materials.nes build/unused.pad build/zig-fce.csv no build/zigzag-way.txt build/zig-fce.pad

Record actual pixels without the pilot:

    build/nestopia-check build/Nesdoom-v17-source-materials.nes build/tour.pad build/video.csv - | ffmpeg -f rawvideo -pix_fmt rgb24 -s 256x240 -framerate 60098814/1000000 -i - -an -vf scale=768:720:flags=neighbor -c:v libx264 -crf 19 -pix_fmt yuv420p -movflags +faststart tour.mp4

Actual NMI/simulation/publication counts are the cadence measure. The older
headless view/scenery hash rectangle remains fixed for cross-version trace
compatibility; it is not a full wider-viewport hash. The independent raster
audit below explicitly covers the new 144-pixel scene. Source geometry
cross-check uses the owner WAD and comparison V1 trace:

    python verify/geometry_check.py /path/to/DOOM1.WAD build/layout.json build/tour.csv /path/to/v1-tour.csv build/geometry-evidence

Build a separate read-only ray dump executable:

    cc -O2 -I"$INC" verify/headless-raydump.c "$PWD/deps/nestopia/libretro/nestopia_libretro.so" -o build/nestopia-rays
    cc -O2 -I"$INC" verify/headless-raydump.c "$PWD/deps/fceumm/fceumm_libretro.so" -o build/fceumm-rays
    RAYDUMP=build/rays.bin build/nestopia-rays build/Nesdoom-v17-source-materials.nes build/tour.pad build/ray-trace.csv no
    RAYDUMP=build/fce-rays.bin build/fceumm-rays build/Nesdoom-v17-source-materials.nes build/fce.pad build/fce-raytrace.csv no
    BASE=$(sed -n 's/^APPEARBASE=//p' build/region.inc)
    OUTER=$(sed -n 's/^OUTERBASE=//p' build/region.inc)
    python verify/compare_extended.py /path/to/DOOM1.WAD build/layout.json /path/V7.nes /path/V7.csv /path/V7-rays.bin build/Nesdoom-v17-source-materials.nes build/tour.csv build/rays.bin build/exram-row-tiles.json --base "$BASE" --outer "$OUTER"
    python verify/raster_audit.py build/nestopia-check build/Nesdoom-v17-source-materials.nes build/tour.pad build/tour.csv build/rays.bin --base "$BASE" --outer "$OUTER" --height 18
    python verify/raster_audit.py build/fceumm-check build/Nesdoom-v17-source-materials.nes build/fce.pad build/fce.csv build/fce-rays.bin --base "$BASE" --outer "$OUTER" --height 18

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

## Exact source geometry checkpoint

See pose_geometry.py for the unsnapped pose comparison. Baseline V10
uses read-only full RAM snapshots; the candidate uses ray dumps.
The six actual pad streams are in the private proof archive, with
corresponding CSV and ray data. The candidate capture directory has
NAME.csv and NAME-rays.bin (use --suffix "" for those paths).
The exact new appearance IDs are 13-bit (up to 6144 selected).
For the new raster audit, provide --bottom-base BOTTOMBASE from
region.inc, as well as --base and --outer. This decodes the exact
lower-three-row dictionary. The actual independent source reference is
computed from the owner WAD at each measured camera position.

## Integrated panel

Use verify/pickup_routes.py and panel_inputs.py to prepare the hit/miss,
reset, re-entry and random-controller replay inputs. Use headless-fullram.c
with RAYDUMP set to get read-only 2048-byte captures. Run
    python verify/pickup_qualification.py /path/to/DOOM1.WAD build/layout.json captures build/Nesdoom-v17-source-materials.nes
For raster audit include --pickup-ram for each core capture. The earlier
V11 geometry comparison is independently preserved by exact selected
strip-ID checks on the six geometry streams.

## Local pursuit source controls

Build verify/headless-no-fire.c against an authentic core the same way as
headless-fullram.c. The optional waypoint pilot emits only controller
bytes, with NO_FIRE=1 disabling its ordinary auto-shot button.

    python verify/pursuit_routes.py /path/to/DOOM1.WAD build/layout.json build/profile-ptr.txt build/enemygraph-preview.json build
    NO_FIRE=1 PARK_YAW=51 build/no-fire build/Nesdoom-v17-source-materials.nes build/unused.pad captures/occluded.csv no build/occluded.txt build/occluded.pad
    NO_FIRE=1 PARK_YAW=59 build/no-fire build/Nesdoom-v17-source-materials.nes build/unused.pad captures/revealed.csv no build/revealed.txt build/revealed.pad

PARK_YAW values come from the generated pursuit-control.json. Use RAYDUMP
for actual read-only RAM captures. The private proof archive contains
all exact tested pad streams, including stationary-peek (occluded input
followed by thirteen forward ticks and 180 idle ticks), and wait-visible
/ turning-away controls. Replay on both authentic cores. The player
position and enemy states are observed, never overwritten. For all
captures:

    python verify/combat_qualification.py /path/to/DOOM1.WAD build captures build/Nesdoom-v17-source-materials.nes

The current bounded pursuit node state lives in internal RAM $0690..$069b.
The graph and visibility masks are generated strictly from the supplied
WAD source and conservative collision data.

## Continuous actor qualification

The actor previous node is $0520..$052b, physical phase (0..12) is $052c..$0537, and target node is $0690..$069b. All three are read-only observed live counters/indices. OAM $0200..$02ff is compared across cores; every visible eight-pixel sprite counts toward the scanline limit even if its tile is transparent. The proof archive preserves the earlier unbounded-wide failure as well as the final image/video, controller bytes and RAM traces. The source-floor projection reference uses independent original WAD BSP sectors and focal length 192.

## Combat and exact floor qualification

Use the 22 controller inputs in the private proof. Native health is observed at $05e8..$05f3, hit counter $0016, most-recent corpse index $06e5, hurt actor and timer $06e3..$06e4. `verify/type1_routes.py` creates independent source-type-3004 waypoint routes. The visual-only control is created with `python verify/make_visual_control.py src/game.s build/noeffects.s`; compile with ca65/ld65 and the same generated build inputs. `verify/visual_effects.py` compares ordinary RGB capture frontends on combat-hit.pad with --ram set to native candidate full RAM and optional --gallery. The floor work comparison uses verify/floor_performance.py with rejected crowd and accepted cycle observer streams. The proof archive includes actual rejected expanded path conditions recovered from the same source algorithms.

## Native HUD qualification

`verify/hud_qualification.py` uses all V15 inputs plus hud-death-reset.pad. Use ordinary read-only full-RAM native captures; `verify/hud_state_check.py` compares every non-title V16 callback with the same V15 state and OAM bytes. The new death/reset route uses the previous stationary-peek input, a 2500-tick wait for real damage/death, Start and 120 idle ticks. `verify/hud_audit.py` uses candidate actual ROM, pad, CSV trace, full RAM, generated hud-preview.json and authentic headless frontend; read-only pixel RGB is matched to expected final cartridge patterns selected by actual live state. Face state $06eb. Use the fixed observed preceding-callback presentation lag, not arbitrary alignment. No host rendering of gameplay.

## Source floor material qualification (V17)

Use the exact 23 ordinary controller streams and full read-only RAM/CSV
captures in the private proof, recorded independently on both pinned
cores. Compare game state and OAM against V16:

    python verify/gameplay_preservation.py v16_captures v17_captures
    python verify/hud_qualification.py DOOM1.WAD build v17_captures build/Nesdoom-v17-source-materials.nes

`verify/source_materials.py` independently intersects original source
linedefs and floor sectors at the actual native unsnapped poses. `verify/
native_floor_rgb.py` compares actual captured RGB hue classes, restricted
to source-common floor tiles clear of OAM at the same preceding-publication
poses (no convenient per-frame alignments). Gate-conditioned columns are
actually read from native internal RAM. Use the -h options with the
two builds, actual source data and actual independent core frontend
paths; the proof contains the original capture CSVs and per-pose results.
The raster audit uses the final ROM's correct dynamic cartridge layout:
base PRG bank 107, outer attributes bank 4, bottom appearance base 6144.
The separate HUD death/reset audit proves actual RGB and live health
face state. Source assembly and build specify all memory assumptions;
no ROM or derived art is checked in. Publication cadence, actual
distinct image hashes, and minimum CPU margin are separate metrics.

## V18 art dictionary qualification

Build using make v18 WAD=owner-provided-input. The V17 baseline build is
unchanged. collect_perspective.py uses disjoint whole-cell source ray
samples and refit_perspective.py creates the final native immutable CHR
patterns and top 15 appearance row selector bytes. Both actual palettes
measured on stock cores. native_perspective_audit.py compares actual
RGB on fixed unsnapped ordinary controller streams with the independent
source-linedef view; no gameplay inputs in fitting. Use the provided
23 plain input files, original authentic core frontends and read-only
RAM. Native qualification and the raster observer need no artificial
camera movement; compare V17/V18 with gameplay_preservation.py, then run
hud_qualification.py and raster_audit.py as in V17. The actual new
palette values are independently learned by RGB audit.
For cycle data set CYCLES=1 on verifycycle, then
python verify/cycle_summary.py path/to/cycle/logs.

## V20 wall family + exact timing qualification
Build using make v20 WAD=owner-provided-input (default make also V20).
This includes original WAD texture-family export, bounded packed
geometry, exact native floor assembly, and structured source-family
art fitting. The separate v20-blue-display-study target is an optional
appearance-only experiment, not the main ROM.

Run the original 23 ordinary controller files on both pinned cores,
collect read-only full RAM. Use gameplay_preservation.py and
hud_qualification.py for physical world, OAM, item/actor/combat parity.
Use source_family_audit.py with the original material panel and both
build metadata directories (actual art output rows/appearance arrays +
original region.inc/layout.json). Native_family_threeway.py compares
actual RGB across V18, V20 main and optional blue study on fixed
unsnapped controller poses. Static raster audit now uses
base 105, outer 4, bottom-base 6144, height 18. Cycle observer
CYCLES=1; cycle_summary.py reports actual marker deltas.
