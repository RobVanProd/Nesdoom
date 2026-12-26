# Nesdoom V20 — source wall families and exact native timing repair

Separate research candidate based on V18 (parent commit
95371b896cbb381f7f906a3f5138a4cb5be5755d). Same standard MMC5 cartridge:
1 MiB PRG ROM, 256 KiB CHR ROM, built-in 1 KiB ExRAM extended attributes.
Real 6502/PPU, 256×144 playable scene plus 24px actual live HUD.
Physical console not qualified. No additional graphics processor, host
renderer, pre-recorded gameplay or music/audio. Lower black area is the
necessary timed blank publication interval, not unused visible pixels.

## Why source wall identity matters

The user's supplied 744×700, 34.733-second video contains 1,042 frames
at 30fps, with coherent perspective wall panels, bright blue displays,
floor grids and lights. Video alone does not determine its machine,
mapper, input path or verified native 60Hz. Benj Edwards explains the
BX3D scene codec on his project page (https://www.bxfoundry.com/bx3d/):
River Fork stores 32 precomputed camera directions and reuses 8x8 tiles,
while actual character position and occlusion are live. That is useful
architecture precedent, not independent verification of the user's
third-party Doom footage or full original Doom.

In our V18, 11,519 source center directions use the same appearance 2610
for COMPTILE, yet the broadly grouped material and palette fitting often
selects gray or green pixels for a black-and-blue original screen.
Sixty independent source rays confirmed COMPTILE at all 1,080 sampled
wall-row centers. Local gray patches are portions of that same source
texture, not proof that the texture name changes. The V20 offline
exporter classifies *actual original WAD texture mean colors* into
warm/green/blue/gray before projection and appearance grouping, replacing
the old broad filename-based groups and using a true blue-wall palette.
Physical map.bin and physics.bin reproduce byte-for-byte.

New source appearance packing retains 6,144 geometric strips, 320 dense
rows and 1,024 phase records. Zero weighted geometry-category mismatch in
offline codebook substitution. Block dictionary 36,581→34,766 entries;
raw banks 112→110, freeing 16 KiB without expanding the cartridge. Held-
out subcell geometric row errors 44,114→43,559/1,271,700. The art fit
retains source family selector for walls, source WAD perspective patches
and real measured palette values; training uses whole disjoint source
cells, no recorded route or third-party video pixels.

## The performance failure and exact fix

The first V20 candidate missed the actual publication for one callback
on combat-type1-9, despite zero reported late flags: native publication
counter was one behind at callback1725. Logic completed at cycle22,679,
after the sprite-zero deadline near22,498. That candidate was not
qualified. The optimized 6502 floor sampler keeps the world-coordinate
low-byte in X and avoids checking an already-known occupied first floor
column twice. All actual prior texture/palette selector values are
computed identically; no change to collision, terrain or floor law.

Direct native read-only RAM on stress and the hard route through the
failed simulation stage: **3,515,392 display bytes**, 659,136 bottom
floor row bytes and all OAM bytes compared with zero differences.
17,583 aligned active stage world/display checks also exact. Hard
callback1725 now finishes by cycle22,255 and publishes on the same
callback; five observed hardest routes retain a minimum **245-cycle**
prepublication margin, max publication 7,035 cycles. V18 min63 and V16 min448. No universal deadline
claim or physical cartridge test.

## Native qualification

- Final 1,310,736-byte ROM SHA-256
  9b68394cb29981db4583cc50dc9ff3720272f4baaf990483f310a7bcc5edac43.
  Full source rebuild of optimized base reproduced
  f0be6e5b912bee7f46abd5bc0501b9de60c8dc0d84be37071b2e9cba731e220c;
  deterministic independent complete art refit reproduces final exact SHA.
- **146,824 native callbacks**, 23 input streams each on stock Nestopia UE
  d071ee07c39b5501bb7de5122beae05e11649fc6 and FCEUmm
  b931a1e327064cd62df9f46ef9263172b8f58ef5. All active NMI, simulation
  and publication counters agree, zero misses. 140,872 corresponding
  non-title callbacks have exact V18 game world/OAM/actor/item/HUD state.
  50,568 player movement segments, 576 legal pursuit edges, 6,912
  actor substeps, 350 shots/60 confirmed hits; zero tested source wall/
  closed-gate crossings, blocked hits, clearance, illegal/dead motion,
  actor overlaps, marker or OAM violations.
- Across 1,167 independently sampled actual unsnapped poses, source
  wall-family selectors correct 155,476→403,594/458,621
  (**33.90→88.00%**). Blue source-wall family 166→15,028/17,413;
  incorrect blue labels on other source wall families 468→589.
  Common floor selector matches equal at 116,906. These numbers refer to
  actual source texture family identity, not perfect RGB or per-pixel
  reconstruction.
- Independently observed source ray/tile-center geometry accuracy is
  ~96.69% for both, not strict identical visual geometry: 649,976→649,954
  of 672,192. New candidate has 123 additional false-open sampled row
  centers and 101 fewer false-wall centers. Real source collision and
  movement controls remain exact, not universally pixel-perfect walls.
- Actual immutable ROM raster prediction matches 14,570,496 held-out
  scene pixels per stock core; live HUD 7,643,136 held-out pixels per
  core (HP99→71→31→0→99 face and reset state). One fixed preceding
  callback presentation lag, no arbitrary frame alignment.
- Actual RGB comparison of 237 independent unsnapped poses/core and
  89,223 common unobscured source wall tiles: V20 family labels improve,
  but raw wall RGB MSE regresses versus V18 (Nestopia 1620.5→2130.8;
  FCEUmm 1689.96→2134.83); local structure correlation also falls
  slightly. Ceiling raw MSE improves (2232.91→1650.28 and
  1814.27→1238.43), wall-edge gradients mixed; actual floor hue
  accuracy unchanged. Native matched gallery is the honest visual
  evidence, not just source label gains.
- Optional blue display lift changed 34 existing CHR patterns and only
  365 ROM bytes, all CPU/geometry bytes identical. Actual source-blue
  wall tile hue matches 48→1035/1081 on each core, but false-blue local
  hue rises 134→1421; only 127 outside source-blue texture family
  (versus15). Independent within-texture pixel mask specificity falls
  98.04→52.13%, so not promoted as source-pixel fidelity or as default
  qualified ROM. The visual study appears in the separate fourth
  gallery column; no full native qualification claimed for optional.
  V20 changes room material representation, not the architectural
  limitation that projected surfaces have coarse 8-pixel strips.
  V20 is not equivalent to the submitted third-party visual demo.
- Actual distinct scenery on 53,886/61,941 movement/turn callbacks per
  core (~87%), native 60.09881390 Hz actual publication versus pixel
  changes explicitly separate. This is a reduced E1M1 game engine,
  not all Doom levels/weapons/AI, full original executable or arbitrary
  WAD support. V16/V17/V18 preserved.

## Build and scope

Bring your own legal DOOM1.WAD or owner's original supplied zip. WAD SHA
1d7d43be501e67d927e415e0b8f3e29c3bf33075e859721816f652a526cac771.
Run make WAD=/path/to/DOOM1.WAD (or make v20) with cc65, C++ compiler,
Python NumPy/SciPy/Pillow/scikit-learn (tested sklearn1.8.0).
Controller: Start begins/restarts; D-pad up/down forward/back and
left/right turn; A fires; B uses doors. Silent. 12 selected local
pursuing monsters, 23 reachable pickups, bounded multi-hit health,
one most recent displayed corpse. Source repository excludes WAD,
generated ROM/art, private video/images and training arrays.

The 1MiB-CHR regional art experiment (V19 using real standard MMC5
$5130 global upper CHR bits; https://www.nesdev.org/wiki/MMC5) is
rejected: exact native paged raster on both cores, 49-cycle margin,
but strict boundary-safe source wall MSE gain only 0.17%; more
cartridge memory alone did not solve source identity. V20 uses the
original 256KiB CHR hardware scope. Optional blue display study
explicitly separate from qualified main; see evidence and final
comparison. Do not interpret an optional stylized brightening as
source-pixel fidelity or qualified gameplay.
