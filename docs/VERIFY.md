# Reproduce the tests

The original reports referenced on this page describe [compact-hud](../COMPACT-HUD.md). For current Hangar results see [Hangar Lights](FLIGHT.md), [reproduction steps](TESTING.md) and [reports](../evidence/flight/).

The evidence is for **emulated NTSC and PAL consoles**. Use the [physical test procedure](BOARD.md) to add a result for a real cartridge. The gameplay movies, the CPU-only test harness and the self-running diagnostic serve different purposes.

## Tools

The optional Linux scripts use Git, GNU Make, a C and C++ build toolchain with OpenMP, and a Python 3.12 environment. Run from the repository root. Keep assertions enabled in Python and C. The tested Python wheels used Pillow 13.0.0 and Shapely 2.1.2 with GEOS 3.13.1. Image and triangulation libraries can affect the exact binary.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r verify/requirements.txt
export WAD=/path/to/DOOM1.WAD
sh verify/tools.sh test
sh verify/check.sh
```

[tools.sh](../verify/tools.sh) fetches the revisions below into `deps/verify` and builds local executables in `build/tools`. It makes a separate worktree for the timing observer. The other cores remain unmodified. For just the assembler and linker, use `sh verify/tools.sh asm` and add `$PWD/build/tools` to PATH. No installation into system directories is needed.

| Project | Tested revision |
| --- | --- |
| [cc65](https://github.com/cc65/cc65) | `568b49d4794efd9e65b376452a2ea2883dde4363` |
| [Nestopia](https://github.com/libretro/nestopia) | `f7f5868259ded630f4d6a6cb5837d11425b37864` |
| [FCEUmm](https://github.com/libretro/libretro-fceumm) | `e13f3b02101e8e2a73633dd4f86c5a2ee2def8df` |
| [Mesen](https://github.com/libretro/Mesen) | `db07fcfce64cb09e95b4c61bff39d94c457eeddb` |
| [chips](https://github.com/floooh/chips), optional CPU-only probes | `7ef8776f637a6424ac615da64de6b968b06de791` |

[check.sh](../verify/check.sh) builds both regions, both diagnostic ROMs and the replays. It runs controller tests, map coverage, timing, the dense staircase view, the one-button experiment and byte comparisons against the supplied Hangar and Door movies. The default is two build jobs. For a faster first test on a single core use the following instead.

```sh
export PATH="$PWD/build/tools:$PATH"
make verify FRONTEND=build/tools/nestopia
python verify/sector_timing.py build/sectors build/tools/observer
```

All variants regenerate their data in separate directories under `build`. The playable NTSC game is `build/sectors/Nesdoom.nes`. Plain `make` also copies it to `build/Nesdoom.nes`. The [ROM checker](../verify/cartridge.py) examines the NES 2.0 header, vectors, graphics, sprite-zero setup and chip sizes.

## Controller tests

[headless.c](../verify/headless.c) runs a libretro core from power-on, supplies one controller byte per refresh and captures the core’s actual video callback. It reads the core’s exposed CPU RAM. It never writes game state. A reserved input byte invokes the console reset API in the reset test. The camera and actor readings come from the RAM record matching the visible nametable. A page change can take several refreshes.

The main [test suite](../verify/sector_verify.py) runs 11 input streams per region on each of three cores. That is 66 runs and 292,530 refreshes, excluding diagnostics, observer reruns and the additional staircase test. Read the full reports for [NTSC](../evidence/mmc3/ntsc/result.json) and [PAL](../evidence/mmc3/pal/result.json).

| Input | Required behavior |
| --- | --- |
| demo | Climb and descend all seven steps, project enemies at different heights, tilt, pause, open all doors, ride the lift, reach the exit with 19 kills |
| sweep | Clear all 29 hostiles, take seven supplies and finish with 31 rounds |
| drop | Fall 48 units from a step, then register 45 blocked moves trying to walk directly back up |
| clearance | Push against the first rising door and enter when the opening reaches 56 units |
| headroom | Ride to the top and fail to pass through the low side opening |
| pause | Freeze the world and picture on a moving lift, then resume and reach the top |
| restart, again | Start a fresh game after death and after reaching the exit |
| rotate | Rotate at both limits of vertical look, then level the view |
| sound | Test the score, effects, silence and restored music against actual audio samples |
| reset | Reset during play and return to the title |

The harness checks page order, horizontal scroll, timing and traversal faults, input queue depth, at most eight sprites on any line and no sprite on line 218 just after the synchronization hit or on the earlier layout’s line 222. It requires the full image to remain identical between flips when the scroll stays constant. On a pan it checks the field after compensating for the offset, masking the fixed weapon and sight. A separate [raw capture test](../verify/sector_capture.py) compares the overlapping RGB pixels directly. It also checks that both side masks stay opaque and the dashboard stays fixed.

No run reported an overrun. Each main replay reached the exit. The main run finishes with 34 HP on NTSC and 32 on PAL across all three cores. The extended run ends with 81 HP in all six cases. Emulators can differ in initial CPU/PPU phase and the timing of individual page flips. The tests compare outcomes across cores. Each core has its own palette.

The ROM uses an eight-direction mask to skip actors outside the field before the fine bearing calculation. `check_actor_bins` uses the assembled log and arctangent tables, checks 36,481 displacements against all 256 headings, and tests the possible differences between 32-sample bins. A close pickup must survive every direction. This tests the reject table separately from the routes.

## One-button experiment

The controller tests for [NTSC](../evidence/mmc3/ntsc/one-button.json) and [PAL](../evidence/mmc3/pal/one-button.json) each start on the ordinary playable cartridge. [one_button.py](../verify/one_button.py) generates two input streams, flips only bit 6 in one sample, and requires the same pre-press traces and identical subsequent buttons. Both runs pull the trigger once. The first door, sector, collision count and result of the shot must diverge. The diagnostic cartridge is unnecessary for this experiment.

```sh
d=build/sectors
python verify/one_button.py "$d/Nesdoom.nes" "$d/choice" \
  build/tools/nestopia build/tools/fceumm build/tools/mesen
cmp -l "$d/choice/closed.pad" "$d/choice/open.pad"
```

The expected difference is `1155 0 100`. The first number is a one-based decimal byte offset. The other two are octal, so 100 is 0x40. A nonzero status from `cmp` is expected. The recorded NTSC runs first differ on video callback 1164, ten refreshes after zero-based input 1154. Compare controller records, since each FM2 has its own identifier in its header.

The [optional browser player](../verify/play/) offers the same choice at input 1,155 and allows a controller takeover. The [WebAssembly check](../evidence/mmc3/ntsc/browser.json) compares the raw emulator callbacks and memory reads to a native NTSC run.

Vary the approach timing or use a real controller. In this [second NTSC test](../evidence/mmc3/ntsc/later.json) and [second PAL test](../evidence/mmc3/pal/later.json) the player waits another 17 polls before deciding. The new one-based position is 1,172.

```sh
python verify/one_button.py "$d/Nesdoom.nes" "$d/later" \
  build/tools/nestopia build/tools/fceumm build/tools/mesen --delay 17
```

The ROM has no movie reader. For a test independent of all included routes, boot the playable image without loading any movie. Pick a different path, aim away from a target or leave a door closed. The experiment establishes the behavior of this specific build. It cannot authenticate a recording of another program.

### Choose a stair and a heading

Choose the numbers **after** building. The [walk generator](../verify/stair_walk.py) uses only the Python standard library and the project’s controller tools. It writes a power-on FCEUX movie to `build/sectors/walks/`. The three arguments select the step, clockwise facing from east, and vertical look. The highest step at facing 0 looks back down the staircase. The look argument shifts the horizon in eight-pixel increments.

```sh
python verify/stair_walk.py build/sectors 7 0 -3
```

To test a walk exported by the [browser](../verify/play/README.md#pick-a-view-after-building-the-game), save it at **Walk paused** before taking control. Substitute its path for `saved.fm2`. Both planners must have produced identical button presses. The browser and Python versions create different movie identifiers.

```sh
python verify/stair_walk.py build/sectors 7 0 -3 \
  build/tools/nestopia build/tools/fceumm build/tools/mesen --saved saved.fm2
python verify/fm2.py build/sectors/Nesdoom.nes build/sectors/walks/step7-yaw0-look-3.fm2 \
  --check fceux --trace build/sectors/walks/step7-yaw0-look-3-0.csv
```

The script uses the displayed page to check X, Y, sector, eye, facing and look over the final eight refreshes on each native core. It also checks scrolling, blocked moves, timing flags, queue depth and sprite limits. For PAL use `build/sectors-pal` and omit the NTSC browser movie.

| Step | Facing | Look | Inputs | Sector | Eye |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 0 | 0 | 649 | 24 | 32 |
| 1 | 63 | +10 | 642 | 42 | 48 |
| 2 | 255 | −10 | 710 | 43 | 64 |
| 3 | 192 | −4 | 631 | 25 | 80 |
| 4 | 37 | −3 | 662 | 26 | 96 |
| 5 | 131 | +1 | 572 | 27 | 112 |
| 6 | 218 | −7 | 693 | 36 | 128 |
| 7 | 0 | −3 | 731 | 35 | 144 |

All eight selections matched across the three native emulators in [NTSC](../evidence/mmc3/ntsc/walks.json) and [PAL](../evidence/mmc3/pal/walks.json). FCEUX 2.6.5 with New PPU also replayed each saved browser walk. The [NTSC record](../evidence/mmc3/ntsc/walks.json) includes its final readings. The last step was tried at normal speed and in fast-forward with identical controller bytes. These are eight test cases. Some angles put a wall or the floor right in front of the viewer.

### Change one floor byte

The [floor experiment](../verify/stair_byte.py) keeps the controller samples identical and changes just one byte of map data in two **separate test copies**. It reads `sectorFloor` from the build’s symbol constants. The table lives at CPU address `$A600` in PRG bank 5, which maps at `$A000`. The byte for sector 27 is at file offset `16 + 5 × 8192 + ($A600 − $A000) + 27 = $A62B` including the header. The code in [fresh](../src/portals/world.inc) loads this table when starting the level.

Run the following after building the game and native cores. Omit `--video` if only the reports and controller files are needed.

```sh
python verify/stair_byte.py build/sectors build/stair-byte \
  build/tools/nestopia build/tools/fceumm build/tools/mesen --video
python verify/stair_byte.py build/sectors-pal build/stair-byte-pal \
  build/tools/nestopia build/tools/fceumm build/tools/mesen
cmp -l build/stair-byte/rise16/Nesdoom.nes build/stair-byte/rise32/Nesdoom.nes
cmp build/stair-byte/rise16/walk-0.pad build/stair-byte/rise32/walk-0.pad
```

The first comparison returns status 1 with the single difference `42540 51 53`. The offset is one-based decimal. The values are octal. The second comparison succeeds silently. Different ROMs need different FM2 header checksums, even with the same input bytes.

The floor encoding is `(value − 32) × 8`. The fourth stair stays at +56. The controller starts with the 565 samples from step 5, facing 128, look 0. After 91 idle samples, A fires once on sample 657. Another 244 idle samples bring the total to 901. All three mounted images use exactly the same CPU code and CHR data.

| Byte | Fifth floor | Rise | Final sector | Feet | Eye | Blocked moves | Shots | Kills |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original `0x29` | 72 | 16 | 27 | 72 | 112 | 0 | 1 | 1 |
| Test A `0x2A` | 80 | 24 | 27 | 80 | 120 | 0 | 1 | 1 |
| Test B `0x2B` | 88 | 32 | 26 | 56 | 96 | 2 | 1 | 0 |

The CPU’s climb limit is 24. In the first two runs the same guards stand at +104. Increasing the eye from +112 to +120 moves them down in the picture. At input 565 the [RGB check](../verify/stair_film.py) finds 709 green playfield pixels in each run, starting on rows 76 and 80 respectively. After shifting by four rows the masks match outside the fixed sight. In the third run the camera remains below the fifth tread and no green guard pixels appear. The test checks the counters, the visible page and the original emulator pixels separately.

The [NTSC](../evidence/mmc3/ntsc/stair-byte.json) and [PAL](../evidence/mmc3/pal/stair-byte.json) logs contain all three cartridge hashes, the changed byte offset and the results on Nestopia, FCEUmm and Mesen. The separate FCEUX 2.6.5 checks are [NTSC](../evidence/mmc3/ntsc/stair-fceux.json) and [PAL](../evidence/mmc3/pal/stair-fceux.json). To repeat those with New PPU, pair each movie with the image in its own folder.

```sh
for d in build/stair-byte/rise* build/stair-byte-pal/rise*; do
  python verify/fm2.py "$d/Nesdoom.nes" "$d/Walk.fm2" --check fceux --trace "$d/walk-0.csv"
done
```

### Dense sight lines

A separate [controller route](../verify/overlook.py) walks past the armor to two positions looking back across the staircase. It repeats turns with varying arcs at three tilt settings. A fixed-length turn can keep sampling the same few headings at the page cadence. The test checks actual heading variation and keeps the eyes and feet fixed in each sweep.

| Nestopia | Average during the repeated turns | Longest gap | Peak backlog |
| --- | ---: | ---: | ---: |
| [NTSC](../evidence/mmc3/ntsc/overlook.json) | 8.472 views/s | 9 refreshes | 9 polls |
| [PAL](../evidence/mmc3/pal/overlook.json) | 8.007 views/s | 8 refreshes | 8 polls |

The 16.929 views/s in the main NTSC recording is a route average. It counts the intervals beginning on an active gameplay page, excluding the map and exit screen. The stress test illustrates why a single guaranteed rate would be misleading. Slow projection holds the last complete page while inputs accumulate.

## Timing

The [observer patch](../verify/nestopia-cycle-observer.patch) logs stores to the ROM's phase byte at `$004A` with the emulated CPU cycle relative to vblank. [sector_timing.py](../verify/sector_timing.py) checks the order of submissions, border writes and NMI completions, then compares the entire CSV against a clean Nestopia run, including picture and RAM hashes. Each view uses two transfers.

| System | Conservative frame boundary | Last pre-vblank marker | Remaining | PPU deadline after vblank | Last PPU marker | Remaining |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [NTSC](../evidence/mmc3/ntsc/timing.json) | 29,780 | 29,597 | 183 | 2,273 | 2,133 | 140 |
| [PAL](../evidence/mmc3/pal/timing.json) | 33,247 | 33,092 | 155 | 2,557 | 2,274 | 283 |

All entries are CPU cycles. The table takes maxima over six routes per region. PAL uses only the first 24 lines of its longer vblank to leave room for hardware OAM refresh. The additional dense view left 142 cycles on NTSC and 284 on PAL. These are the measured margins to the final PPU access marker. They do not include an allowance for changes to the transfer code. The observer does not establish a worst-case guarantee for every possible input or board revision.

## Map coverage and CPU probes

```sh
export PATH="$PWD/build/tools:$PATH"
make check-map OPENMP=-fopenmp
OMP_NUM_THREADS=2 build/tools/sector_poses build/sectors/Nesdoom.nes build/sectors/game.lbl 1 16 1
```

* [portal_check.c](../verify/portal_check.c) reads the ROM tables and tests the horizontal traversal on the host with the doors open. It covers 64,465 valid sample centers × 256 headings, 16,503,040 poses in all. All [528,097,280 strips terminated](../evidence/mmc3/ntsc/portal-check.txt). Peak counts were 142 piece visits, 121 spans and 15 pending intervals. This test checks connectivity and bounds. It omits vertical pixels and PPU timing.
* [sector_poses.c](../verify/sector_poses.c) executes the actual 6502 code with the chips CPU core, without interrupts, input or a PPU. It deliberately sets up synthetic camera states. The arguments are position stride, heading stride and a flag for a second buffer fill. The [recorded run](../evidence/mmc3/ntsc/poses.txt) covers all valid centers, 16 offset headings per center and two door and mover configurations, varying tilt. Each of 2,062,880 poses ran twice with opposite initial tile bytes. The probe checks all 800 tile writes, that the queued view is untouched, that the output is independent of the starting fill, and the sprite limit. The mean was 86,403 CPU cycles per synthetic view. The slowest sample took 234,137 cycles near the stairwell. These figures exclude interrupts and PPU transfers. Use the controller runs for observed gameplay rates. Use `16 32 1` for a quick sample.

The [TV diagnostic](BOARD.md) adds its own compressed input and checks to unused ROM space. The [test harness](../verify/testcart.py) confirms that the diagnostic redirects the controller call while keeping the existing renderer intact. On all three cores in [NTSC](../evidence/mmc3/ntsc/testcart.json) and [PAL](../evidence/mmc3/pal/testcart.json) the screen showed PASS. Intentionally ending the input stream immediately produced FAIL.

## Replay in another emulator

The [FM2 files](../replays/) contain only FCEUX movie metadata and controller inputs. They have no save state, game assets or embedded video. Build the matching game and choose **File → Movie → Play Movie** in FCEUX 2.6.5 with New PPU enabled. To repeat the automated check after the main tests, use a Linux FCEUX build with Lua and an available display.

```sh
python verify/fm2.py build/sectors/Nesdoom.nes build/sectors/Movie-demo.fm2 --check fceux
python verify/fm2.py build/sectors/Nesdoom.nes build/sectors/Movie-sweep.fm2 --full --check fceux
```

Substitute `build/sectors-pal` for PAL. The [Lua reader](../verify/fceux.lua) reports state without editing it. The checks compare the visible height sequence, door and lift changes and exit state. A flip can occur on neighboring polls on different cores.

| Region | Main movie | All enemies |
| --- | --- | --- |
| NTSC | [19 kills](../evidence/mmc3/ntsc/Movie-demo.json) | [29 kills](../evidence/mmc3/ntsc/Movie-sweep.json) |
| PAL | [19 kills](../evidence/mmc3/pal/Movie-demo.json) | [29 kills](../evidence/mmc3/pal/Movie-sweep.json) |

The four door movies and the separate corridor recording were also played from power-on in FCEUX. Use the corresponding clean trace to check an existing movie. These checks compare every encoded button, the page sequence, error flags and the ending state. The corridor trace comes from the [recording steps](VIDEO.md#controller-only-excerpts).

```sh
for action in closed open; do
    python verify/fm2.py build/sectors/Nesdoom.nes "build/sectors/choice/$action.fm2" \
      --check fceux --trace "build/sectors/choice/$action-0.csv"
done
python verify/fm2.py build/sectors/Nesdoom.nes build/corridor/Corridor.fm2 \
  --check fceux --trace build/corridor/trace.csv
```

The reports cover [closed NTSC](../evidence/mmc3/ntsc/Movie-closed.json), [open NTSC](../evidence/mmc3/ntsc/Movie-open.json), [closed PAL](../evidence/mmc3/pal/Movie-closed.json), [open PAL](../evidence/mmc3/pal/Movie-open.json) and [the corridor](../evidence/mmc3/ntsc/Movie-corridor.json).

For the exact capture parameters, cut points, video verification and time-stamped readings, see [the recording guide](VIDEO.md).
