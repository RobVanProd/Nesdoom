#!/bin/sh
# Film and audit Hangar Lights. Requires ~3.5 GiB free plus the built ROM.
set -eu
cd "$(dirname "$0")/.."
py=${PYTHON:-python3}
cart=${BUILD:-build}/sectors-lit
p="$cart/gallery"
out=${1:-"${BUILD:-build}/film-lights"}
front=${TOOLS:-build/tools}/nestopia
mkdir -p "$out"

# sector_capture compares against the no-video run from verify/check.sh.
# A fresh build may have only the ROM and generated tables.
if [ ! -s "$cart/demo-0.csv" ]; then
    "$front" "$cart/Nesdoom.nes" check/inputs/demo.pad "$cart/demo-0.csv" no
fi
# The main route includes the independent collision, eye height and pixel checks.
"$py" verify/sector_capture.py "$cart" "$front" "$p" --raw-only
cmp "$p/replay.pad" check/inputs/demo.pad
ln -f "$p/raw.rgb" "$p/demo.rgb"
ln -f "$p/sound.s16" "$p/demo.s16"
ln -f "$p/trace.csv" "$p/demo.csv"
ln -f "$p/capture.log" "$p/demo.log"
"$py" check/gallery.py "$cart/Nesdoom.nes" "$p" --frontend "$front" --keep > "$out/gallery.json"
"$py" check/flight.py "$p" "$out/Hangar-Lights-Phone.mp4"
"$py" check/flight.py "$p" "$out/Hangar-Lights-Two-Inputs.mp4" --pair

# Keep every callback at the fraction used by flight.py for 60.09881390 Hz.
ffmpeg -nostdin -y -v error -filter_threads 1 \
    -f rawvideo -framerate 597863/9948 -s 256x240 -pix_fmt rgb24 -i "$p/demo.rgb" \
    -f s16le -ac 2 -ar 48000 -i "$p/demo.s16" \
    -vf 'scale=768:720:flags=neighbor:out_color_matrix=bt709,setsar=1,format=yuv420p' \
    -c:v libx264 -threads 2 -preset veryfast -tune animation -crf 15 -profile:v high \
    -level:v 4.1 -maxrate 14M -bufsize 24M -g 120 -fps_mode passthrough \
    -colorspace bt709 -color_primaries bt709 -color_trc bt709 -video_track_timescale 597863 \
    -c:a aac -b:a 144k -movflags +faststart \
    -metadata title="NESDOOM • Hangar Lights • Full E1M1 route" \
    -metadata comment='NES MMC3, Nestopia NTSC emulator f7f5868. Uncut controller replay, 7727 refreshes.' \
    "$out/Hangar-Lights-Uncut.mp4"
"$py" check/flight_check.py "$p" "$out" > "$out/films.json"
cat "$out/films.json"
