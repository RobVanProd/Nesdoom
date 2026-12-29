# Nesdoom · Two ways to build a first-person game for the NES

**Hangar** runs an adaptation of DOOM’s E1M1 map on a custom 6502 sector engine. **Arc Fault** is an original game designed around a stricter timing target. Both cartridges read controller 1, simulate the world and build the picture on the NES. The tests below run in emulators. A physical console check is still open.

| Arc Fault · Vault, lamp off | Same cartridge, same camera, lamp on |
| :---: | :---: |
| ![Dark chamber with steps on the left and a sentry in front of the shutter](docs/lab/dark.png) | ![Dithered amber halo on the ceiling, blue pool and shadow on the deck](docs/lab/light.png) |

The pictures come from refresh 180 in two power-on runs. Only **2,328 of 61,440 pixels** changed. Look above the barrel and directly under the sentry. The CPU places the light and shadows. The NES picture processor draws the dots from 8×8 patterns stored on the cartridge. [Inspect the method](docs/ARC.md) · [Study Halls of Karmak](study/mmc5/) · [Reproduce the captures](docs/TESTING.md) · [Read the measurements](evidence/lab/)

## Start playing

Use Python 3.12, GNU Make and the cc65 assembler and linker. On Linux the setup script builds the tested tool versions. If you already have ca65 and ld65, you can skip that script.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
sh verify/tools.sh asm
export PATH="$PWD/build/tools:$PATH"
make arc
```

Load **`build/arc/vault.nes`** in an NTSC NES emulator that supports MMC3 with normal timing and the eight-sprites-per-line limit. Arc Fault includes its own art, rooms and sounds. To build Hangar, supply your own shareware **DOOM1.WAD v1.9** or a ZIP containing it.

```sh
export WAD=/path/to/DOOM1.WAD
make
make sectors-pal
python check/movies.py build/arc build/play-kit --hangar build/sectors/Nesdoom.nes
```

Use **`build/Nesdoom.nes`** for NTSC Hangar or **`build/sectors-pal/Nesdoom.nes`** for PAL. The last command pairs six NTSC games and editions with input movies for FCEUX with New PPU enabled. Leave off `--hangar` and its argument for Arc Fault alone. The [offline player](web/) also supports touch, gamepads, takeover and exporting a new input movie.

| Controller 1 | Arc Fault | Hangar |
| --- | --- | --- |
| Start | Start or toggle map. Hold B while starting for 72 sentries instead of 48 | Start or toggle map |
| Up / Down | Walk forward or back | Walk forward or back |
| Left / Right | Turn | Turn |
| A | Fire | Fire pistol with vertical auto-aim |
| B | Use breaker or shutter. Hold with Left / Right to strafe | Use a door or exit with the D-pad released. Hold with a direction to run or turn faster |
| Select + Up / Down | Look up or down | Look up or down |
| Select + B | Cycle two lamp positions and off with the D-pad released | — |
| Select alone | — | Cycle music, effects and silence |

**Arc Fault** — Clear each wave, find the breaker, press B close to it, then use B at the exit shutter. In the first bay the breaker is up the stairs to the left. A freight lift moves when you step onto it. Start opens the map. B on the map changes the lamp setting.

**Hangar** — Turn left toward the computer room. Climb both flights, aim at the guards above you and look back down from the landing. Compare [two input movies](replays/) named Door-closed and Door-open. The only difference is a single B press at input 1,155. [NTSC results](evidence/lab/hangar/ntsc/one-button.json)

## What sustained its rate

Each number below counts completed views delivered to the display. NTSC refreshes at about 60.10 Hz. One new page every two refreshes gives 30.05 views/s. The PPU can also scroll a picture between pages. A completed page can repeat the same pixels.

| Game and NTSC input | Earlier compact HUD | This branch |
| --- | ---: | ---: |
| [Arc Fault · Vault, 12 bays, endurance](evidence/lab/vault/compare.json) | — | **30.05** |
| [Hangar, stairs to exit](evidence/lab/hangar/routes.json) | 16.93 | **22.00** |
| Hangar, all 29 enemies | 18.11 | **23.45** |
| Hangar, corridor excerpt | 16.81 | **21.64** |
| Hangar, turns at the stair overlook | 8.47 | **17.84** |

In **333.25 seconds of active Vault play**, the display received 10,015 pages. All 10,014 intervals lasted two refreshes. The camera changed between 9,474 page pairs and the playfield pixels changed between 9,343. The player fired 483 times and defeated 72 sentries. These results cover the supplied route through the 12 bays. The [movement counts](evidence/lab/vault/motion.json), [PPU register test](evidence/lab/vault/ppu.json) and [cycle measurements](evidence/lab/vault/tour-cycles.json) answer different questions.

Hangar keeps the map’s oblique walls and 85 sectors. Some views pass through many more openings than others. The engine has variable frame times, a sampled collision map, a single weapon, two visible world actors at a time and a subset of map actions. The player’s height changes with steps and lifts. Looking up or down shifts the horizon independently. The project uses its own 6502 code, with no engine code from DOOM or Wolfenstein 3D.

## Inspect a build

Both targets use an unmodified console design with mapper 4, vertical mirroring, 512 KiB of program ROM and 8 KiB of cartridge RAM. Vault uses 128 KiB of graphics ROM and Hangar uses 16 KiB. The mapper supplies memory banking and scanline interrupts. All projection and game logic run on the NES CPU.

| File | SHA-256 |
| --- | --- |
| Arc Fault · Vault NTSC | `cc35f8eb6dca9d4142687950addc2ca86c1c0276a819bed2826d0b6a8009e46b` |
| Hangar NTSC | `81bda49f17d2597b5179f3de8392acb4b2ca586373d7bb22a3d9a88fbcc960ca` |
| Hangar PAL | `fec4b475fe55ba9b0b37e6ceeaf62608dc651f04535ce47b0a75ae4aa82f65dd` |
| Input DOOM1.WAD | `1d7d43be501e67d927e415e0b8f3e29c3bf33075e859721816f652a526cac771` |

[Arc Fault renderer](docs/ARC.md) · [Experiments, timing and console test](docs/TESTING.md) · [Hangar sector engine](docs/ENGINE.md) · [Earlier compact HUD release](COMPACT-HUD.md) · [Older mapper 0 builds](docs/NROM.md)

This source tree omits the IWAD, game binaries, converted DOOM assets and video. DOOM and its game data belong to their respective owners. Use your own copy for local builds. The Arc Fault screenshots above are native emulator output at 3× integer scale.
