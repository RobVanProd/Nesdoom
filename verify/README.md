# Reproduce V2 verification

Build [Nestopia UE](https://github.com/libretro/nestopia) at d071ee07c39b5501bb7de5122beae05e11649fc6 and [FCEUmm](https://github.com/libretro/libretro-fceumm) at b931a1e327064cd62df9f46ef9263172b8f58ef5. No changes to the cores are needed. On Linux:

```sh
mkdir -p deps
git clone https://github.com/libretro/nestopia deps/nestopia
git -C deps/nestopia checkout d071ee07c39b5501bb7de5122beae05e11649fc6
make -C deps/nestopia/libretro -j4
git clone https://github.com/libretro/libretro-fceumm deps/fceumm
git -C deps/fceumm checkout b931a1e327064cd62df9f46ef9263172b8f58ef5
make -C deps/fceumm -j4
make WAD=/path/to/DOOM1.WAD
INC=deps/nestopia/libretro/libretro-common/include
cc -O2 -I"$INC" verify/headless.c "$PWD/deps/nestopia/libretro/nestopia_libretro.so" -o build/nestopia-check
cc -O2 -I"$INC" verify/headless.c "$PWD/deps/fceumm/fceumm_libretro.so" -o build/fceumm-check
python verify/validate_quality.py build build/nestopia-check build/fceumm-check
```

The script writes fresh trace CSVs and controller pad movies. A byte stream recorded in one emulator may have a different Start/cadence alignment in another. The two-core comparison therefore drives each core separately through the same waypoint plan and compares the resulting game state. Within the first core, a repeated fixed pad input must reproduce every output/hash row.

For the geometric proof, supply the original V1 trace (generated from its separately preserved source, normal controller replay) and your own WAD.

```sh
python verify/geometry_check.py /path/to/DOOM1.WAD build/layout.json build/tour.csv /path/to/v1-tour.csv build/geometry-evidence
```

The check intersects strict line crossings between successive measured player positions against the original map's solid/impassable lines. The trajectory diagram is a diagnostic rendering from original WAD vectors plus actual observed positions; it is NOT an emulator screenshot. The original geometry and raw map are not distributed in source.

The matched view shown in the accompanying private proof was taken from actual emulator frame 200 of a fresh boot with Start held for eight display frames, while stationary at the exact same WAD spawn (1056,-3616), facing north in both ROMs. It is not a host redraw.

Generate a separate direct-route uncut recording, whose input and trace can be replayed:

```sh
python verify/waypoints.py build
: > build/unused.pad
build/nestopia-check build/Nesdoom-v2-quality.nes build/unused.pad build/direct.csv - build/way.txt build/direct.pad | \
 ffmpeg -f rawvideo -pix_fmt rgb24 -s 256x240 -framerate 60098814/1000000 -i - \
 -vf scale=768:720:flags=neighbor -an -c:v libx264 -crf 19 -pix_fmt yuv420p -movflags +faststart direct.mp4
```

The optional `nestopia-cycle-observer.patch` (never used in the acceptance cores) logs the ROM's phase markers at $004A without changing emulated behavior. On the quality build, a logic frame may span multiple hardware frames; simply subtracting marker timestamps modulo one frame is not a valid total-duration benchmark. Count actual publication intervals in the native trace.
