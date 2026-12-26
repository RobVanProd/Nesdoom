# Nesdoom V15 — real multi-hit combat and exact floor work reduction

Native NTSC NES reduced E1M1 port using **standard MMC5, 1 MiB PRG ROM,
256 KiB CHR ROM and built-in 1 KiB ExRAM extended attributes**. Same
256×144 native view, owner WAD source geometry and textures, 23 reachable
health/ammo pickups, 144 source-local actor graph nodes and continuous
physical movement as V14. No host renderer, extra processor, prerecorded
movie or audio. Authentic independent emulators, not a physical cartridge
qualification; not the complete original Doom engine.

## Real gameplay

Nine selected source shotgun guys (editor type 9) begin with 30 HP;
three former humans (type 3004) begin with 20 HP. Source health values
from [id Software's original Doom `info.c`](https://github.com/id-Software/DOOM/blob/master/linuxdoom-1.10/info.c).
The reduced game uses ten damage per valid shot rather than the original
random damage and original actor combat implementation. The target is the
nearest eligible source-visible actor aligned to the previous displayed
view. Ammo is consumed even on misses. Frags increment on actual zero
health. A seven-tick contrasting sprite palette marks nonlethal hits.
Dead actors stop moving, cannot attack or be targeted. The last killed
actor can be drawn with supplied WAD SPOSL0/POSSL0 at its frozen physical
position, when the finite OAM budget is not needed by visible live actors.
This is only one visible persistent corpse, not full original death animation.

## Exact performance changes and rejected builds

The first full-health combat build missed one stress-route publication
while a sustained two-actor crowd repeatedly emitted and shrunk the first
metasprite. Reuse the previous narrow choice in this stable overlap;
a just-separated first actor may remain narrow for one callback.
Two additional source-human paths then exposed two missed publications on
one path in both cores and one on the other in FCEUmm. The first of those
also exposes a miss on the previous V14 ROM. Prior V14 qualification is
valid on its tested panel, not universal. These controls were reconstructed
and reproduced after a cloud executor reset; the new evidence archive
preserves their raw cycle/controller records.

The accepted build composes the two immutable floor class/bank lookups
into one exact table and expands the sixteen fixed column pairs at assembly
time instead of indexing and branching a loop. On 5,260 paired instrumented
stress callbacks every floor span got faster: median **3,108→2,597 cycles**
(saving 511), peak 3,846→3,248; paired minimum margin602→1,183 cycles.
Controller, selected tiles and display data are unchanged. The expanded
source-human routes now pass on both authentic cores without hiding misses.

## Native qualification

The published evidence is regenerated from the byte-identically recovered
ROM after the original cloud workspace reset. See `evidence/qualification.json`
for actual full-panel outcomes, `cycles.json` for separate observer proof,
`raster-nestopia.json`/`raster-fceumm.json` for independent native scene
pixel equality, `floor-optimization.json` for paired native CPU results,
`effects-*.json` for actual masked flash and source corpse pixel changes
versus a visual-only disabled control. The exact 22 controller streams
and read-only captures are in the private proof zip. The final full tour
ends in mode 2 with 79 health, 34 rounds and 1 actual frag.

Source-geometry checks are against original WAD lines and sampled
conservative grid clearance. Physics is a reduced fixed-source local actor
model. Source visibility and strip appearance are finite samples; OAM can
suppress pickups/actors under budget constraints. A corpse may be behind the
foreground gun or offscreen. A 60Hz publication must not be counted as a
distinct visual image if the scene is stationary. Physical-cart and all
possible player-input deadline guarantees are unproven. The lower black
border is real timed forced-blank scene publication; it is not spare visible
playfield without a new timing architecture.

## Build and reproduce

Bring your own legal DOOM1.WAD or original owner-provided archive.
WAD SHA-256 1d7d43be501e67d927e415e0b8f3e29c3bf33075e859721816f652a526cac771.
Requires C++ compiler, Python NumPy/SciPy/Pillow and cc65 (ca65/ld65).
`make WAD=/path/to/DOOM1.WAD` rebuilds the 1,310,736-byte iNES ROM.
Clean recovery after executor reset reproduced the **exact SHA-256**
`4f0035201c223d097f303fd9d5d90a297d16bd4795de6d25cc09fc590f23df76`.
No WAD, generated map/art, ROM or video checked into this source tree.
See verify/README.md and the private proof archive for exact replay.

Controller: Start begins/resets; D-pad up/down forward/backward, left/right
turn; A fires, B uses/open doors. All native video is silent.

### Regenerated qualification results

- 138,200 native callbacks (22 streams on each of the two independent
  unmodified cores, 60.09881390 Hz NTSC); zero active NMI/sim/publication
  misses, exact observed actor health/phase/node, player/item and OAM parity.
  49,744 player movement segments, 568 actual legal pursuit edges and
  6,816 fractional actor substeps across both cores; no tested source
  impassable/closed-gate crossings, illegal/substep clearance violations,
  dead actor travel, overlaps, OAM corruption or >8 sprites per scanline.
- 350 actual shots across both cores, 60 confirmed hits with all expected
  ammo/HP/frag effects, zero source-wall/gate hits. Type 9 30→20→10→0,
  type 3004 20→10→0 on two independently routed controls. The matched
  blocked three-shot control consumes three rounds but no health.
  Last corpse remains physically frozen and visible after turning away/back;
  native reset reproduces the three hits and full initial enemy health.
  676 actual corpse-OAM draw callbacks across the whole panel.
- Actual RGB visual-only control (same player, health, actor phase, source
  geometry, target and display state) changes up to 204/136 pixels for
  hit flash, 90/89 for corpse in each authentic core's selected native
  sprite rectangle. Present on 14/14 hit flash and 43/42 corpse compared
  callbacks; other changed pixels counted separately, not attributed to
  corpse or flash. Authentic captures are in private Library.
- Exact 14,570,496 held-out static scene pixels per core, with actors,
  pickups, gun/crosshair and dynamic bottom rows masked. Dynamic floor
  display, selected geometry and OAM exactly match the rejected crowd
  candidate on 11,665 actual corresponding callbacks. Reproduced
  every previously stated paired floor timing number after cloud reset.
- Separate four-route cycle observer measured minimum 448-cycle
  prepublication margin on the new type-3004 path, max publication span
  7,086 cycles. Existing source footprint and timing guards unchanged.
