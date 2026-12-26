# Nesdoom V14 — physically interpolated, grounded source actors

Native NTSC NES reduced E1M1 port using **standard MMC5, 1 MiB PRG ROM,
256 KiB CHR ROM and built-in 1 KiB ExRAM extended attributes**. Same
256×144 native scene and sampled exact source-linedef background geometry
as V12/V13, 23 original reachable health/ammo pickups and original source
textures. No host renderer, extra processor, frame movie or audio. All
results are authentic emulator tests, not physical cartridge qualification.
This remains a reduced engine/one level and not original complete Doom AI.

## What changed

V13's local graph had real 16-unit steps, but a monster visually jumped
at each decision. V14 advances a physical fractional position along each
already legal edge in twelve native ticks (1.333 source units/tick).
Each live actor stores previous node, target node and phase in real 6502
RAM. A dead actor stops. Destination occupancy checks consider both ends
of another live actor's active segment. New decisions still depend on
live player position, source visibility and decreasing distance, not
camera direction or a prerecorded sequence.

Near-actor projection uses actual player fixed-point position and
4-source-unit relative samples. Far actors keep coarser half-cell
projection. Source WAD sector floor anchors approximate projected foot
height with a low-cost table. The same owner WAD's SPOS/POSS A/B sprite
frames supply wider 24×48 source poses with gait selected during physical
travel. Medium and crowded actors reduce width, height and pose variety.
This is not perfectly continuous screen-space animation: fine physical
positions are sampled into finite display positions and a few source poses.

The native PPU permits only eight sprites per scanline and 64 OAM entries.
The gun must remain foreground. Sprite composition reserves slots for gun,
marker, actors and pickups, conservatively narrows crowded bodies, omits
actor tiles entirely behind the opaque gun, and budget-checks pickup rows.
No pickup state is lost when its display is suppressed. The early wide
candidate passed a superficial scanline count but overran its available
OAM entries, corrupted sprite zero 28 callbacks and missed 4–5 scene
publications on four routes. A hard actor-slot capacity guard removes the
actual corruption. An exact unrolled OAM metasprite writer reduces cost;
final accepted ROM shows at most eight native sprites per visible line.
See evidence/rejected-comparison.json. These are genuine constraints, not
an emulator removal of sprite limits.

## Native evidence

- **114,166 callbacks**, 17 exact controller streams on each of the
  authentic unmodified Nestopia UE d071ee07... and FCEUmm b931a1e3...
  cores, actual 60.09881390 Hz NTSC. The tour reaches exit (mode 2),
  demonstrates actual player movement, damage, shooting and pickups.
  No active simulation/publication deadline misses. Across 54,741
  corresponding active callbacks, full 256-byte sprite OAM and live
  enemy/item/player/node/phase states agree exactly between cores.
- **418 real pursuit graph edges and 4,816 observed fractional physical
  substeps** across the two cores, with no >1 phase-increment jumps,
  dead actor motion, source impassable/closed-gate crossings, conservative
  radius-eight grid clearance violations or live actor pair overlaps
  in tested traces (center separation at least 16 source units).
  **42,978 player movement segments** show zero strict impassable or
  closed gate crossings against the original WAD lines. These are
  tested routes, not proof of every possible route/corner interaction.
- The matched stationary camera observes two real pursuits, three native
  sprite position changes, and four source pose tile transitions. The
  background remains identical throughout. Turning away produces the
  same actual physical actor phases, not a camera-triggered effect.
  The clamped independent projected floor reference at 31 actual
  callbacks reduces median OAM foot error **44.64→2.24 pixels** against
  V13, with mean **40.74→2.00 px**. This is one deliberately matched
  scene, not a universal sprite projection guarantee. Actual V13/V14
  captures show the difference separately from analytical reference.
- Matched occluded/revealed source-wall controls remain: 151.24 vs
  143.81 units from monster 2; blocked monster stays put and HP99;
  exposed monster takes two real steps and HP99→91. Ammo37→87 versus
  miss37, no duplicated pickup after reentry (ammo86), medkit +25 and
  reset identity pass. Original combat is still simplified.
- Static background raster audit exactly matches **15,261,696** held-out
  native RGB pixels per core (visible actors, items, live bottom two
  floor rows and HUD/crosshair excluded). It checks actual ROM CHR and
  selected live row/tile IDs, not a host-generated scene.
- Separate cycle observer across tour, stress, health-hit, random-51 and
  stationary-peek: minimum observed prepublication margin **546 CPU
  cycles** (stress), max logic span 21,275 and max publication span
  7,086 cycles. No universal worst frame or physical-hardware guarantee.
  Do not interpret 60 Hz physical state as 60 distinct image changes
  when the camera and actors remain stationary.

## Build and reproduce

Bring your own legal DOOM1.WAD or the owner's original supplied zip.
The WAD SHA-256 used is 1d7d43be501e67d927e415e0b8f3e29c3bf33075e859721816f652a526cac771.
No generated map/art/WAD/ROM is in this source tree. Requires C++ compiler,
Python with NumPy/SciPy/Pillow, cc65 (ca65/ld65). `make WAD=/path/to/DOOM1.WAD`
rebuilds the 1,310,736-byte iNES file. Independently rebuilt exact ROM
SHA-256 `c223726f3d12f92670e71e6425e8be297a8075a166a2af0674ad3a6d3f075dcb`.
See verify/README.md for authentic emulator checks and private proof
archive for exact controller streams, traces and clean reproduction.

Controller: Start begins/resets; D-pad up/down move forward/backward,
left/right turn; A shoots, B uses/open doors. Original level's source
geometry is subject to finite reusable strip representation, conservative
collision grid, source actor visibility dictionary and 8-pixel row/column
sampling. In particular, sprite ground anchor and local mid-edge
projection are approximate; do not conflate this with exact source Doom.
