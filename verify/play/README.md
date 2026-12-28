# A local player for the NTSC cartridge

The same playable ROM boots in [Nestopia](https://github.com/libretro/nestopia/tree/f7f5868259ded630f4d6a6cb5837d11425b37864), compiled to WebAssembly. The optional player runs entirely on your device after loading the page. It has no video files, save states or network service. Its five modes only change which controller inputs go into the emulator.

## Check the files first

You can inspect the two recordings without a ROM, emulator or third-party Python packages. From the repository root run

```sh
python3 verify/play/inputs.py replays/Door-closed-NTSC.fm2 replays/Door-open-NTSC.fm2
```

Expect 1,661 samples and the single difference `Input 1155   ........ -> ......B.   XOR 0x40`. [inputs.py](inputs.py) accepts only this project's text FM2 headers and controller records. It ignores the unique movie identifiers when comparing buttons. This check establishes the input difference. Booting the ROM establishes the outcome.

## Run it

Build the [game and test tools](../../docs/VERIFY.md#tools) with your copy of the shareware WAD. The browser build also needs the [Emscripten SDK](https://emscripten.org/docs/getting_started/downloads.html) on PATH. Use Emscripten 4.0.22 for the tested version. From the repository root run

```sh
sh verify/play/build.sh
python3 verify/play/pack.py build/sectors/Nesdoom.nes build/play/Player.html
```

Open Player.html in a recent browser with WebAssembly enabled. Choose the matching NTSC NES file. The page never uploads the file. On secure origins it also checks the entire file's SHA-256. To make a private, single-file copy add `--include-rom` when packing. Keep the resulting page with your game data. The build script uses the archive of Nestopia from `build/play/Nestopia-f7f5868.tar.gz` if supplied, otherwise it prepares the archive from the pinned test checkout. The archive and build directory are separate from native emulator object files.

| Mode | What happens |
| --- | --- |
| Free play | Boot through 92 idle refreshes. Press Start and play normally. |
| Door test | Fast-forward silently through the first 1,154 inputs from power-on. Choose B or idle for the next sample, then let the same 506 remaining inputs play. Run again for the other outcome. |
| Pick view | Choose the step, facing and vertical look. Generate the walk before boot, check the settled camera and take over. |
| Corridor | Follow the approach to the first door, computer room and toxic pool. |
| Heights | Walk up and down the stairs, pass enemies at different heights, operate the door and lift, and reach the exit. |

Use the on-screen controller or the arrow keys. **Enter** is Start, **Z** is B, **X** is A and **Shift** is Select. Hold Shift with up or down to look. Tap Z with no directional input to use a door. Hold Z to run. P pauses the emulator. Sound starts muted. Select a direction during a recording or choose **Take control** to keep playing from there. Choosing another mode resets the console. The URL fragments `#door`, `#stairs`, `#corridor` and `#tour` select a mode on load.

**Save inputs** exports your run as a new FM2. The title, approach and any live play are included. Load the same cartridge in FCEUX 2.6.5 with New PPU and choose File → Movie → Play Movie. Compare two saved runs with the command above, substituting their filenames. If you take over and turn, your recording continues on that heading.

## Pick a view after building the game

Try **step 7, facing 0, look −3**. Choose **Go there** to run quickly or **Watch walk** to watch every movement at normal speed. Experiment with a new combination, including directions between the compass points. Step 0 is the bottom and step 7 is the landing. Facing goes clockwise from east at 0 to south at 64, west at 128 and north at 192. Look ranges from −10 down to +10 up. Enter an exact number alongside any slider.

The browser starts the cartridge from power-on for each walk. It supplies Start, walks north, turns west, moves to the chosen step, turns to the requested heading and uses Select with the D-pad to tilt. It leaves the controller steady for 42 polls to let the displayed picture catch up. **Take control** resumes at that position. Release Select and the view levels out.

The check reads X, Y, sector, eye height, facing and look from the visible page. It also checks the cartridge error flags. To verify the run independently, save the inputs at **Walk paused**. [Regenerate the walk in Python](../../docs/VERIFY.md#choose-a-stair-and-a-heading) and compare the controller bytes. The following tests used eight different choices, one on each tread including the starting floor. They sample the available settings.

## What the browser does

[host.c](host.c) is a libretro frontend. It passes each controller byte through the ordinary port 1 callback and calls `retro_run()` once per sample. Its memory reads supply the labels outside the picture, including the **first door's** opening in map units. [player.js](player.js) presents a complete 256 × 240 image from the emulator and queues its stereo samples. Fast-forward batches refreshes and skips intermediate presentations. Standard playback targets the core's NTSC rate. Slow devices, browser scheduling and audio buffering can affect presentation. A browser's display rate does not measure the speed of the cartridge renderer.

The [measurements](../../evidence/mmc3/ntsc/browser.json) compare the WebAssembly build with native Nestopia on the two door runs and the corridor route. All 5,576 RGB frames and the raw stereo sample streams matched exactly on the tested machine. Ten memory fields were compared at every refresh. This tests the emulator build before browser scaling and audio resampling. For separate console and core checks see [verification](../../docs/VERIFY.md).

To repeat, first generate the raw captures in [Controller-only excerpts](../../docs/VIDEO.md#controller-only-excerpts), then run the following with Node.js.

```sh
node verify/play/test.cjs build/play build/sectors/Nesdoom.nes build/sectors/choice build/corridor
cat build/play/browser.json
```

To extract one of your saved recordings and replay it in the native harness, use a fresh output name.

```sh
python3 verify/play/inputs.py my-run.fm2 --pad build/my-run.pad
build/tools/nestopia build/sectors/Nesdoom.nes build/my-run.pad build/my-run.csv no
```

For an optional UI test, pack a second file named `build/play/Play.html` with `--include-rom` and build the PAL game as well. With Playwright for Node and its Chromium installed, run `node verify/play/ui.cjs`. Set CHROMIUM to use a local Chromium executable. This uses an ephemeral loopback server for the two generated HTML files. It checks keyboard and touch input, the choice on both sides, the exported button sequences, the eight stair walks, a normal-speed repeat of the last walk, playback takeover and rejection of the PAL file. Screenshots and sample FM2 files stay in `build/play`.

Nestopia JG and this optional frontend are available under [GPL version 2 or later](https://github.com/libretro/nestopia/blob/f7f5868259ded630f4d6a6cb5837d11425b37864/COPYING). Nestopia credits Martin Freij, the Nestopia UE contributors and Rupert Carmichael. The nes_ntsc library is by Shay Green, LGPL version 2.1 or later. These licenses apply to the emulator components. The game and the source WAD have separate terms.
