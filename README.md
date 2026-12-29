# Nesdoom · Hangar Lights

Walk up the steps in **DOOM’s E1M1**, look back into the lobby and switch off the lights. The NES CPU finds the visible walls, moves the guards and places their shadows. This is a playable, single-map adaptation built around a custom 6502 sector renderer. It uses the map and artwork from your copy of the shareware WAD.

| Upper landing • lights off | Same cartridge and camera • lights on |
| :---: | :---: |
| ![A guard approaches between copper panels](docs/flight/off.png) | ![A ceiling fixture, a pool around the pistol and a moving shadow under the guard](docs/flight/on.png) |

Both images show **refresh 1,500** in Nestopia. The two controller recordings differ at just one sample, Select + B at 1,422. The light changes 964 pixels on the ceiling, 649 on the deck and 404 under the guard. When the guard falls, the shadow disappears. [Try the comparison](web/) · [How it works](docs/FLIGHT.md) · [Inspect the results](evidence/flight/) · [Test on a console](docs/BOARD.md)

**Hardware target** — An NTSC or PAL NES with an ordinary MMC3 cartridge. The results here come from emulators. A physical console test is still open.

## Start playing

Use Python 3.12, GNU Make, ca65 and ld65. On Linux the setup script builds the tested assembler and linker. Supply your own shareware **DOOM1.WAD v1.9** or a ZIP containing it.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
sh verify/tools.sh asm
export PATH="$PWD/build/tools:$PATH"
export WAD=/path/to/DOOM1.WAD
make sectors-lit
```

Load **`build/sectors-lit/Nesdoom.nes`** in an NTSC NES emulator. Keep normal CPU speed, the hardware limit of eight sprites per scanline and mapper 4 support. Use `make sectors-lit-pal` and `build/sectors-lit-pal/Nesdoom.nes` for PAL. For the standard edition, `make` also puts an NTSC copy at `build/Nesdoom.nes`. Use `make sectors-pal` for standard PAL.

| Controller 1 | Hangar | Arc Fault |
| --- | --- | --- |
| Start | Start or toggle map | Start or toggle map. Hold B at start for 72 sentries |
| Up / Down | Walk forward or back | Walk forward or back |
| Left / Right | Turn | Turn |
| A | Fire pistol with vertical auto-aim | Fire |
| B | Use a door or exit. Hold with a direction to run or turn faster | Use breaker or shutter. Hold with Left / Right to strafe |
| Select + Up / Down | Look up or down | Look up or down |
| Select + B, directions released | Toggle lamps in Hangar Lights | Cycle two lamp positions and off |
| Select alone | Cycle music, effects and silence | — |

Turn left toward the computer room, climb both flights and look back down from the upper landing. Try firing while a guard is on another floor. To repeat the test, the [offline player](web/) accepts a keyboard, touch or gamepad and lets you take control during a replay. [Build the controller movies and video](docs/FLIGHT.md#reproduce-the-demonstration).

| Guards above the player | Looking down from the landing |
| :---: | :---: |
| ![Two guards at the top of the steel steps](docs/flight/stairs.png) | ![Looking back along the staircase toward the blue floor](docs/flight/landing.png) |

## Measured performance

The numbers count completed views delivered to the display per second of active NTSC play. Each column uses the same controller recordings. At 60.10 Hz, a new page every three refreshes gives 20.03 views/s. Fine scrolling can move pixels between pages.

| NTSC route | [Compact HUD](COMPACT-HUD.md) | [Renderer Lab](evidence/lab/hangar/routes.json) | [Standard](evidence/flight/standard/routes.json) | [Hangar Lights](evidence/flight/lights/routes.json) |
| --- | ---: | ---: | ---: | ---: |
| Stairs to exit | 16.93 | 22.00 | 22.92 | **22.88** |
| All 29 enemies | 18.11 | 23.45 | 24.26 | **24.24** |
| Corridor excerpt | 16.81 | 21.64 | 22.26 | **22.29** |
| Turns at stair overlook | 8.47 | 17.84 | 20.21 | **20.17** |

Run `python check/recount_hangar.py` from the repository root to verify every rate in the last two columns using the included register traces. This works with Python’s standard library alone.

**Frame times vary.** On the hardest turn test, 92 of 1,374 intervals exceeded three refreshes. The longest took five. Individual sweeps averaged 18.77 to 21.85 views/s. The exit and all-enemies runs each included six-refresh intervals, about 100 ms. A separate observer counted [10,113 completed page flips](evidence/flight/lights/bus.json) from PPU and MMC3 writes across the four whole recordings, including time outside the active windows.

The engine preserves the oblique walls and 85 sectors. Limits include sampled collision, two visible world actors at a time, one weapon and a subset of pickups and map actions. Stairs and lifts change world elevation. Looking up or down shifts the projection horizon separately. The project uses its own engine code. [Sector renderer](docs/ENGINE.md) · [Experiment design and timing](docs/TESTING.md) · [Study of Halls of Karmak on MMC5](study/mmc5/)

## Arc Fault · a game designed around the NES

| Vault, lamp off | Same cartridge, lamp on |
| :---: | :---: |
| ![Dark chamber with steps and a sentry](docs/lab/dark.png) | ![Amber halo, blue pool and a shadow on the deck](docs/lab/light.png) |

`make arc` builds this original game with its own art, maps and sounds. It runs without an IWAD. Load **`build/arc/vault.nes`** on NTSC. Clear each wave, find the breaker and use B at the exit shutter. In the first bay the breaker is up the stairs to the left. A freight lift moves when you step onto it. B on the map changes the lamp setting.

On the [12-bay endurance run](evidence/lab/vault/compare.json), Vault delivered **30.05 views/s** for 333.25 seconds of active play. All 10,014 intervals lasted two refreshes. Of those pairs, 9,474 changed camera and 9,343 changed playfield pixels. The player fired 483 times and defeated 72 sentries. [Arc renderer](docs/ARC.md) · [Movement](evidence/lab/vault/motion.json) · [PPU writes](evidence/lab/vault/ppu.json) · [CPU cycles](evidence/lab/vault/tour-cycles.json)

## Inspect a build

Both games use MMC3, vertical mirroring, 512 KiB of PRG ROM and 8 KiB of cartridge RAM. Hangar uses 16 KiB of CHR ROM and Vault uses 128 KiB. The mapper supplies banking and scanline interrupts. The NES CPU handles projection and game logic.

| File | SHA-256 |
| --- | --- |
| Hangar Lights NTSC | `5d82cf79a52f2987601837c05dd115f16122d48bb7fcc59de46ed158332a9d5d` |
| Hangar Lights PAL | `21c14c1dda2befefe1acb434e2c3558530fbfddf4a22550a48db7b28f5563a15` |
| Hangar standard NTSC | `c411752bb6293e4b6abe7c3cbab71c88b22cf6805235b89042f00825c1feb1d7` |
| Hangar standard PAL | `7c0a1c03d1bcb32dbf26fc632076c514451c6aeec925a8672a27c33f91c33e24` |
| Arc Fault · Vault NTSC | `cc35f8eb6dca9d4142687950addc2ca86c1c0276a819bed2826d0b6a8009e46b` |
| Input DOOM1.WAD | `1d7d43be501e67d927e415e0b8f3e29c3bf33075e859721816f652a526cac771` |

This source tree omits the IWAD, game binaries, converted assets and video. DOOM and its game data belong to their respective owners. Use your own copy for local builds. Screenshots are emulator output enlarged 3× with nearest-neighbor scaling. [Earlier compact HUD release](COMPACT-HUD.md) · [Older mapper 0 builds](docs/NROM.md)
