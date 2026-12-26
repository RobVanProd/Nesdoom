# Nesdoom V8: 144-pixel expanded view

Real native NTSC NES cartridge, reduced E1M1 port (not full vanilla DOOM).
**Mapper requirements:** standard MMC5, 1 MiB PRG ROM, 256 KiB CHR ROM and
the mapper's ordinary 1 KiB ExRAM in extended-attribute mode. No extra CPU,
coprocessor, host renderer, prerecorded frames, IRQ-driven raster generator
or user WAD audio. V7 remains a simpler passive cartridge alternative.
Physical electrical/console compatibility is not yet tested.

The 32-angle active view now covers **256 x 144** pixels (18 real projected
8x8 rows instead of 16), with a compact three-line HUD. The field of view
extends one projected row above and below the old scene at the same focal
length and horizontal rays: it is not zoom, rescaling or static letterbox
padding. Full source height portals, source-derived steps and texture
selection are projected into the enlarged interval. Ties preserve the
old center-window geometric quantizer and the global source-relative
riser/lintel ranking is expressed in the old common coordinates.

Fixed CIRAM row IDs, 62 ordinary 4 KiB CHR pattern banks for the scene,
two title/sprite banks, standard per-tile ExRAM bank/color selection. During
forced blank the 6502 writes ExRAM in CPU read/write mode and restores
extended attributes for actual PPU rendering. The 15 upper rows stream
with fixed absolute ExRAM destinations from per-column reusable geometry
profiles; the last three are staged compactly. Two newly projected outer
lower rows live in a small separate ROM extension bank; they are not repeated
padding tiles. 2-bit palettes apply to each 8x8 tile (not old 16x16 quadrant).
320 near source variants, 111/112 available raw PRG banks used. Fixed tile
dictionary substitutes low-frequency wall patterns within a material group;
2.76% of weighted desired tile uses substituted.

## Verification

- Unmodified independent Nestopia and FCEUmm ordinary, extended-turn stress
  and separate E1M1 sector13 pool viewpoint routes: 4179/4178, 5467/5466 and
  3766/3765 hardware NMIs respectively, exact matching simulation/publication
  counts, zero missed ticks. Same game endpoints as V7. Native fixed-pad
  normal and alternate replays match their own traces exactly. No claims
  that every stationary or quantized motion frame raster is distinct.
- 1830 extended-route and 1424 alternate moving segments had zero strict
  source impassable line crossings; minimum clearances13.75/14.75 source units.
- 147 matched poses, actual source-linedef reference and ROM-selected tile
  classes. Common central 16 rows: 68,597/75,264 correct V7 vs 68,592/75,264 V8.
  Blue true positives1244→1281, false692→694. The key near-pool and stair
  samples remain exactly411/512 and466/512; 18-row full field76,612/84,672
  matched source category samples. We have enlarged coverage, not perfected
  the source geometry. Observed distinct wall pattern count115→97: this
  is not a texture diversity increase.
- Held-out raster check on both independent cores: **15,759,360/15,759,360**
  actual static background pixels each match selected ROM CHR patterns and
  per-tile palette at the observed one-callback lag. The palette mapping
  is learned on interleaved training captures and checked on disjoint captures.
  Excludes sprite regions, enemy-visible callbacks and two live floor rows.
  No sampled static tearing. Actual hardware testing remains necessary.
- Instrumented Nestopia: median logic/render before publication10560
  cycles (V7 11787.5), worst21075 (V7 21204). Median publication1575 cycles
  (V7 2230), max6987 (V7 7189) despite 12.5% more scene pixels. Acceptance
  and footage use unmodified emulators, not the instrumentation core.

    make WAD=/path/to/DOOM1.WAD
    sha256sum build/Nesdoom-v8-wide.nes

SHA256 a1f3026c8378ecef3f39b03ca8544e09b1398ca27940699d0c8f80f6a806b6b9.
The source-only tree excludes the owner's WAD, converted art/map, ROM, media
and soundtrack. See verify for independent replay and source comparison.
Mapper documentation: https://www.nesdev.org/wiki/MMC5.
