# Nesdoom · Hangar on the NES

A playable 6502 demake of **E1M1, Hangar**, built from the shareware DOOM map. Walk up the computer-room stairs, fight guards above and below you, open the four doors, ride the secret lift and reach the exit. The cartridge also plays an NES arrangement of the level music.

**The renderer is new NES code.** It uses the level’s lines, sector floors and ceilings, including diagonal walls. A build tool turns the map and assets into cartridge data. During play the NES CPU moves the player and enemies, handles collisions, projects the geometry and selects tiles and sprites. The MMC3 cartridge provides banking, RAM and a scanline interrupt. There is no second processor or video player.

[Build](#build) · [Controls](#controls) · [Renderer](docs/ENGINE.md) · [Recording](docs/VIDEO.md) · [Reproduce the tests](docs/VERIFY.md) · [Console checklist](docs/BOARD.md)

## Try changing one button

Build the game and press Start. Take a different route, stand still in front of the first door, turn around, or back away while it opens. **The ordinary cartridge reads controller 1.** You can play without an input movie.

To try this on a touch screen or save your own button presses, build the optional [offline Nestopia player](verify/play/). It also lets you take control during a replay.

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

## What changed on this branch

The [first MMC3 version](https://github.com/Robvanprod/nesdoom/tree/1804fcde0418894a5a5756eb5ef4edd0b6eeb8d6) and this one use the same cartridge capacity. Compressing collision and diagonal lookup data made room for projected ceiling lights, panel seams, copper vents, console displays and a four-pattern liquid surface. During a turn the PPU can shift the completed scene sideways while the CPU draws the next view. The weapon, sight and dashboard stay fixed.

Both versions received the same 2,254 controller bytes from power-on on the [corridor route](replays/Corridor-NTSC.fm2). Both landed 13 shots and finished at the same position. Over the [same 2,087-refresh excerpt](evidence/mmc3/ntsc/Before-and-after.json) the earlier build completed 656 new views and the revised build completed 603. The extra detail costs some projection speed. Including scroll, the number of refreshes with changed playfield pixels rose from 604 to 1,311. A panned view reuses the last projection.

## Watch the height change

In the [controller replay](verify/sector_route.py), seven 16-unit steps take the player's feet from −8 to +104 and the camera from +32 to +144. From the third step the guards are 48 units below you. Higher up the stairs, two guards stand 32 units above you. Turn around on the landing and look back down.

The lift is the clearest test. From refresh 5,928 through 6,002, **X, Y, facing and tilt stay fixed**. The moving floor carries the player up 152 map units. The guard opposite stays at −48 and disappears behind the rising lip.

![Measured heights from the displayed pages of the NTSC replay. Seven steps raise the eye 112 units, the first door opens 72 units and the lift rises 152 units.](docs/heights.svg)

The first plot samples each settled tread. The other two use time. [Read the 2,284 displayed views](evidence/mmc3/ntsc/views.csv) or [check the pixels before annotation](evidence/mmc3/ntsc/capture.json). The video’s diagrams and controller indicator are added beside the capture. The ROM draws the entire game window and HUD.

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
| [Stairs, doors, lift and exit](evidence/mmc3/ntsc/capture.json) | 17.53 | 26.75 |
| [Continuous corridor excerpt](evidence/mmc3/ntsc/Corridor.json) | 17.36 | 37.75 |
| [All 29 enemies](evidence/mmc3/ntsc/full-capture.json) | 18.77 | 28.71 |

The two complete runs count active gameplay, excluding the map and exit screen. New views can be visually identical when the camera is stationary. In the main recording, updates took two to seven refreshes. Repeated turns looking down the [dense staircase](evidence/mmc3/ntsc/overlook.json) averaged **8.88 views/s**. See the [recording guide](docs/VIDEO.md) for the frame counts and sampling method.

| Hardware target | Configuration |
| --- | --- |
| NES | Standard NTSC 2A03 / 2C02 or PAL 2A07 / 2C07, normal clock |
| Cartridge | NES 2.0, MMC3 mapper 4, vertical mirroring |
| Memory | 512 KiB PRG ROM, 16 KiB CHR ROM, 8 KiB volatile cartridge RAM, 2 KiB internal CPU RAM |
| Picture | 256 × 240 output, 240 × 176 visible play area, 32 independently projected strips, 8 sprites per scanline |

The [NTSC](evidence/mmc3/ntsc/result.json) and [PAL](evidence/mmc3/pal/result.json) tests cover 11 controller routes on Nestopia, FCEUmm and Mesen. FCEUX separately played all nine FM2 files, including the door experiment and corridor route. The [timing check](docs/VERIFY.md#timing) measures when PPU writes finish. The [hardware checklist](docs/BOARD.md) includes a diagnostic cartridge and a place to record a bench result.

## Scope and provenance

The earlier [mapper 0 versions](docs/NROM.md) use a flattened grid and remain buildable. The default build uses a convex portal traversal, variable-height sectors and a sampled collision map. Both engines are project-specific 6502 implementations. Neither id’s DOOM engine nor the Wolfenstein 3D engine is linked.

This is one adapted level. Expect 8-pixel strips, stepped projection, reduced textures, up to two visible world actors at once, a single weapon, simplified enemy behavior and a subset of map actions. The game has one floor and ceiling per sector. Looking vertically is a horizon shift. Independent eye height drives the perspective on steps, falls and moving floors. The converter targets this particular IWAD.

| SHA-256 | Digest |
| --- | --- |
| Input DOOM1.WAD | `1d7d43be501e67d927e415e0b8f3e29c3bf33075e859721816f652a526cac771` |
| NTSC, 540,688 bytes | `7fb9dc47adf4d4b1cff78d30394f9c057d0690bf0cdd0395f17e29b49cd44dd4` |
| PAL, 540,688 bytes | `784fbdeba5abdfae7b9e3afe836c7053a9096b358b16169521bcbbced5b5514f` |

The source distribution excludes the IWAD, DOS files, generated graphics, music data, ROMs and video. DOOM and its game data belong to their respective owners. Build locally with your own copy.
