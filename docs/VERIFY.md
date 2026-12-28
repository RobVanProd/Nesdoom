# Reproduce the tests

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

The harness checks page order, horizontal scroll, timing and traversal faults, input queue depth, at most eight sprites on any line and no sprite on line 222. It requires the full image to remain identical between flips when the scroll stays constant. On a pan it checks the field after compensating for the offset, masking the fixed weapon and sight. A separate [raw capture test](../verify/sector_capture.py) compares the overlapping RGB pixels directly. It also checks that both side masks stay opaque and the dashboard stays fixed.

No run reported an overrun. Each main replay reached the exit. The extended NTSC route ends with 83 HP on Nestopia and 81 on FCEUmm and Mesen. Emulators can differ in initial CPU/PPU phase and the timing of individual page flips. The tests compare outcomes across cores. Each core has its own palette.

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

### Dense sight lines

A separate [controller route](../verify/overlook.py) walks past the armor to two positions looking back across the staircase. It repeats turns with varying arcs at three tilt settings. A fixed-length turn can keep sampling the same few headings at the page cadence. The test checks actual heading variation and keeps the eyes and feet fixed in each sweep.

| Nestopia | Average during the repeated turns | Longest gap | Peak backlog |
| --- | ---: | ---: | ---: |
| [NTSC](../evidence/mmc3/ntsc/overlook.json) | 8.883 views/s | 8 refreshes | 8 polls |
| [PAL](../evidence/mmc3/pal/overlook.json) | 8.208 views/s | 7 refreshes | 7 polls |

The 17.528 views/s in the main NTSC recording is a route average. It counts the intervals beginning on an active gameplay page, excluding the map and exit screen. The stress test illustrates why a single guaranteed rate would be misleading. Slow projection holds the last complete page while inputs accumulate.

## Timing

The [observer patch](../verify/nestopia-cycle-observer.patch) logs stores to the ROM's phase byte at `$004A` with the emulated CPU cycle relative to vblank. [sector_timing.py](../verify/sector_timing.py) checks the order of submissions, border writes and NMI completions, then compares the entire CSV against a clean Nestopia run, including picture and RAM hashes. Each view uses two transfers.

| System | Conservative frame boundary | Last pre-vblank marker | Remaining | PPU deadline after vblank | Last PPU marker | Remaining |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [NTSC](../evidence/mmc3/ntsc/timing.json) | 29,780 | 29,623 | 157 | 2,273 | 2,200 | 73 |
| [PAL](../evidence/mmc3/pal/timing.json) | 33,247 | 33,121 | 126 | 2,557 | 2,309 | 248 |

All entries are CPU cycles. The table takes maxima over six routes per region. PAL uses only the first 24 lines of its longer vblank to leave room for hardware OAM refresh. The additional dense view left 75 cycles on NTSC and 250 on PAL. These are the measured margins to the final PPU access marker. They do not include an allowance for changes to the transfer code. The observer does not establish a worst-case guarantee for every possible input or board revision.

## Map coverage and CPU probes

```sh
export PATH="$PWD/build/tools:$PATH"
make check-map OPENMP=-fopenmp
OMP_NUM_THREADS=2 build/tools/sector_poses build/sectors/Nesdoom.nes build/sectors/game.lbl 1 16 1
```

* [portal_check.c](../verify/portal_check.c) reads the ROM tables and tests the horizontal traversal on the host with the doors open. It covers 64,465 valid sample centers × 256 headings, 16,503,040 poses in all. All [528,097,280 strips terminated](../evidence/mmc3/ntsc/portal-check.txt). Peak counts were 142 piece visits, 121 spans and 15 pending intervals. This test checks connectivity and bounds. It omits vertical pixels and PPU timing.
* [sector_poses.c](../verify/sector_poses.c) executes the actual 6502 code with the chips CPU core, without interrupts, input or a PPU. It deliberately sets up synthetic camera states. The arguments are position stride, heading stride and a flag for a second buffer fill. The [recorded run](../evidence/mmc3/ntsc/poses.txt) covers all valid centers, 16 offset headings per center and two door and mover configurations, varying tilt. Each of 2,062,880 poses ran twice with opposite initial tile bytes. The probe checks all 704 tile writes, that the queued view is untouched, that the output is independent of the starting fill, and the sprite limit. This took tens of minutes here. Use `16 32 1` for a quick sample.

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
