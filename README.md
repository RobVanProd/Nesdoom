# Nesdoom extended-attribute 128px checkpoint (experimental mapper path)

Preserves V7's 128-pixel-high view, source 32-unit collision, live controller,
doors, enemies, sprites and native NTSC 6502/PPU simulation. **Different cartridge
requirements:** standard MMC5 mapper, 1 MiB PRG ROM, **256 KiB CHR ROM and the MMC5
built-in 1 KiB ExRAM in extended-attribute mode**. This is not the simpler passive
V7 mapper path. No separate processing hardware, host rendering or prerecorded
frames. No audio/music. Physical cartridge/console testing remains unperformed.

The game initializes fixed row-indexed tiles in the second ordinary CIRAM
nametable before the title is displayed. During a scene publication, with PPU
rendering off, it switches ExRAM to CPU read/write mode 2 and writes packed
background pattern-bank/palette selectors. At the next PPU restore it switches
to extended-attribute mode 1. MMC5 supplies **per 8x8 tile** palette and 4 KiB CHR
bank fields. Each row has up to 62 CHR bank choices, not a generated bitmap.
The two final 4 KiB banks hold the ordinary title and sprite patterns. No IRQ
split or special pixel producer. Map/physics, collision, enemies and gate
selection remain in the 6502. The original game still only supplies assets/
geometry for a reduced E1M1 game; it is not full vanilla DOOM.

The atlas ranks available source patterns by whole-level directional
frequency. Low-frequency wall patterns beyond 62 options in a row substitute
the nearest bit-pattern within their material class; the live floor LUT and
ceiling/floor categories are retained. 384 close-up variants (rather than
V7's 512) are selected; 3.53% of weighted requested tiles are substituted.
This is an architectural enabling checkpoint, not a claim of richer art than
V7. It sacrifices some texture diversity (115→102 observed wall patterns)
while improving palette granularity, eliminating old 16x16 attribute-map
reconstruction and freeing frame time. 147 matched poses: geometry category
remains 68,597/75,264, staircase frame1100 remains466/512, true blue 1244→1242.

## Measured

- Authentic unmodified Nestopia and FCEUmm independently complete normal,
  five-spin stress and separate E1M1 sector13 viewpoint controller routes.
  NMI == simulation == scene publications in all six; zero missed. Counts
  ordinary4179/4178, stress5467/5466, alternative3766/3765. Same endpoint and
  game results as V7. Exact recorded-input Nestopia replays normal/alternate.
- Source strict impassable crossings zero in 1830 stress and 1424 alternate
  moving segments; minimum source wall clearance13.75 and14.75 units.
- Raster audit: for each actual core, all 13,424,640 held-out sampled static
  background pixels matched the selected real CHR pattern/ExRAM palette at
  the observed one-callback presentation lag. Palette learned from every
  fourth sampled capture; evaluated on the remaining held-out captures.
  Excludes sprite regions, enemy-visible callbacks and two live-floor rows.
  No sampled static raster tear; not a physical-console measurement.
- Separate instrumented Nestopia ordinary route: median live logic/render
  before publish 11787.5→9966 cycles, maximum 21204→19450; worst publication
  7189→6752 cycles. This uses a profiling core only. Bench acceptance and
  footage use the unmodified cores.

The published source-only tree requires the owner's own WAD, and excludes
all WAD-derived assets/geometry binaries, ROM, soundtrack and media.

    make WAD=/path/to/DOOM1.WAD
    sha256sum build/Nesdoom-exram16.nes

SHA256 45343407de7b0f339f335b82611028828735e3a84d75352450b57e57a99c77fa.
Mapper documentation: https://www.nesdev.org/wiki/MMC5 (extended attribute mode,
CPU ExRAM access and standard CHR banking).
