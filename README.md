# Nesdoom V13 — source-local monster pursuit

Native NTSC NES reduced E1M1 port using **standard MMC5, 1 MiB PRG ROM,
256 KiB CHR ROM and built-in 1 KiB ExRAM extended attributes**. Same
256×144 native scene and exact source-linedef geometry as V12, with
23 original reachable health/ammo pickups. No host renderer, extra
processor, stored movie or music/audio. All tests are authentic emulator
runs, not a demonstration on a physical cartridge. This is still not
the complete Doom engine or its original enemy AI.

## Genuine local monster movement

The supplied WAD's twelve selected original monster placements become
the initial nodes in a small independent source-collision graph.
Generate 144 local half-cell nodes and 360 directed legal edges in the
existing conservative collision field. Eleven enemies have 13 available
nodes; one has only its source spawn because no safe local step exists.
Each validated axis-aligned edge moves 16 source units, sampled every
4 source units for a conservative 8-unit radius, step/ceiling and source
linedef checks. Doors are deliberately impassable to local enemies.

A compact dictionary of source-grid visibility at every reachable player
cell to every enemy graph node has 245 distinct masks (18 bytes per
mask), plus a one-byte index per player cell. Total 7,936 bytes; fits the
existing pointer bank using 1,280 more bytes than the earlier stationary
enemy LOS. The 6502 stores each enemy's current node. Each simulation
tick schedules one actual live enemy: if its current node is visible to
the live player, try a legal neighboring node reducing Manhattan
distance by one half-cell, remaining in the current conservative LOS.
Do not enter another live monster's local footprint; when the current
distance is below four half-cells, stop taking approach steps. The source nodes are not a
recorded path, camera animation or scripted encounter. The player can
look away or wait, and the monsters' choices still depend on their
current position and the player's position. The original enemy attack
model (limited by in-view projection and cooldown) remains simplified.
This is bounded local pursuit, not freely navigating Doom monsters;
movement updates occur in genuine 16-unit steps, up to 5Hz per enemy,
while the native scene publishes each 60.10Hz frame.

The previous geometry row packing uses the original static enemy sight
masks as a deterministic packing heuristic. The build deliberately runs
that packer first, then substitutes the compact dynamic LOS dictionary
in the existing pointer bank. This preserves the qualified appearance
data exactly rather than changing a rendering performance path.

## Measured native qualification

- 17 actual controller streams per authentic, unmodified core:
  Nestopia UE d071ee07... and FCEUmm b931a1e3...
  **114,166 total callbacks**. Original tour, turn stress, independent
  source pool route, hit/miss/re-entry/reset and three random streams,
  stationary-view and turning-away controls, adjacent source wall
  occluded/revealed controls, and separate stationary-camera peek.
  Zero active NMI/simulation/publication disagreements and zero active
  gameplay/item/enemy-node state differences across cores.
- **42,978 player movement segments**, zero strict crossings of original
  source impassable lines and closed source gates. **382 actual enemy
  steps**, zero illegal edges, dead-enemy moves, impassable/closed-gate
  crossings, non-approaching moves or source-wall-occluded pursuits.
  These are actual tested interactions, not proof of every possible
  input; the source grid is a conservative approximation.
- Matched obstruction controls selected independently from actual source
  geometry, not a desired animation. Comparable distances to the same
  source monster, 151.24 versus 143.81 source units. Wall-occluded
  control retains source node and HP99; one-cell reveal advances that
  monster by two real half-cell steps and HP99→91, all from real inputs.
- A separate peek then idle control: player stops at the same fixed
  world position and yaw, enemy takes two real legal 16-unit pursuit
  steps; actual sprite OAM changes, background strip data remains
  identical, and health then falls to87. The same position with the
  camera turning away produces identical independent monster node
  motion. Actual matched V12/V13 emulator clip and obstruction control
  delivered privately.
- Original pickup semantics remain: ammo37→87 vs adjacent miss37;
  leave and re-enter after firing stays86 without duplicate item.
  Changed enemy combat leaves medkit health67→92 (+25), matched miss
  collects no medkit. Reset repeats the same three collections.
- On the twelve original V12 replay paths every corresponding active
  player pose and background geometry selection matches V12 exactly:
  geometry is not sacrificed for the new AI. The V11/V12 dense sampled
  source geometry evidence (775 unsnapped actual poses, 89.95→96.49%
  accuracy) still applies.
- Independent static background raster audit matches all
  15,234,048 held-out pixels per core (excluding visible actor/item
  callbacks, dynamic floor and gun/crosshair areas). Actual cycle
  observer's minimum measured prepublication margin **1,239 CPU
  cycles** (random-51); maximum publish span 7,085 across tour,
  health-hit, stress, random-51, and reveal. No universal deadline or
  physical hardware guarantee is claimed.

## Rebuild and reproduce

Use Python 3 with numpy/Pillow, C++ compiler and cc65. The original
owner DOOM1.WAD or supplied doom-box.zip is required locally.
Run make WAD=/path/to/DOOM1.WAD. Output build/Nesdoom-v13-local-pursuit.nes.
Expected exact ROM hash:

    SHA-256 285eb08f2181096e6d13e9483fbea1516e53263ba0d608bc683e14db0e3b1801

Source only: no original WAD, generated map/art data, ROM or footage
in this repository. Source data generation remains in src; independent
native proof tools are in verify. See evidence/qualification.json,
cycles.json, enemygraph.json, geometry-preservation.json and raster
reports. Earlier V10/V11/V12 sources and results remain separate
checkpoints; comparative evidence retained in the earlier branches.
