> This is the [compact-hud release](https://github.com/RobVanProd/Nesdoom/tree/6c8789ac9cd0b69cc9e407f33d6720e71c46139e) at 6c8789a. Its hashes, tests and timing describe that release. See the [current experiments](README.md) for this branch.

# Nesdoom · Hangar on the NES · Compact HUD

A playable 6502 demake of **E1M1, Hangar**, built from the shareware DOOM map. Walk up the computer-room stairs, fight guards above and below you, open the four doors, ride the secret lift and reach the exit. The cartridge also plays an NES arrangement of the level music.

**This one-level adaptation uses a custom 6502 engine.** It uses the level’s lines, sector floors and ceilings, including diagonal walls. A build tool turns the map and assets into cartridge data. During play the NES CPU moves the player and enemies, handles collisions, projects the geometry and selects tiles and sprites. The MMC3 cartridge provides banking, RAM and a scanline interrupt. The game needs no extra processor or video stream. The results below are from emulators. Testing on a physical NES remains open.

[Build](#build) · [Controls](#controls) · [Renderer](docs/ENGINE.md) · [One-minute demonstration](docs/VIDEO.md#one-minute-demonstration) · [Reproduce the tests](docs/VERIFY.md) · [Console checklist](docs/BOARD.md)

## What the cartridge does

At the start of a view the CPU knows the player's position, eye height and facing. It follows openings in the map and projects walls, steps and floors in 32 vertical strips. It builds a 32 × 25 grid of tile numbers. The PPU looks up their patterns, applies palettes and draws sprites. A different position or a moving door can change the visible geometry every time through the loop.

**The key tradeoff is bandwidth.** An uncompressed two-bit 256 × 200 image takes 12,800 bytes. Each view here uses 800 tile numbers, 56 attribute bytes and eight counter digits, plus sprite data. The two side masks leave 240 × 200 visible pixels. The 8-pixel strips, coarser detail at a distance and variable update rate are visible in play.

## Try changing one button

Build the game and press Start. Take a different route, stand still in front of the first door, turn around, or back away while it opens. **The ordinary cartridge reads controller 1.** You can play without an input movie.

To try this on a touch screen or save your own button presses, build the optional [offline Nestopia player](verify/play/). It also lets you take control during a replay.

**Pick a view after the ROM has been built.** Choose a step from 0 to 7, a facing from 0 to 255 and a vertical look from −10 to +10. The [browser](verify/play/README.md#pick-a-view-after-building-the-game) or a separate [Python script](docs/VERIFY.md#choose-a-stair-and-a-heading) generates a walk there from power-on using only buttons. Try step 7, facing 0, look −3 for a view back down, then choose your own numbers. You can save the inputs and replay them independently in FCEUX.

For a controlled comparison, load [closed](replays/Door-closed-NTSC.fm2) and [open](replays/Door-open-NTSC.fm2) separately in FCEUX, using the same NTSC ROM and New PPU. Both start at power-on. The files each contain 1,661 controller samples. On sample **1,155**, one taps B and the other leaves the controller idle. Every later input is identical.

| From the same starting position | Leave the door closed | Press B once |
| --- | ---: | ---: |
| Final door opening in map units | 0 | 72 |
| Blocked movement attempts | 81 | 0 |
| Final sector | 3 | 7 |
| Shots fired | 1 | 1 |
| Kills | 0 | 1 |

Compare the two controller streams with only Python, even without the ROM.

```sh
python3 verify/play/inputs.py replays/Door-closed-NTSC.fm2 replays/Door-open-NTSC.fm2
```

Then [repeat the experiment with a different wait](docs/VERIFY.md#one-button-experiment). The [NTSC](evidence/mmc3/ntsc/one-button.json) and [PAL](evidence/mmc3/pal/one-button.json) reports give the outcomes for each core. The [ordinary game loop](src/portals/main.s), [collision and door code](src/portals/world.inc) and [projection code](src/portals/paint.inc) are the evidence for how the game works. An FM2 file supplies button presses to the emulator. It carries no pictures or sound.

A pair of videos alone cannot rule out branching playback. For an independent check, build the playable image, let a tester choose the route after the build and interrupt the approach to the door. Try turning back, waiting or missing the guard deliberately. The [console checklist](docs/BOARD.md) explains how to document the board and test. These results apply to the two ROM hashes below. They cannot establish how an unrelated video was made.

## Keep all 901 inputs fixed and change one floor byte

In a second experiment, the [test script](verify/stair_byte.py) makes two copies of the original cartridge. It changes one byte in each copy, the fifth stair’s floor height. Every instruction, graphics tile and other map byte stays the same. All three players follow identical controller inputs and fire once on sample 657.

| Fifth stair | Rise | Player’s feet | Eye height | Blocked moves | Kills |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 16 | 72 | 112 | 0 | 1 |
| Test A | 24 | 80 | 120 | 0 | 1 |
| Test B | 32 | 56 | 96 | 2 | 0 |

The player can step up 24 units. At 32 the player stays on the fourth stair. In the two successful climbs the same guards stand at +104. Their first green pixels appear on rows 76 and 80 at input 565. [Repeat the experiment](docs/VERIFY.md#change-one-floor-byte) to check the byte, the inputs, the projected guards and the hits. The two modified ROMs are test cases only.

## What changed on this branch

The [previous build](https://github.com/RobVanProd/Nesdoom/tree/c51b1963cb24932466ca7585f9ed4706ebdc2dda) and this one use the same cartridge capacity. The playfield grew from 176 to 200 pixels high. A single status row now shows health, ammo, armor and kills. A smaller pistol keeps the lower steps in view, and enemies can remain visible farther down the screen. The updated copper panels and steel columns use fewer speckles at a distance.

Both builds received the same 2,254 controller bytes from power-on on the [corridor route](replays/Corridor-NTSC.fm2). Both landed 13 shots and finished at the same position. In the [same 2,087-refresh excerpt](evidence/mmc3/ntsc/Before-and-after.json) the earlier build projected 603 new views and this one projected 584. Including scroll, playfield pixels changed on 1,311 and 1,322 refreshes respectively. The taller view costs a little projection speed. A pan reuses the last projection.

## Watch the height change

In the [controller replay](verify/sector_route.py), seven 16-unit steps take the player's feet from −8 to +104 and the camera from +32 to +144. From the third step the guards are 48 units below you. Higher up the stairs, two guards stand 32 units above you. Turn around on the landing and look back down.

The lift is the clearest test. From refresh 5,927 through 6,000, **X, Y, facing and tilt stay fixed**. The moving floor carries the player up 152 map units. The guard opposite stays at −48. His first green pixels move from row 73 to 141, then the rising lip hides him.

![Measured heights from the displayed pages of the NTSC replay. Seven steps raise the eye 112 units, the first door opens 72 units and the lift rises 152 units.](docs/heights.svg)

The first plot samples each settled tread. The other two use time. [Read the 2,210 displayed views](evidence/mmc3/ntsc/views.csv) or [check the pixels before annotation](evidence/mmc3/ntsc/capture.json). The video’s diagrams and controller indicator are added beside the capture. The ROM draws the entire game window and HUD.

## Build

Use GNU Make, Python 3.12, [ca65 and ld65](https://github.com/cc65/cc65) on your PATH, and your own **shareware DOOM1.WAD v1.9**. A ZIP containing the WAD, including a nested directory, also works. On Linux, `sh verify/tools.sh asm` can build the [tested assembler and linker](docs/VERIFY.md#tools) under `build/tools`.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export PATH="$PWD/build/tools:$PATH"
export WAD=/path/to/DOOM1.WAD
make
sha256sum build/Nesdoom.nes
```

Replace the WAD path with your local file, for example `export WAD=/path/to/doom-box.zip`. Run make from the repository root. The default build writes **`build/Nesdoom.nes`** and an identical copy in `build/sectors/`. Open the complete image in a mapper 4 emulator with normal CPU timing and sprite limits.

| Target | Output under `build/` |
| --- | --- |
| `make` | NTSC game, `Nesdoom.nes` |
| `make sectors-pal` | PAL game, `sectors-pal/Nesdoom.nes` |
| `make replays` | `Hangar.fm2` and `Hangar-29.fm2` alongside each region’s game |
| `make sectors-test sectors-test-pal` | [Self-running TV checks](docs/BOARD.md) in `sectors-test/` and `sectors-test-pal/` |
| `make chips` | Headerless PRG and CHR images for both regions |
| `make check-map` | Exhaustive host check of the horizontal portal traversal |
| `make lab` | Original [Sector Nine test range](docs/NROM.md) with no WAD required |

Download the [verified input movies](replays/) or generate them locally. Use the matching regional ROM and movie in FCEUX with **New PPU**. Select the game, then play the movie from power-on. The Hangar replay clears the level with 19 kills. Hangar-29 clears all 29 enemies. Only the separate diagnostic ROM drives itself.

## Controls

| Controller 1 | Action |
| --- | --- |
| Start | Enter, pause on the automap, resume, or restart after death or exit |
| Up / Down | Walk forward / back up |
| Left / Right | Turn |
| Hold B with the D-pad | Run or turn faster |
| Tap B with the D-pad released | Use the facing door at `B //` or the exit at `B GO` |
| A | Fire the pistol with vertical auto-aim |
| Select + Up / Down | Look up / down by shifting the horizon. Release Select to level out |
| Tap Select in play | Cycle music and effects, effects alone, and silence |

## What was tested

**Validated in emulators. A physical console test is still open.** Nestopia 2.0.0 emulates NTSC at 60.0988 refreshes per second. The game polls the controller every refresh. Projection and display take multiple refreshes.

| NTSC run | Newly rendered views/s | Changes to the playfield per second, including scroll |
| --- | ---: | ---: |
| [Stairs, doors, lift and exit](evidence/mmc3/ntsc/capture.json) | 16.93 | 26.85 |
| [Continuous corridor excerpt](evidence/mmc3/ntsc/Corridor.json) | 16.82 | 38.07 |
| [All 29 enemies](evidence/mmc3/ntsc/full-capture.json) | 18.11 | 28.57 |

The two complete runs count active gameplay, excluding the map and exit screen. New views can be visually identical when the camera is stationary. In the main recording, updates took two to eight refreshes. Repeated turns looking down the [dense staircase](evidence/mmc3/ntsc/overlook.json) averaged **8.47 views/s**. See the [recording guide](docs/VIDEO.md) for the frame counts and sampling method.

| Hardware target | Configuration |
| --- | --- |
| NES | Standard NTSC 2A03 / 2C02 or PAL 2A07 / 2C07, normal clock |
| Cartridge | NES 2.0, MMC3 mapper 4, vertical mirroring |
| Memory | 512 KiB PRG ROM, 16 KiB CHR ROM, 8 KiB volatile cartridge RAM, 2 KiB internal CPU RAM |
| Picture | 256 × 240 output, 240 × 200 visible play area, 32 independently projected strips, 8 sprites per scanline |

The [NTSC](evidence/mmc3/ntsc/result.json) and [PAL](evidence/mmc3/pal/result.json) tests cover 11 controller routes on Nestopia, FCEUmm and Mesen. FCEUX separately played all nine FM2 files, including the door experiment and corridor route. The [timing check](docs/VERIFY.md#timing) measures when PPU writes finish. The [hardware checklist](docs/BOARD.md) includes a diagnostic cartridge and a place to record a bench result.

## Scope and provenance

The earlier [mapper 0 versions](docs/NROM.md) use a flattened grid and remain buildable. The default build uses a convex portal traversal, variable-height sectors and a sampled collision map. Both engines are project-specific 6502 implementations. Neither id’s DOOM engine nor the Wolfenstein 3D engine is linked.

This is one adapted level. Expect 8-pixel strips, stepped projection, reduced textures, up to two visible world actors at once, a single weapon, simplified enemy behavior and a subset of map actions. The game has one floor and ceiling per sector. Looking vertically is a horizon shift. Independent eye height drives the perspective on steps, falls and moving floors. The converter targets this particular IWAD.

| SHA-256 | Digest |
| --- | --- |
| Input DOOM1.WAD | `1d7d43be501e67d927e415e0b8f3e29c3bf33075e859721816f652a526cac771` |
| NTSC, 540,688 bytes | `a69c56534ea8077d24ded252562a765b0be8c43420f88f02ea595a3c2f68f5ed` |
| PAL, 540,688 bytes | `73a4168e3f87ddea814abf03205ad7548405fc2b68a45ec16ba60bfd65c3a546` |

The source distribution excludes the IWAD, DOS files, generated graphics, music data, ROMs and video. DOOM and its game data belong to their respective owners. Build locally with your own copy.
