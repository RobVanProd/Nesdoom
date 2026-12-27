# The smaller mapper 0 builds

These targets preserve the original flat Hangar experiment and a more detailed NROM version. Both use a 75 × 47 grid derived from the WAD. They require 32 KiB PRG ROM and 8 KiB CHR ROM with no cartridge work RAM. The classic build uses horizontal mirroring. The detailed, PAL and lab targets use vertical mirroring for two display pages. Each image is 40,976 bytes with its header. Use the default [MMC3 build](../README.md) for the stairs, lift and variable sector heights.

| Target | Play area | Projection | Sound |
| --- | --- | --- | --- |
| `classic` | 256 × 128 | 16 rays, each two columns wide, one picture per refresh on the original tests | Silent |
| `detail` | 256 × 176 | 32 rays over two NTSC refreshes | NES effects |
| `pal` | 256 × 176 | 32 rays over two PAL refreshes | NES effects |
| `lab` | 256 × 176 | Original Sector Nine range using the detailed renderer, no WAD | NES effects |

The grid renderer is a custom 6502 raycaster. It snaps the layout and simplifies the level to one height. The detailed build divides the work into 17 rays and 15 rays, with up to 20 grid crossings per ray. Distant surfaces use a fallback. An input queue and two nametables allow a new complete picture every second refresh on the tested routes, about 30.05 per second on NTSC or 25 on PAL. Visibility and combat use the last completed view. The 12 enemies in this version stay in place.

## Play

Start enters the game and restarts on death or exit. Up and Down move, Left and Right turn, A fires, and B uses a door or the exit. In the detailed builds, Start also pauses on an automap and Select toggles sound. In the lab, go straight ahead, shoot the targets, use the door and continue to the exit.

With the [tools](VERIFY.md#tools) available, use the following commands.

```sh
export PATH="$PWD/build/tools:$PATH"
make lab
export WAD=/path/to/DOOM1.WAD
make detail pal classic nrom-replays nrom-chips
make testcart testcart-pal
```

Each ROM is in `build/TARGET/Nesdoom.nes`. The NTSC and PAL diagnostic variants drive the supply and combat route themselves.

## Checks

```sh
export FRONTEND=build/tools/nestopia
export OTHER_FRONTEND=build/tools/fceumm
export THIRD_FRONTEND=build/tools/mesen
make verify-classic verify-detail verify-pal verify-lab verify-testcart verify-testcart-pal
python verify/detail_timing.py build/detail build/tools/observer
python verify/detail_timing.py build/pal build/tools/observer
python verify/detail_timing.py build/lab build/tools/observer
python verify/traverse.py build/pal build/tools/observer --stride 32
python verify/traverse.py build/detail build/tools/nestopia
python verify/traverse.py build/detail build/tools/observer
```

The full [NTSC traversal](../evidence/nrom/detail/traverse-1.json) takes 610,570 emulator refreshes. It opens all four doors, clears all enemies and visits every one of 1,098 reachable cells in all 256 headings using only controller input. The [observer run](../evidence/nrom/detail/observer-traverse-1.json) produced the same CSV hash. Its latest lower-border transfer ended at cycle 29,580, 200 before the conservative NTSC frame boundary. The latest PPU marker was at 2,132, leaving 141 cycles. The [PAL sample](../evidence/nrom/pal/traverse-32.json) visits the same cells with full turns in 35 of them.

The [CPU-only test](../verify/poses.c) runs separately with `build/tools/poses build/detail/Nesdoom.nes build/detail/game.lbl 1 1`. It deliberately initializes synthetic poses to test both halves of the renderer under unusual conditions. The [35,864,576-pose report](../evidence/nrom/detail/poses.txt) excludes input, interrupts, PPU and DMA time.

The original NTSC [results](../evidence/results.json) and [timing](../evidence/timing.json) remain available. The original route does 2,265 updates across 2,268 refreshes including boot. Use [validation.py](../verify/validation.py) and [timing.py](../verify/timing.py) for the classic single-refresh marker sequence only. See the current [classic](../evidence/nrom/classic/result.json), [detail](../evidence/nrom/detail/result.json), [PAL](../evidence/nrom/pal/result.json) and [lab](../evidence/nrom/lab/result.json) reports for the repeat runs.

## Recreate the NROM captures

```sh
python verify/capture.py build/detail build/tools/nestopia build/nrom-video
python verify/film.py build/detail build/nrom-video
python verify/compare.py build build/tools/nestopia build/comparison
```

The [NTSC capture](../evidence/nrom/detail/capture.json) ends with all 12 enemies cleared, four doors, 67 HP and 28 rounds. An independent host calculation compared 72,480 wall rays, including capped rays, with the cartridge outputs. All agreed. The [comparison](../evidence/nrom/detail/comparison.json) runs the same movement, fire and use inputs on both NTSC grid builds.

## ROM checksums

| Build | SHA-256 |
| --- | --- |
| Original `classic` | `d97157c40204d4772c80a89213c274f822a03a86eee540407d8f7220d850d2bd` |
| NTSC `detail` | `c138a71193fcd962caf5d9d2facc1a09ae24724e0087cb42101f9d033d95d6b5` |
| `pal` | `1a0ddc2b00100097faee6b625c528fe5b895492682fecb81cdfc5aad93166a16` |
| `lab` | `c710b2435ee232590d9fc4a22b52e7208315846e01c3124dffaca67716dbb9d3` |
