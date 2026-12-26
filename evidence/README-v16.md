# Nesdoom V16 — native, state-driven source Doom HUD

Reduced E1M1 engine on an actual NTSC NES cartridge model, **standard MMC5,
1 MiB PRG ROM, 256 KiB CHR ROM and built-in 1 KiB ExRAM extended attributes**.
V15's 256×144 first-person scene, actual sampled source-linedef geometry,
source WAD textures, 23 reachable pickups, continuous local monster
movement and actual multi-hit combat remain unchanged. Native hardware
emulation only; no host renderer, extra processor, prerecorded frames or
music/audio. This is not the complete original Doom engine or a tested
physical cartridge.

## A real Doom HUD

The top three 8px rows are now source metal status panels, AMMO/HEALTH/FRAG,
original STTNUM numeric glyphs, original source STFST00/STFST20/STFST40/
STFDEAD0 faces and STCFN lettering, all converted from the owner's supplied
WAD directly into **146 real 8×8 CHR-ROM patterns**. The existing warm and
gray NES palettes are unchanged. Source characters are quantized to the
actual four-color PPU palette. Health state selects a real face: healthy
(≥75), hurt (35–74), critical (1–34), dead (0). Mode updates the level/
controls/CLEARED/YOU DIED/START lettering; live numeric counters update
only when the real ammo, HP or frags change. Start from death restores
actual game state and healthy face; not a prerecorded image or fake UI.

The previously unused slice of ordinary CHR bank61 below tile 160 holds
2,336 bytes of these patterns, with 1,993 actual changed CHR bytes.
All existing source scene row patterns160–177 in every bank, sprite CHR,
title CHR and overall cartridge ROM sizes remain unchanged. The top area
uses real MMC5 per-tile palette/bank selectors and ordinary PPU tile writes.
The black lower border is still the real timed forced-blank publication
interval: using it as visible HUD or playfield would require a separate
new timing architecture, not free screen real estate.

## Verified native qualification

- Clean independent build reproduces exact 1,310,736-byte ROM SHA-256
  `007b0577f0e1ed24cc4893a30b4d02636a6af566d9866f5eaf01d51b9c54fcdf`.
- **146,824 callbacks**, 23 ordinary pad streams each in unmodified
  Nestopia UE d071ee07... and FCEUmm b931a1e3..., actual NTSC
  60.09881390 Hz. Every non-title NMI, simulation and publication counter
  agrees; zero late ticks in the tested panel. Each of 70,412 corresponding
  non-title callbacks agrees exactly with V15 gameplay, underlying source
  scene IDs, dynamic display bytes and all 256 OAM bytes, including a new
  low-health/death/Start reset path; no world/physics change for the HUD.
- The extended source checks observe 50,568 player movement segments,
  576 legal pursuit edges and 6,912 fractional actor substeps across the
  cores, zero tested source impassable/gate crossings, illegal/nonunit or
  dead movement, clearance violations, actor overlaps, marker corruption,
  OAM overrun or >8 sprites per scanline. 350 actual shots, 60 confirmed
  hits, no tested source-wall/gate hit, correct multi-hit health, misses,
  original pickups, persistence and reset. All existing V15 test controls
  are retained. The source collision field, geometry sampling and local
  actor behavior remain reduced; tests are not proof of every possible
  player trajectory.
- Actual read-only native death/reset route reaches HP99 face0, HP71
  face1, HP31 face2, HP0 face3 with YOU DIED, then Start produces HP99
  face0 again. The same actual controller route reproduces on both cores.
  The live native combat and tour exit also exercise real ammo, frag,
  health and mode-dependent label changes.
- **18,327,552 exact held-out actual native HUD pixels per core** across
  independent death/reset, combat and exit-tour captures, by decoding
  actual final ROM CHR and selecting the expected tiles from independently
  observed live HP/ammo/frags/mode. A single measured one-callback
  presentation lag, no per-frame alignment fitting. The source scene
  separately matches 14,570,496 held-out actual background pixels per core
  with actor/item/muzzle/live floor regions omitted. Private visual proof
  comes from native emulator RGB, not rendered design preview.
- Separate Nestopia observer across stress, tour, both harder enemy paths
  and death/reset: minimum observed prepublication margin **448 CPU
  cycles** (same as V15), maximum publication span 7,094 cycles (+8 versus
  V15). No universal execution deadline or physical cartridge guarantee.
  60Hz means actual live simulation/publication on tested inputs; not
  distinct image changes on stationary frames.

## Build

Bring your own legal DOOM1.WAD or the owner's original supplied zip.
Used WAD SHA-256 1d7d43be501e67d927e415e0b8f3e29c3bf33075e859721816f652a526cac771.
`make WAD=/path/to/DOOM1.WAD` builds the 1,310,736-byte iNES ROM with
cc65 (ca65/ld65), C++ compiler and Python NumPy/SciPy/Pillow. The original
WAD, generated CHR or map data, ROM and images/video are not in the source
repo. `src/hud.py` generates the bounded source HUD in the ordinary
unused CHR space and static map/selector IDs. See verify/README.md and
private proof archive for actual inputs, full native captures, cycle
observer and pixel audit.

Controller: Start begins/restarts, D-pad up/down forward/backward,
left/right turn, A fires and B uses/open source doors. Silent footage.
