# Nesdoom · Hangar on the NES

A playable 6502 demake of **E1M1, Hangar**, built from the shareware DOOM map. Walk up the computer-room stairs, fight guards above and below you, open the four doors, ride the secret lift and reach the exit. The cartridge also plays an NES arrangement of the level music.

**The renderer is new NES code.** It uses the level’s lines, sector floors and ceilings, including diagonal walls. A build tool turns the map and assets into cartridge data. During play the NES CPU moves the player and enemies, handles collisions, projects the geometry and selects tiles and sprites. The MMC3 cartridge provides banking, RAM and a scanline interrupt. There is no second processor or video player.

[Build](#build) · [Controls](#controls) · [Renderer](docs/ENGINE.md) · [Recording](docs/VIDEO.md) · [Reproduce the tests](docs/VERIFY.md) · [Console checklist](docs/BOARD.md)

## Watch the height change

In the [controller replay](verify/sector_route.py), seven 16-unit steps take the player's feet from −8 to +104 and the camera from +32 to +144. From the third step the guards are 48 units below you. Higher up the stairs, two guards stand 32 units above you. Turn around on the landing and look back down.

The lift is the clearest test. From refresh 5,927 through 6,000, **X, Y, facing and tilt stay fixed**. The moving floor carries the player up 152 map units. The guard opposite stays at −48 and disappears behind the rising lip.

![Measured heights from the displayed pages of the NTSC replay. Seven steps raise the eye 112 units, the first door opens 72 units and the lift rises 152 units.](docs/heights.svg)

The first plot samples each settled tread. The other two use time. [Read the 2,492 displayed views](evidence/mmc3/ntsc/views.csv) or [check the pixels before annotation](evidence/mmc3/ntsc/capture.json). The video’s diagrams and controller indicator are added beside the capture. The ROM draws the entire game window and HUD.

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

Download the [verified input movies](replays/) or generate them locally. Use the matching regional ROM and movie in FCEUX with **New PPU**. Select the game, then play the movie from power-on. The short replay clears the level with 19 kills. The longer route clears all 29 enemies. Only the separate diagnostic ROM drives itself.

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

**Emulator-validated. A physical console test is still open.** The NTSC recording uses Nestopia 2.0.0 at 60.0988 Hz. It averaged **19.225 completed gameplay views per second** on this route. A view took two to seven refreshes in the capture. Repeated turns in a particularly dense [staircase stress test](evidence/mmc3/ntsc/overlook.json) averaged 8.16 views/s and occasionally took nine refreshes. The controller is polled every refresh, including while the CPU draws. Some views repeat when nothing moves.

| Hardware target | Configuration |
| --- | --- |
| NES | Standard NTSC 2A03 / 2C02 or PAL 2A07 / 2C07, normal clock |
| Cartridge | NES 2.0, MMC3 mapper 4, vertical mirroring |
| Memory | 512 KiB PRG ROM, 16 KiB CHR ROM, 8 KiB volatile cartridge RAM, 2 KiB internal CPU RAM |
| Picture | 256 × 240 output, 256 × 176 play area, 32 independently projected strips, 8 sprites per scanline |

The [NTSC](evidence/mmc3/ntsc/result.json) and [PAL](evidence/mmc3/pal/result.json) tests cover 11 controller routes on Nestopia, FCEUmm and Mesen. FCEUX separately played the four FM2 movies. The [timing check](docs/VERIFY.md#timing) measures when PPU writes finish. The [hardware checklist](docs/BOARD.md) includes a diagnostic cartridge and a place to record a bench result.

## Scope and provenance

The earlier [mapper 0 versions](docs/NROM.md) use a flattened grid and remain buildable. The default build uses a convex portal traversal, variable-height sectors and a sampled collision map. Both engines are project-specific 6502 implementations. Neither id’s DOOM engine nor the Wolfenstein 3D engine is linked.

This is one adapted level. Expect 8-pixel strips, stepped projection, reduced textures, up to two visible world actors at once, a single weapon, simplified enemy behavior and a subset of map actions. The game has one floor and ceiling per sector. Looking vertically is a horizon shift. Independent eye height drives the perspective on steps, falls and moving floors. The converter targets this particular IWAD.

| SHA-256 | Digest |
| --- | --- |
| Input DOOM1.WAD | `1d7d43be501e67d927e415e0b8f3e29c3bf33075e859721816f652a526cac771` |
| NTSC, 540,688 bytes | `31e7502f6a577af9be014ac4bf97a1733e2d9e4e2df66252620d6758c1bb0408` |
| PAL, 540,688 bytes | `14f8edc50784b7a2f22e99432a8b6067afb83dffe8da50b2dee79dc861405f16` |

The source distribution excludes the IWAD, DOS files, generated graphics, music data, ROMs and video. DOOM and its game data belong to their respective owners. Build locally with your own copy.
