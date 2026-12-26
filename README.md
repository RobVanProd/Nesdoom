# Nesdoom V4 — phase-certified geometric impostors

A reduced playable adaptation of DOOM E1M1 from your own supplied WAD. This research build preserves V3's passive cartridge geometry renderer and V2's conservative physical world. It is **not** a general port of the DOS engine.

## Result
| Authentic emulator | Full controller tour | Stress tour (five extra 360° turns) |
|---|---:|---:|
| Nestopia UE NTSC | 4,176/4,176 hardware NMIs had scene publication | 5,464/5,464 |
| FCEUmm NTSC | 4,175/4,175 | 5,463/5,463 |

Zero lost ticks, both emulator implementations, both routes. Ordinary tours end with 91 HP, 37 ammo, three frags and three used doors. Both V4 routes cross zero source solid/impassable linedefs over 1,830 translation segments; minimum measured source-wall centre clearance 13.75 world units. Exact cold replay in Nestopia. This is a test-qualified 60.10 Hz scene-update rate, not an unconditional guarantee for every possible action or verification on a physical cartridge.

Wall motion itself still quantizes. During all ordinary-tour translation steps, upper-wall pixels changed on 303 of 1,830 motion ticks (V3: 272). Actual scenery excluding gun/HUD changed more frequently. A large part of the scene still uses cell-centered visibility and fixed enemy placements. More accurate source geometry, floor/ceiling rendering, and textures remain open.

## Changes
1. Exhaust all 256 possible quantized DDA phases of every near direction. Only accept static first-wall planes where normal-axis position, material, nearest distance, and visible-side sector are invariant; reject ledges and dynamic doors in front. Across 805,376 cell-heading combinations, 203,988 are safe near hits; 68,975 change projected row spans. The top 256 reusable corrections apply to 37,547 directions. Select one of eight appearances at live 4-unit normal-origin bins. The tangential texture phase remains centered; ambiguous angles stay snapped. No single full-screen image or replay stream is stored.
2. Direct immutable structure-of-arrays fields for single doors: one 256-byte-aligned page per mask, gate, and appearance byte. Avoid per-ray packed-record offset multiplication/shift/carry work. A direct-mapped gate result cache was tried and rejected: cache misses increased the cost in the dense doorway corridor.
3. Preserve V3's original sprite-zero y176 synchronization, changed-column PPU writes, and deferred VBlank restore. Max measured work before publication 21,579 CPU cycles, below V3 22,077; only deferred restore cycle1,397 within nominal ~2,273-cycle VBlank. Nominal NTSC frame budget 29,780.5 CPU cycles.

## Cartridge and controls
Exactly 1,048,592-byte iNES ROM (1 MiB PRG ROM), standard passive MMC5 mapper5 banking, 8 KiB CHR RAM, native NES 2A03 and PPU. No auxiliary CPU, external rendering, expansion RAM, MMC5 multiplication, ExRAM, expanded attributes, mapper timing IRQ, or audio. D-pad move/turn; A fire; B use; Start begin/restart.

## Build
Requires Python3+Pillow, C++ compiler, GNU Make, cc65. Supply your own DOOM1.WAD (SHA256 1d7d43be501e67d927e415e0b8f3e29c3bf33075e859721816f652a526cac771) or the owner's original ZIP. No WAD, generated geometry, proprietary assets, ROM, video, or music in this source tree.

    make WAD=/path/to/DOOM1.WAD
    sha256sum build/Nesdoom-v4-phase.nes

Expected SHA256: 7f9e8bea769a9a6516a6f58c2760d64011a4275b6706e5c8ff214dddd1fbd703.

See [measurement evidence](evidence/results.json), [cycle audit](evidence/timing.json), [reproduction](verify/README.md), and [source geometry](evidence/geometry-tour.json).
