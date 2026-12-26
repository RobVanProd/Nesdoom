# Nesdoom V9: contrast-preserving source material pass

A real native NTSC NES reduced E1M1 port using standard MMC5 mapper,
**1 MiB PRG, 256 KiB CHR ROM and built-in 1 KiB ExRAM extended attributes**.
Same 256x144 (18 genuinely projected rows) playable scene, 32-angle live
geometry-conditioned renderer, collision, controls, enemies and doors as V8.
No host renderer, additional CPU/coprocessor or prerecorded footage.
Not full vanilla Doom. Physical cartridge testing remains unperformed.

## Art method

The material fitter generates source-linedef software reference views from
the owner's own WAD at 48 deterministically selected reachable cell-centres,
four headings per cell (192 source views), with all gates open. The geometric
reference is used only to fit reusable **8x8 row-bank CHR material tiles**.
Twenty separate source cells / 80 views are held out. No recorded controller
route is used to select training cells. Only reference patches where at least
60 of 64 pixels are source walls and the real geometry selector chooses a
normal wall tile contribute. The already qualified V8 runtime still chooses
row-bank/palette bytes from live camera/controller/door state.

First, a mean-patch objective produced better RGB error but overly flat
walls. Rejected as final art. The retained fit compares actual source patch
medoids, locally contrast-mapped source patches and palette remaps of the
original source-derived patterns. It rejects changed tiles with inadequate
color separation or edge energy. The resulting pixel art remains visibly
limited by NES colors and coarse geometry; not pixel-perfect original art.
A single gameplay palette byte changes saturated gold $27 to muted warm rust
$17 (nearly tied $18 in source-fit objective; $17 retains the source's warm
rust character). All other PRG/header bytes and title/sprite CHR identical
to V8. Only reusable row-bank CHR art changes.

## Evidence

- Offline disjoint geometric holdout (26,318 source-wall patch uses):
  contrast-preserving fit before rust accent: raw RGB MSE 2968.8→1564.6,
  gradient MSE1255.2→489.3, normalised luminance structure MSE1.818→1.780.
  The first unqualified mean fit had even less gradient energy but visually
  flattened walls, and is retained as research evidence only.
- Actual unmodified native-ROM RGB vs source-linedef software reference
  on 48 fresh ordinary-route poses outside all training/holdout cells:
  raw RGB MSE3935.5→3059.0, gradient MSE1475.2→780.7. Eight distinct
  landmark poses2804.1→1450.9 raw RGB and1537.2→665.1 gradient MSE.
  On a separate alternate route: fresh raw RGB3461.6→2788.2, gradient
 1377.1→713.8. Actual comparison excludes sprite regions and only samples
  near-complete source/ROM wall overlaps; this is not DOS pixel parity.
- 481 observed actual wall CHR pixel patterns instead of97 on the matched
  route without new per-frame decoder work. Adjacent pattern repeat counts
  remained comparable (45113→45105 of57827). All live read-only strip IDs
  and renderer state in the ordinary route ray dump are byte-identical V8.
- Each independently driven ordinary, five-turn stress and sector13
  viewpoint route in both unmodified Nestopia and FCEUmm has matching NMI,
  simulation and publication counts (4179/4178,5467/5466,3766/3765),
  zero missed ticks. Same terminal game state and 1830/1424 moving
  segments with zero strict source impassable crossings. Native normal
  and alternate fixed-pad replays exact. Same moving/turn scene/wall
  raster-change counts as V8, no flattening-induced cadence claim.
- Independent raster audit: both cores match all 15,759,360 held-out
  sampled static background pixels to actual selected CHR bits and ExRAM
  8x8 palette at the measured single callback lag; exclusions specified in
  verify/README. No sampled static scanline tear, not physical hardware.

Build from owner's WAD/archive (no copyrighted source art, map binary,
ROM, demo video, soundtrack or reference renders are committed):

    make WAD=/path/to/DOOM1.WAD
    sha256sum build/Nesdoom-v9-materials.nes

SHA256 2698f80e6bc6af837e2919e1d8f9999bed33718d80d5c0ef2c23ab62734f09a5.
The fit is performed offline during the build, and its private generated
dictionary/geometry outputs are never linked as whole frames. The 6502
still performs the same real interactive gameplay and scene publication.
Standard mapper documentation: https://www.nesdev.org/wiki/MMC5.
