# V25 — shared spatial native view codec

Separate bounded E1M1 spawn-room proof, successor to V24
`367019dbd5316721cc7fa5d314288bd2db0f484c`. V21 is still the separate playable
full-Hangar combat demake. Room movement, reverse, angles, actual source
collision and reset are live. All doors closed, no enemies. No host
rendering, recorded trajectory, custom mapper, physical-console claim or
music. Hardware remains ordinary MMC5 with **1 MiB PRG ROM, 256 KiB CHR
ROM, internal 1 KiB ExRAM**. Actual 224×144 viewport inside 256×240
native output at 60.098814 Hz.

## Architecture

V24 used raw 576-byte selector views, all 126 native PRG data banks
full at 1764 states. V25 makes 96 2×2 and 24 4×2 spatial native tile
blocks, each with a shared dictionary of up to 256 actual legal CHR
selector codewords. Each of 120 independent PRG banks contains 6128
source-state index bytes padded to 6144, followed by transposed 256-byte
dictionary planes. Merged neighborhoods chosen by the least measured
weighted actual source fidelity penalty, not any controller route.
Source pixels never reach the NES; original V23/V24 CHR remains exact.
The 6502 selects the geometry view state, then expands each block
using normal bank registers, indexed native loads and stores into a
576-byte CPU RAM buffer during active display. The code is ordinary
6502 in PRG bank125, not an external renderer, and uses unchanged safe
sprite-zero/forced-blank timing for the final ExRAM publication.
Axis mapping banks120–123, ordinary medoid table124. Fixed code and
collision map preserved. The new source atlas fits **6128** distinct
source camera states, 3.47× V24.

For all 1700 legal physical source cells, all eight movement-axis
key yaw headings use exact source longitudinal depth in their same
source-sector connected lateral run. Regular lane spacing is 3
physical grid cells along cardinal cross-sections, 4 cells in
diagonal cross-sections, phase fixed by original source spawn.
No choice based on input path. Mean lateral error 1.36–1.39u
cardinal, 2.98u diagonal; worst 4u cardinal, 8.49u diagonal.
For remaining 32 key headings retain all 36 old source spatial
medoids and add 31 via geometry-only global coverage improvement.
Mean camera error6.16→4.18u, worst12→10u. Original camera yaw
pan/overscan still native. The movement and collision grid is
byte-identical to V24.

Memory: 735,360 state-index bytes +147,456 dictionary bytes =
882,816 logical bytes for the full visual codec, versus direct
3,529,728 bytes. 100,224 bank padding, six lookup/code banks and
fixed native code. Actual cartridge same 1,310,736 bytes including
16-byte header. Source 4×4 weighted RGB MSE169.55 direct dense
native descriptors→189.17 shared (11.6% added error). Earlier
independently held-out codec study found same-rate per-tile nibbles
degraded source error more severely; adaptive larger neighborhoods
are the meaningful memory reduction. Compiler independently tested
vectorized source projection vs original scalar reference: 12
poses RGB/category/depth exact. Fresh full V25 source compilation,
encoding, fitting and assembly reproduced ROM and 11 generated file
hashes exactly; host compiler numbers are not native timings.

## Physical input and visual validation

18 native controller streams ×2 production NES cores: 19,778
callbacks /19,652 active, 3,646 physical movement segments, 1,268
source wall stops, 1640 declared bounded-edge stops, 34 resets,
minimum independent swept source clearance14.56u; exact original
V24 physical movement/input/angles on every shared and added
stream. All native decoded CPU selector RAM matches independent
ROM dictionary decode. Zero source-linedef crossings, zero missed
publications, max8 OAM sprites per scanline. Native PPU RGB exact
on 14,003,520 held-out visible pixels/core, border and lower
marker bands zero wrong pixels. 2266 instrumented native stress
callbacks: peak logic+source selection+decode7069 cycles, minimum
remaining time before safe blank14,838 cycles, final ExRAM
publication4631 cycles, complete by27193 (V24 ≤27232), zero late.
This is emulator-qualified, not physical cartridge testing or a
60-fps promise for the whole game.

Fixed-yaw source controls, identical physical input/core RGB.
Count changes only on real physical movement; no blocked-tick
penalty or frame interpolation.

| Control | Real moving ticks | V24 RGB distinct | V25 RGB distinct | V24→V25 p95 holds | Nestopia true source delta corr |
|---|---:|---:|---:|---|---|
| Four prior natural cardinal lanes |279|279|279|1→1|mixed regression, below|
| Prior six-cell offset |62|13|62|11→1|.331→.621|
| New odd-cell offset |61|15|61|9→1|.275→.604|
| NE |42|9|42|6.5→1|.163→.328|
| SE |36|7|36|6→1|.080→.630|
| NW |42|8|42|6→1|.198→.365|
| SW |36|9|36|6.5→1|−.019→.620|
| Diagonal offset |51|13|51|7→1|.177→.250|
| Oblique heading outside eight axes |56|6|12|11→6|.303→.307|
| Full stationary turn |256|256|256|1→1|.633→.568|

Thus all 330 physically moving ticks of the two offset and five
diagonal controls now have real distinct image states (74 before).
Actual scalar source projection at each exact physical pose confirms
meaningful fidelity gains in all seven: Nestopia graded RGB MSE
off-axis181→111, odd189→117, NE139→104, SE956→415,
NW129→99, SW2173→435, diagonal offset137→118. FCE independently
corroborates. In contrast, the four natural lanes retain all real
distinct frames but shared codewords cost some spatial detail and
motion correlation (e.g. south .607→.448, RGB MSE140→154 on
Nestopia; east/west RGB MSE +18–20%). V24 should remain the higher
detail fallback for those already covered lanes. V25 stationary
turns remain genuinely continuous in frame cadence, but not
pixel-identical to V24.

Independent source geometric patch tracking: 324 exact scalar
reference poses, source feature depth projects physically to the
next camera; same source category, source depth and source-only
patch correlation required. On five diagonal controls, native
confident same-direction patch matches34→249 Nestopia, 34→247
FCEUmm. Example SE native signed radial progress −0.23→2.25px
with source2.95px; SW0.10→2.01 with source3.00px.
Native raw local displacement errors are mixed (and some low-motion
offset/cardinal tracks worsen); visually changing tiles are not
equivalent to every ground-truth texture edge moving correctly.

Independent mixed movement/turn source check at 828 source poses:
33 V24 old within-key coverage entry/exit transitions, actual
source temporal absolute error5.305→3.655 Nestopia,
5.061→3.583 FCE, confirming reduced old coverage pop. 123
remaining transfers between axis and ordinary key heading families
have lower still source error but worse temporal delta MAE
9.843→11.467 (FCE9.626→11.507). This is an unresolved transfer
seam, not a universal continuity pass. Oblique physical translation
still holds in some frames.

## Reproduction

No WAD, raw proprietary source art, generated ROM, native CHR or
music included in Git. The authorized owner supplies their own
DOOM1.WAD or original doom-box.zip. Use Python NumPy, SciPy, Pillow,
scikit-learn, standard cc65, DejaVu font and existing core harness
as in previous roomlab/scrollroom documentation.

```sh
sharedroom/build.sh /path/to/owner/doom-box.zip /tmp/v25
# or using independently rebuilt exact V23 and V24 data:
sharedroom/build.sh owner.zip /tmp/v25 /tmp/v23 /tmp/v24
python sharedroom/verify/route_inputs.py /tmp/v25-inputs
```

ROM SHA256 `62b511bb614029f390326208efd50d97dcfcedcfa722d327b5902ae3e82cb7f0`.
For native audits, new core captures stored in `<run>/captures` and
V24 comparison captures in `<run>/v24-controls` or sibling
`depthrow-final/captures`. Keep native CSV/full 2048-byte RAM dump per
callback for all routes, and actual RGB files for visual routes.
Core suffix `-fce`. No RAM mutations.

```sh
python sharedroom/verify/native_qualification.py owner.zip /tmp/v25 <run>/captures /tmp/v25/Nesdoom-v25-shared-view-room.nes --lateral
python sharedroom/verify/raster_audit.py /tmp/v25/Nesdoom-v25-shared-view-room.nes <run>/captures /tmp/v25 --stride 5
python sharedroom/verify/depth_motion.py owner.zip /tmp/v25 <run>
python sharedroom/verify/transition_motion.py owner.zip /tmp/v25 <run>
python sharedroom/verify/radial_edges.py owner.zip /tmp/v25 <run>
python sharedroom/verify/cycle_summary.py <run>/captures
```

Matched videos use actual NES core frames, compile no commercial
audio, no interpolation, captions outside native raster.
Complete source, test inputs, traces and manifest in private proof.

## Scaling limit

This codec materially reduces data per explicit view to 120 bytes
plus shared dictionaries; an illustrative coarse full-Hangar grid
3146 ×40 stored yaw keys would still require 15.10MB of indices
alone (vs 72.48MB direct selectors), not yet within the 1MiB
cartridge. Practical next step is true connected wider geometry
and local dictionary/working-set rate distortion, not a larger
camera movie or stock-hardware overclaim. Preserve V24/V25 and
full-Hangar V21 independent.
