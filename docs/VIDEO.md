# What the recording shows

The main recording starts at power-on and runs through the exit in 7,727 NTSC refreshes. Nestopia 2.0.0 (libretro revision f7f5868) supplies both the 256 × 240 picture and 48 kHz stereo audio. The tested image is the ordinary playable mapper 4 ROM, SHA-256 beginning `31e7502f6a57`. The [cartridge settings](BOARD.md) appear in the introduction.

The video on the left is a 4× nearest-neighbor enlargement of the emulator output. The game window includes the weapon, face, counters, automap and text. The panel on the right and the border labels are **added when preparing the recording**. The console does not draw those diagrams. No other renderer adds content to the game window. The sound is the ROM's own APU output.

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

The highlights take six half-open ranges of source refreshes. They are `[0,364)`, `[493,2100)`, `[2962,3268)`, `[5400,6160)`, `[6470,6740)` and `[7440,7727)`. The climb, combat, turn and descent are one continuous shot. The lift approach and ride are another. The short version selects the center sample of each 1/60-second interval, dropping repeated game pictures to go from 60.0988 to 60 Hz. It uses 16 ms audio fades at joins. There is no motion interpolation or speed-up.

## The fixed viewpoint test

The most useful comparison is near the end of the lift ride. [views.csv](../evidence/mmc3/ntsc/views.csv) contains one row per displayed page. Here are three of them.

| Refresh | X | Y | Heading | Tilt | Lift | Feet | Eye |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5927 | 34700 | 14540 | 128 | −3 | −48 | −48 | −8 |
| 5949 | 34700 | 14540 | 128 | −3 | 0 | 0 | +40 |
| 6000 | 34700 | 14540 | 128 | −3 | +104 | +104 | +144 |

[sector_capture.py](../verify/sector_capture.py) measures features in the original pixels before adding any labels. The first red row of the stationary soldier opposite the lift moves from row 68 to row 116 as the lift goes from −48 to +40. The lip then hides him. During the first door opening the lowest stripe moves from row 158 to 54 while the player stands still. A separate [movement test](VERIFY.md#controller-tests) pushes through the doorway before the animation finishes.

A second route runs continuously for 10,359 refreshes and clears all 29 enemies. It includes a different combat path. Its [capture log](../evidence/mmc3/ntsc/full-capture.json) is separate from the main recording.

## Rebuild the films

Use the [tested toolchain and controller replays](VERIFY.md#tools) first. The steps below assume a default build directory, the active Python environment and Nestopia as the first core. For the overlays install DejaVu Sans Mono, Liberation Sans and Nimbus Sans Narrow, including their bold styles. The Linux font packages are typically `fonts-dejavu-core`, `fonts-liberation2` and `fonts-urw-base35`. FFmpeg and ffprobe need H.264 and AAC support. Allow about 5 GB for both raw captures, the short edit, logs and encodes.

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

## Check the delivery files

```sh
python verify/sector_delivery.py build/video build/video/Nesdoom-heights.mp4 --short
python verify/sector_delivery.py build/video build/video/Nesdoom-explained.mp4
python verify/sector_delivery.py build/video build/video/Hangar-uncut.mp4
python verify/sector_delivery.py build/long build/long/Hangar-29.mp4
```

The check decodes every frame, crops the game window, averages each 4 × 4 block and compares the recovered RGB with that refresh's source. It checks duration, frame count, sampling and audio correlation. Compression changes color values. Exact compressed bytes can vary with fonts, codecs, CPU and FFmpeg version. The release reports include the encoded SHA-256 and the comparison measurements.

| Recording | Size | Duration | Frames compared | Report |
| --- | --- | ---: | ---: | --- |
| Highlights | 1920 × 1080 | 59.800 s | 3,588 | [Nesdoom-heights](../evidence/mmc3/ntsc/Nesdoom-heights.json) |
| Continuous with diagrams | 1920 × 1080 | 128.572 s | 7,727 | [Nesdoom-explained](../evidence/mmc3/ntsc/Nesdoom-explained.json) |
| Continuous NES image | 1024 × 960 | 128.572 s | 7,727 | [Hangar-uncut](../evidence/mmc3/ntsc/Hangar-uncut.json) |
| All enemies, continuous NES image | 1024 × 960 | 172.366 s | 10,359 | [Hangar-29](../evidence/mmc3/ntsc/Hangar-29.json) |

For older mobile players, this converts the highlights to a smaller AVC Constrained Baseline file. Keep the 60 fps master for posting.

```sh
ffmpeg -i build/video/Nesdoom-heights.mp4 \
  -vf 'fps=30,scale=960:540:flags=area,setsar=1' -pix_fmt yuv420p \
  -c:v libx264 -profile:v baseline -level:v 3.1 -preset fast -crf 24 \
  -maxrate 1400k -bufsize 2800k -g 60 -bf 0 -threads 3 \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
  -c:a aac -ac 2 -b:a 96k -ar 44100 -movflags +faststart -map_metadata -1 build/video/watch.mp4
ffmpeg -v error -xerror -i build/video/watch.mp4 -f null -
```

## Read the log

`frame` is the zero-based video callback index. `seconds` is time since power-on and `pub` is the ROM's completed page count. `show_mode` is 1 during play, 2 at the exit and 3 after death. `show_map` marks a pause. See [coordinates](ENGINE.md#from-the-wad-to-a-cartridge) for X, Y and heading. Tilt is in eight-pixel increments. Heights are signed WAD units.

`door_1` through `door_4` are absolute ceiling heights. Subtract the corresponding floor to get the opening. `secret` and `lift` are moving floors. Lift stages 0 through 3 mean idle, descending, waiting and rising. Actor IDs 0–28 are live enemies. Other slots can contain props, supplies or a falling animation. ID 255 is empty and has no Z value. `full_hash` fingerprints the unscaled game pixels for that refresh.
