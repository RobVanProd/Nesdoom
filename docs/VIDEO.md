# What the recording shows

This page covers the [earlier compact HUD release](../COMPACT-HUD.md). See [the current recording and reproduction notes](TESTING.md#3-capture-the-picture) for the two-cartridge field test.

The main recording starts at power-on and runs through the exit in 7,727 NTSC refreshes. Nestopia 2.0.0 (libretro revision f7f5868) supplies both the 256 × 240 picture and 48 kHz stereo audio. The tested image is the ordinary playable mapper 4 ROM, SHA-256 beginning `a69c56534ea8`. The [cartridge settings](BOARD.md) appear in the introduction.

The video on the left is a 4× nearest-neighbor enlargement of the emulator output. The game window includes the weapon, action cue, counters, automap and text. The panel on the right and the border labels are **added when preparing the recording**. The console does not draw those diagrams. No other renderer adds content to the game window. The sound is the ROM's own APU output.

## One-minute demonstration

The [one-minute cut](../verify/minute.py) combines uninterrupted stretches of three controller tests into a 1080 × 1350 portrait video. It runs at normal speed. The introduction and end come from different points in the level. The 16.9 views/s at the end is the active average of the complete height route. The underlying captures use a single NTSC ROM. The strip at the bottom shows elapsed edit time.

| Time | Footage | What to compare |
| --- | --- | --- |
| 0:00–0:04 | Corridor, from refresh 1,718 | CPU, RAM, cartridge and emulator configuration |
| 0:04–0:18.5 | Two power-on door runs, from refresh 789 | Watch input 1,155 at about 0:10. Both fire at about 0:14. The door gap, collision count and kills differ. |
| 0:18.5–0:45 | Main run, from refresh 501 | Seven steps, guards above and below, the upper landing, downward look and descent |
| 0:45–0:55.5 | Main run, from refresh 5,478 | Trigger, board and ride the lift. Watch the guard as the eye moves from −8 to +144. |
| 0:55.5–1:00 | Main run, from refresh 7,447 | Use the exit and check the result |

The editor selects one real emulator refresh at the center of each 30 Hz output interval. Both door windows are synchronized by refresh, with the audio from the right. Native APU samples have 16 ms fades at the cuts. The captions, statistics and timeline sit outside the original game windows. The [validation log](../evidence/mmc3/ntsc/Nesdoom-60s.json) covers all 1,800 frames, including both windows for the 435 split-screen frames. The recording illustrates the experiment. The source and free-play test are the way to check how the game works.

## Scene guide

Times are approximate, in minutes and seconds. The two columns show the same actions. The short edit omits travel between demonstrations.

| Highlights | Continuous | Watch for |
| --- | --- | --- |
| 0:00 | 0:00 | Emulator name, region, CPU, RAM, PPU and MMC3 configuration, then Start |
| 0:06 | 0:08 | Approach the staircase and climb the first three steps |
| 0:12 | 0:14 | Guards on the low floor at −8 while the player is at +40 |
| 0:18 | 0:20 | Two enemies at +104 while the player is at +72 |
| 0:20 | 0:22 | Reach the landing, then take the armor another 24 units up |
| 0:28 | 0:30 | Turn back down the stairs. The eye stays at +144 while the horizon shifts |
| 0:29 | 0:32 | Descend the same seven steps, returning to −8 with eye at +32 |
| 0:33 | 0:49 | Face the first door. B raises the striped panel. Walk through the opening |
| 0:38 | 1:30 | The hidden wall lowers and exposes a passage |
| 0:42 | 1:34 | Trigger the lift, back onto it and face the guard |
| 0:47 | 1:39 | Ride from −48 to +104, then step off into the raised passage |
| 0:51 | 1:48 | Look down over the ledge, walk off and fall to the lower floor |
| 0:55 | 2:04 | Use the exit switch. The run ends with 19 kills and four open doors |

The highlights take six half-open ranges of source refreshes. They are `[0,364)`, `[493,2100)`, `[2962,3268)`, `[5400,6160)`, `[6470,6740)` and `[7440,7727)`. The climb, combat, turn and descent are one continuous shot. The lift approach and ride are another. To go from 60.0988 to 60 Hz the edit drops six repeated pictures, each close to an ideal resampling point. Refreshes 302, 1041, 1650, 3119, 5856 and 7502 each matched the preceding refresh in all pixels, controller state and page counter. A pan can change a picture even when its page number is the same. It uses 16 ms audio fades at joins. There is no motion interpolation or speed-up.

## The fixed viewpoint test

The most useful comparison is near the end of the lift ride. [views.csv](../evidence/mmc3/ntsc/views.csv) contains one row per displayed page. Here are three of them.

| Refresh | X | Y | Heading | Tilt | Lift | Feet | Eye |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5927 | 34700 | 14540 | 128 | −3 | −48 | −48 | −8 |
| 5949 | 34700 | 14540 | 128 | −3 | 0 | 0 | +40 |
| 6000 | 34700 | 14540 | 128 | −3 | +104 | +104 | +144 |

[sector_capture.py](../verify/sector_capture.py) measures features in the original pixels before adding any labels. The first green row of the stationary soldier opposite the lift moves from row 73 to row 141 as the lift goes from −48 to +80. The lip then hides him. During the first door opening the lowest stripe moves from row 159 to 55 while the player stands still. A separate [movement test](VERIFY.md#controller-tests) pushes through the doorway before the animation finishes.

A second route runs continuously for 10,359 refreshes and clears all 29 enemies. It includes a different combat path. Its [capture log](../evidence/mmc3/ntsc/full-capture.json) is separate from the main recording.

## What the rates measure

The frame rate of the MP4 is a delivery setting. A new **view** is a completed projection and page flip. A **picture change** means the original RGB playfield changed between successive emulator refreshes. Some projections reproduce the same pixels. A horizontal pan can change the display on an unchanged page. These counts overlap.

The main capture has 2,210 page flips from power-on to the exit. Its [log](../evidence/mmc3/ntsc/capture.json) measures 2,067 active gameplay views across 7,338 refresh intervals. For this part of the run, there were 3,278 playfield changes, 1,553 of them on a page that stayed current. That gives 16.929 completed views/s and 26.847 picture changes/s at the source refresh rate. Neither metric is a guaranteed minimum.

## Rebuild the films

Use the [tested toolchain and controller replays](VERIFY.md#tools) first. The steps below assume a default build directory, the active Python environment and Nestopia as the first core. For the overlays install DejaVu Sans Mono, Liberation Sans and Nimbus Sans Narrow, including their bold styles. The Linux font packages are typically `fonts-dejavu-core`, `fonts-liberation2` and `fonts-urw-base35`. FFmpeg and ffprobe need H.264 and AAC support. Allow about 5 GB for both main raw captures, the short edit, logs and encodes, plus 2 GB for the optional comparisons.

```sh
python -m pip install -r verify/requirements.txt
python verify/sector_capture.py build/sectors build/tools/nestopia build/video
python verify/sector_capture.py build/sectors build/tools/nestopia build/long --full
python verify/sector_film.py build/sectors build/video --short
python verify/sector_film.py build/sectors build/video
python verify/height_profile.py build/video build/views.csv build/heights.svg
cmp build/views.csv evidence/mmc3/ntsc/views.csv
cmp build/heights.svg docs/heights.svg
```

For a quick preview of individual frames use `python verify/sector_film.py build/sectors build/video --short --preview 37 845 1855 1995 3110 5950`. To re-audit existing raw frames pass `--reuse` to the capture command. The recorder compares its entire input and state trace with the clean test and checks every displayed position against the cartridge's cell lookup.

The panel uses the RAM record for the **visible** page. It avoids combining an earlier picture with a newer camera. Button lights use the current input sample. Brief action labels stay visible for several more samples so a one-poll button press can be read. The rate in the corner counts page changes, including repeated views.

## Controller-only excerpts

Run the [one-button experiment](VERIFY.md#one-button-experiment) with video capture enabled. The left and right windows are separate power-on runs of the same ordinary NTSC ROM. Only port 1 differs at input 1,155. The video starts at zero-based refresh 733, so the changed button is visible about seven seconds in. The right window supplies the sound. The extra text and timeline are outside the two original 256 × 240 images.

```sh
python verify/one_button.py build/sectors/Nesdoom.nes build/sectors/choice \
  build/tools/nestopia build/tools/fceumm build/tools/mesen --video
python verify/button_film.py build/sectors/choice build/One-button.mp4
```

The [one-byte experiment](VERIFY.md#change-one-floor-byte) is a separate 15-second film. Its left window uses the original game. The middle and right windows each use a test copy with a change to the same floor byte. All 901 controller samples match from power-on, including one shot on input 657 at about 10.9 seconds. The sound comes from the original. Each of the 450 output frames selects the center refresh of a 30 Hz sample interval. The still uses input 565. After the floor experiment with `--video`, run

```sh
python verify/stair_film.py build/stair-byte build/One-byte.mp4
```

[Corridor](../verify/corridor.py) plans a route before boot, then sends 2,254 controller samples to the emulators. The first core also captures RGB and stereo audio. One continuous excerpt covers refreshes `[108,2195)`, from the foyer through the computer room to the waste pool. The final shot is at a ledge 120 units above the player. The NTSC [capture report](../evidence/mmc3/ntsc/Corridor.json) lists 584 new views and 1,322 changes to playfield pixels, including 778 panning changes. The two H.264 files share the same route and audio. The 30 Hz version samples real refreshes for mobile playback.

```sh
python verify/corridor.py build/sectors build/corridor \
  build/tools/nestopia build/tools/fceumm build/tools/mesen
cmp build/corridor/Corridor.fm2 replays/Corridor-NTSC.fm2
```

To recreate the one-minute demonstration, first capture the main route, both door outcomes with `--video`, and the corridor as above. The script uses the raw files, so it does not re-encode a previous MP4. It compares the recovered game pixels to each corresponding refresh and checks the soundtrack. To verify an existing encode, append `--check-only`.

```sh
python verify/minute.py build/video build/sectors/choice build/corridor build/Nesdoom-60s.mp4
```

For the side-by-side comparison, build the [earlier fidelity build](https://github.com/Robvanprod/nesdoom/tree/c51b1963cb24932466ca7585f9ed4706ebdc2dda) separately using the same WAD. This example assumes an absolute WAD path and an available copy of that commit. Both sides use the same power-on controller samples and are aligned by refresh. Their cameras can be a few polls apart because they finish rendering at different times. The sound comes from the right.

```sh
mkdir -p build/original
git archive c51b1963cb24932466ca7585f9ed4706ebdc2dda | tar -x -C build/original
make -C build/original WAD="$WAD"
python verify/compare_views.py build/original/build/Nesdoom.nes build/tools/nestopia build/corridor
```

## Check the delivery files

```sh
python verify/sector_delivery.py build/video build/video/Nesdoom-heights.mp4 --short
python verify/sector_delivery.py build/video build/video/Nesdoom-explained.mp4
python verify/sector_delivery.py build/video build/video/Hangar-uncut.mp4
python verify/sector_delivery.py build/long build/long/Hangar-29.mp4
```

The check decodes every frame, crops the game window, averages each 4 × 4 block and compares the recovered RGB with that refresh's source. It checks duration, frame count, sampling and audio correlation. Compression changes color values. Exact compressed bytes can vary with fonts, codecs, CPU and FFmpeg version. The release reports include the encoded SHA-256 and the comparison measurements. The excerpt scripts check their own outputs automatically. The two-window tests recover both 2× images at each sample. The solo corridor checks cover both 3× and 4× video plus the audio.

| Recording | Size | Duration | Frames compared | Report |
| --- | --- | ---: | ---: | --- |
| One minute | 1080 × 1350 | 60.000 s | 1,800 frames, 2,235 windows | [Nesdoom-60s](../evidence/mmc3/ntsc/Nesdoom-60s.json) |
| One button, two runs | 1152 × 864 | 15.433 s | 463 per side | [One-button](../evidence/mmc3/ntsc/One-button-film.json) |
| One byte, three runs | 1728 × 972 | 15.000 s | 450 per window | [One-byte](../evidence/mmc3/ntsc/One-byte.json) |
| Corridor, mobile | 768 × 720 | 34.733 s | 1,042 | [Corridor-take](../evidence/mmc3/ntsc/Corridor-take.json) |
| Corridor, every refresh | 1024 × 960 | 34.726 s | 2,087 | [Corridor-full](../evidence/mmc3/ntsc/Corridor-full.json) |
| Same input, two versions | 1152 × 864 | 34.733 s | 1,042 per side | [Before-and-after](../evidence/mmc3/ntsc/Before-and-after.json) |
| Highlights | 1920 × 1080 | 59.800 s | 3,588 | [Nesdoom-heights](../evidence/mmc3/ntsc/Nesdoom-heights.json) |
| Continuous with diagrams | 1920 × 1080 | 128.572 s | 7,727 | [Nesdoom-explained](../evidence/mmc3/ntsc/Nesdoom-explained.json) |
| Continuous NES image | 1024 × 960 | 128.572 s | 7,727 | [Hangar-uncut](../evidence/mmc3/ntsc/Hangar-uncut.json) |
| All enemies, continuous NES image | 1024 × 960 | 172.366 s | 10,359 | [Hangar-29](../evidence/mmc3/ntsc/Hangar-29.json) |

For older mobile players, this converts the highlights to a smaller AVC Constrained Baseline file. Keep the 60 fps master for posting.

```sh
ffmpeg -i build/video/Nesdoom-heights.mp4 \
  -vf 'fps=30,scale=960:540:flags=area,setsar=1' -pix_fmt yuv420p \
  -c:v libx264 -profile:v baseline -level:v 3.1 -preset fast -crf 22 \
  -maxrate 2000k -bufsize 4000k -g 60 -bf 0 -threads 2 \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
  -c:a aac -ac 2 -b:a 112k -ar 44100 -movflags +faststart -map_metadata -1 build/video/watch.mp4
ffmpeg -v error -xerror -i build/video/watch.mp4 -f null -
```

## Read the log

`frame` is the zero-based video callback index. `seconds` is time since power-on and `pub` is the ROM's completed page count. `show_mode` is 1 during play, 2 at the exit and 3 after death. `show_map` marks a pause. See [coordinates](ENGINE.md#from-the-wad-to-a-cartridge) for X, Y and heading. Tilt is in eight-pixel increments. Heights are signed WAD units.

`door_1` through `door_4` are absolute ceiling heights. Subtract the corresponding floor to get the opening. `secret` and `lift` are moving floors. Lift stages 0 through 3 mean idle, descending, waiting and rising. Actor IDs 0–28 are live enemies. Other slots can contain props, supplies or a falling animation. ID 255 is empty and has no Z value. `scroll_x` records the horizontal PPU offset at the flip. The detailed raw traces also contain intermediate offsets between flips. `full_hash` fingerprints the unscaled game pixels for that refresh.
