# Nesdoom V7: source-textured Hangar

A native, reduced E1M1 port for the NTSC NES CPU/PPU with an ordinary passive
MMC5 cartridge: 1 MiB PRG ROM and **16 KiB CHR ROM**. No coprocessor, host rendering,
IRQ scanline renderer, MMC5 extended attributes, extra RAM, or prerecorded camera
images. The title and gameplay select two standard banked 8 KiB CHR pages. The
existing 6502 simulation selects a scene every frame from reusable geometry-
conditioned angular columns, reads real controller movement and doors, and draws
dirty columns through the standard PPU. Gameplay remains simplified: only E1M1,
limited enemies/door mechanics, conservative 32-unit grid and 32 rays, 128-pixel-
high first-person scene. Not the full original Doom engine. Music/audio omitted.

## Texture architecture

The converter associates each conservative solid boundary cell with its nearest
source linedef. It computes horizontal texture coordinates using the live
cell-centred direction's intersection and the original wall tangent/sidedef
offset, reducing to two far or four near phases of four representative source
textures. The near strips sample the visible bands of the original *unclipped*
projected wall interval: approaching a wall no longer just stretches the whole
texture vertically. Far strips preserve larger source samples. Geometry masks
retain V6's global source-direction ranking, so the material improvement does
not discard stairs/portal details. A build-time 24-bit state key stream avoids
truncation when the richer intermediate geometry vocabulary exceeds 65,536.
Only final compact 16-bit states are on cartridge. 512 near appearances selected
from all cells/directions by projected visible area, not a recorded route; static
scenery lookup only, door-conditioned appearances use far tiles. The compression
checkpoint's 384 dense expensive rows and shared four-angle blocks remain.

## Observed verification

- Same WAD-derived collision layout as V6. Both unmodified Nestopia and FCEUmm
  completed the ordinary and extended-turn full route, then an independent
  controller-driven route to view the E1M1 nukage/bridge pool.
- Hardware NMI == simulation == scene publication count, zero missed updates
  on all six runs, NTSC ~60.10Hz. Full ordinary route 4180/4179 ticks, stress
  5468/5467, alternate 3767/3766. Replaying fixed inputs in Nestopia reproduces
  both ordinary and alternate traces exactly. A stationary/repeated view need
  not be a different raster; raw movement/turn scenery hash counts are separate.
- 1830 moving segments in the extended route; 1424 in alternate; zero strict
  crossings of source one-sided or impassable lines. Minimum source wall
  distances 13.75 and 14.75 units respectively. The alternate route reaches an
  actual viewpoint near sector 13, not an exact recreation of the zigzag or its
  detailed original sprites. Source geometry remains quantized.
- 147 matched playable poses, 75,264 source-geometry tile-centre samples:
  correct category 68,596 → 68,597; staircase at frame 1100 stays 466/512;
  blue floor true positives remain 1244. Actual visible wall CHR patterns
  52 → 115; 20,281 selected near tile samples, neighboring near wall repeated
  pattern fraction 84.91% → 79.60%. These describe the actual ROM strip pixels,
  not a claim of pixel-perfect original geometry or a subjective art verdict.
- 3972 matched playable ordinary-route callbacks have identical 258-byte
  complete OAM and firing records to V6. Four nonplayable callbacks differ;
  full-raster equality is intentionally not expected with changed wall art.
- 108 of 112 raw PRG banks occupied; four remaining. Mapper5 1 MiB PRG banked
  and 16KiB CHR ROM are materially larger than an original NROM cartridge.
  Physical NES/cartridge electrical compatibility is unverified; two cores
  establish emulated timing, not a bench test.

Build with Python3+Pillow+numpy, C++ compiler, GNU Make and cc65, from the owner's
WAD (or supplied archive containing DOOM1.WAD):

    make WAD=/path/to/DOOM1.WAD
    sha256sum build/Nesdoom-v7-texture.nes

Expected SHA256 f55fc3124e27bf214c8c7ff04e60b48110cd0a307c9aa126fe31ddc3e5858966.
See verify/README.md for independent emulator and comparison instructions.
This source-only repository excludes the owner WAD, converted map/art,
ROM, footage and soundtrack.
