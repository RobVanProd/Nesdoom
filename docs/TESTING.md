# Repeat the measurements

For a quick check from the published traces, use `python check/recount_hangar.py`. No external packages are required for this step. See [what the recount measures](../evidence/flight/).

Use the [build instructions](../README.md#start-playing) from this branch with Python assertions enabled. Keep the current directory at the repository root. See [Hangar Lights and standard](../evidence/flight/) for the current Hangar builds and [Renderer Lab](../evidence/lab/) for Arc Fault, the earlier Hangar build and the MMC5 study. The older files in `evidence/mmc3` and the video notes for the compact HUD describe the [previous cartridge](../COMPACT-HUD.md).

## 1. Run the cartridge in an ordinary emulator

Turn on normal sprite limits. Disable overclock, run-ahead, cheats, saved states and any extra scanlines. Select one standard NES controller in port one. For FCEUX 2.6.5 use New PPU. First load the cartridge, then the matching FM2 movie from `build/play-kit`. You can also power on without a movie and play by hand.

The movie contains only controller input. Each `.pad` in [check/inputs](../check/inputs/) stores one byte per TV refresh. Bits 0 through 7 are Right, Left, Down, Up, Start, Select, B and A. The authoring helper in `check/route.py` used observed game state to choose controller samples. It is absent from the validation runs and the cartridges. For a clean independence test, build the ROM first and ask another player to choose an unfamiliar route or change an input.

## 2. Build the measuring tools

Allow several GiB for local dependencies, compiled cores and traces. Use Git, Make, a C/C++ compiler with OpenMP, Python, gzip and the packages from `requirements.txt`. On Linux run

```sh
sh verify/tools.sh test
sh verify/bus.sh
sh check/profile.sh
export PATH="$PWD/build/tools:$PATH"
ARC_CONTROL=1 make verify-arc
python check/motion.py build/check/vault/nestopia.csv
python check/recount.py build/check
```

The first script pins cc65, libretro Nestopia 2.0.0 f7f5868, FCEUmm e13f3b0, Mesen 0.9.9 db07fcf and the chips 6502 model. The next two scripts build observers from separate Nestopia worktrees. The original emulator binary stays separate. See [the register observer](../verify/nestopia-bus.patch), [the cycle observer](../check/cycles.patch) and [the cold boot suite](../check/verify_arc.sh).

### Vault

[The recount script](../check/recount.py) needs only Python's standard library. It can also run inside the unpacked proof archive without ROMs or emulators. It checks register events, display state and each input byte before comparing the totals to the published reports. Add `--all` if you have all five editions. A recount checks stored observations. Run the emulators to collect fresh observations.

* `tour.json` follows the active game through 12 bays. The first and last active page changes are at refreshes 96 and 20,124, with 10,014 gaps. Divide the gap count by the elapsed NTSC time between the two page changes. Do not include the title or victory screen in that rate.
* `tour-cycles.json` also includes the end screen. There were 10,053 submissions, 10,052 completed pages and one in flight when sampling stopped. Use `playing.draw` for drawing alone, `playing.busy` for drawing plus simulation and queue work and `interrupts_by_refreshes` for interrupt time. `paint_sprites` includes waiting for a free sprite buffer. The individual stage counts overlap.
* `ppu.json` checks the sequence independently of the ROM's page counter. A CPU write observer records PPUCTRL, MMC3 interrupt reloads and cumulative PPUDATA writes. [The decoder](../verify/registers.py) identifies the display page at the instrument split, checks the two transfer bursts and compares the recovered page switches to the unmodified run. The byte total excludes sprite DMA. Negative fixtures in `check/register_faults.py` test each layout.
* `compare.json` compares gameplay, controller, timing and published data from refresh 93. Different palettes and startup memory make cross-core image and RAM hashes unsuitable for equality checks. The NMI counters may start one tick apart and must never drift. Vault agreed on all 84 other fields. The 25 Hz edition separately reports differences in the CPU's in-progress drawing marker. Every published page and all gameplay fields must still agree.
* [The motion report](../evidence/lab/vault/motion.json) covers the 20,030 active refreshes including the last page's second refresh. The 8-bit shot counter changed from 255 to 0 once, then finished at 227. The script counts 483 individual increases. It also distinguishes camera changes, RGB changes between the first samples of new pages and RGB changes at any refresh, including scroll and sprites.
* `hold` and `wag` exercise long sightlines in bay 9. The ten controller cases check additional interactions including brief presses, pause, repeat play, turning, combat and lift travel.

Run the other editions after Vault. The long synthetic test below uses a comparison build with light placement disabled. It executes the cartridge's drawing routines in a CPU model with controlled starting RAM. It compares 10 groups of 50,000 synthetic cases. Differences are allowed only where a ceiling or deck tile can become an appropriate lamp or shadow pattern. It also checks buffer ownership and writes. The samples include unusual states. These timings omit video interrupts and do not predict a complete gameplay interval by themselves.

```sh
sh check/verify_arc.sh meter lit30 lit25 lit20
d=build/arc
VAULT=1 LIGHTING=1 ROTATE=1 OMP_NUM_THREADS=2 build/tools/arc-poses \
  "$d/vault.nes" "$d/vault.lbl" 50000 \
  "$d/vault-control.nes" "$d/vault-control.lbl"
```

For the standalone emulator check, close other FCEUX instances and run this command with Lua enabled. The Lua observer only reads memory. Linux headless hosts can prefix the command with `xvfb-run -a`.

```sh
d=build/play-kit/ArcFault-Vault
python check/standalone.py "$d.nes" "$d-Endurance.fm2" \
  build/check/vault/nestopia.csv build/vault-fceux.csv --run /path/to/fceux
```

Vault agreed with Nestopia on 39 fields for 20,103 consecutive refreshes starting at the first displayed page. Hangar uses a different assertion. See [standard](../evidence/flight/standard/standalone.json) and [Lights](../evidence/flight/lights/standalone.json) for the FCEUX endpoints and geometry checks. The [older FCEUX files](../evidence/lab/fceux/) also include the Vault run.

### Hangar

With `WAD` exported, run the emulator suite and the timing comparison. The two editions have separate build directories. In the Lights run the comparison also tests shadow placement and landing controls.

```sh
sh verify/check.sh
python verify/stair_byte.py build/sectors build/steps \
  build/tools/nestopia build/tools/fceumm build/tools/mesen
sh check/verify_hangar.sh
LIGHTS=1 sh verify/check.sh
LIGHTS=1 sh check/verify_hangar.sh
python check/hangar_bus.py build/sectors/Nesdoom.nes build/comparison/hangar build/bus > build/bus.json
python check/hangar_bus.py build/sectors-lit/Nesdoom.nes build/comparison-lit/hangar build/bus-lit > build/bus-lit.json
```

`verify/check.sh` also builds the PAL and diagnostic targets. Repeat the stair test with `build/sectors-pal`, `build/sectors-lit` and `build/sectors-lit-pal` as the first argument. Give each a separate output folder. In the modified test cartridges only the fifth stair's floor byte changes. At 16 and 24 units the player reaches it and lands a shot. At 32 units the step blocks movement and the shot misses. Never use one of these copies for a release timing run.

For the paired speed comparison, build [Renderer Lab at f51dc12](https://github.com/RobVanProd/Nesdoom/tree/f51dc12f7640d1e8504def317205bed6b7dfe66d) in another directory using the same IWAD. Pass both complete build directories including the symbol files. Each command reruns the four captures and adds cold, reverse-turn and continuous-input CPU comparisons.

```sh
sh check/verify_hangar.sh build/sectors /path/to/renderer-lab/build/sectors
LIGHTS=1 sh check/verify_hangar.sh build/sectors-lit /path/to/renderer-lab/build/sectors
```

[The comparison](../evidence/flight/lights/routes.json) contains the exact half-open windows. For the demo and sweep the measurement begins at refresh 93. It includes gaps starting on an active world page, through the next page, and excludes gaps starting on the map or end screen. The corridor window is [108, 2195). The overlook uses the interior of each turn, trimming 20 refreshes at either end. `verify/sector_verify.py` also reports rates in its own shorter test windows. Use one method consistently for paired comparisons.

The CPU tests compare the optimized sector renderer with the earlier one at 2,589 walk positions × 16 headings × 2 world variants. Actuator heights vary. One run starts cold and the other warms the caches with turn reversals. These compare tile numbers, attributes and selected sprite, HUD and interaction state. The [separate map checker](../verify/portal_check.c) covers 64,465 quantized walk samples × 256 headings using a host model of the open portals. It checks column coverage without executing a timed game loop.

## 3. Capture the picture

For the new stair, lamp and combat videos, run `sh check/film_hangar.sh` after `make sectors-lit`. See [the film recipe](FLIGHT.md#reproduce-the-demonstration) for the individual tests. The earlier Arc Fault and Hangar comparison follows below.

These commands use roughly 6 GiB of temporary space for RGB and signed 16-bit audio. A stem identifies its CSV, RGB and optional stereo 48 kHz PCM. For the two stills alone, run just the light and dark captures and `check/pair.py`. Video export needs FFmpeg with libx264 and the DejaVu and Liberation fonts at the Linux paths in `check/film.py`.

```sh
mkdir -p build/film
capture_nes() {
    build/tools/nestopia "$1" "$2" "build/film/$3.csv" \
      "build/film/$3.rgb" "build/film/$3.s16"
}
capture_nes build/arc/vault.nes check/inputs/arc/light.pad light
capture_nes build/arc/vault.nes check/inputs/arc/dark.pad dark
python check/pair.py build/film/dark.rgb build/film/light.rgb build/film build/stills
python check/shadow.py build/film/light build/film/dark build/shadow.mp4
capture_nes build/arc/vault.nes check/inputs/arc/lit30.pad full
capture_nes build/sectors/Nesdoom.nes check/inputs/demo.pad hangar
python check/gauges.py build/arc/vault.nes build/film/full.csv build/film/full.rgb
python check/film.py build/film/light build/film/full build/film/hangar build/field-test.mp4
```

The [portrait clip](../check/shadow.py) uses refreshes 120 through 751 of the lamp recording at normal speed, followed by three explicitly paused shots. The upper image shows the active 240×208 NES picture including the instruments. The lower magnifier labels the shadow highlight separately. In source rows 128 through 159 the script compares each lit frame to the same refresh of the dark control. It counts pixels whose RGB channel sum decreased. The two unlit control pictures agree everywhere. The 63 darkened pixels in refresh 224 reappear eight pixels to the right in refresh 226. These are [raw pixel counts](../evidence/lab/vault/shadow.json) before scaling or video compression.

The field test cuts between real-time excerpts. The left image is the complete 256×240 emulator output enlarged 3× with integer sampling. The right panel is added by the host. It uses the observed display state and the lamp schedule for that specific input. The [cut list](../check/film.py) gives source refreshes. Watch Vault's elevated sentry at 0:09, steps at 0:18, shutter at 0:25 and lift at 0:31. Hangar starts at 0:51. The guard is above the player at 1:09, the turn and descent begin at 1:15, the door at 1:24 and the lift at 1:31.

## 4. Verify on a real console

Use a known NTSC NES and a compatible MMC3 board or flash cart with normal IRQ behavior, 512 KiB program ROM, the correct graphics capacity, vertical mirroring and 8 KiB of volatile cartridge RAM. Use `python verify/cartridge.py build/arc/vault.nes --split` to inspect the board and export program and graphics images. The [Hangar checklist](BOARD.md) covers the 16 KiB graphics build. Vault needs **128 KiB**. Test the PAL Hangar image separately on PAL hardware.

1. Record console, region, board or flash cart revision, firmware and the exact ROM digest. Show power-on and controller input together. Keep the left and bottom borders in view.
2. Try an unscripted path. Turn away mid-fight, move the lamp, change direction on the lift, wait beneath a shutter and look back through the opening. Check HUD stability, sprite dropouts, sound and collision.
3. Record the display with native timing. For a numerical page-rate claim, capture CPU writes to `$2000`, `$C000` and the running count of `$2007` writes with a suitable analyzer. Use the format described in [registers.py](../verify/registers.py) and its `--instruments` option for Vault or Meter. A phone recording alone cannot distinguish every page flip from a scroll.

Until that bench test exists, describe these as emulator measurements of NES cartridges.
