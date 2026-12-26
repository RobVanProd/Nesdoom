# Reproduce with authentic emulators

Build Nestopia UE at d071ee07c39b5501bb7de5122beae05e11649fc6 and FCEUmm at b931a1e327064cd62df9f46ef9263172b8f58ef5.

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
    python verify/waypoints.py build --tour
    : > build/unused.pad
    build/nestopia-check build/Nesdoom-v5-color-patterns.nes build/unused.pad build/tour.csv no build/way.txt build/tour.pad
    build/nestopia-check build/Nesdoom-v5-color-patterns.nes build/tour.pad build/replay.csv no
    cmp build/tour.csv build/replay.csv
    build/fceumm-check build/Nesdoom-v5-color-patterns.nes build/unused.pad build/fce.csv no build/way.txt build/fce.pad

The optional waypoint pilot reads current position/orientation and emits normal controller bytes; it cannot write emulated memory or change the game. A waypoint line -1 256 inserts a full turn. Both cores separately consume the same waypoint plan because initial/alignment differences can alter the interpretation of a pad movie. Within one core fixed input replays reproduce exactly.

Record actual pixels without the pilot:

    build/nestopia-check build/Nesdoom-v5-color-patterns.nes build/tour.pad build/video.csv - | ffmpeg -f rawvideo -pix_fmt rgb24 -s 256x240 -framerate 60098814/1000000 -i - -an -vf scale=768:720:flags=neighbor -c:v libx264 -crf 19 -pix_fmt yuv420p -movflags +faststart tour.mp4

Source collision proof: supply original V1 trace and owner WAD.

    python verify/geometry_check.py /path/to/DOOM1.WAD build/layout.json build/tour.csv /path/to/v1-tour.csv build/geometry-evidence

Scenery hash excludes x96–159 below y94 (the entire gun/crosshair area) and HUD; wall hash excludes lower animated floor and gun, distinguishing wall motion from live world-space floor texture. Compare actual counters and pixel hashes, not MP4 timestamps as new gameplay pictures. One emulator callback may sample counters either side of a deferred VBlank commit, so compare complete interval totals and actual NMI/publication ordering.

Use optional Nestopia cycle observer patch only on a separately built profiling core, with CYCLES=1. RAM $004A phases: 1 logic entry, 2 render start, 7 spatial/gate completion, 8 strip dirty update, 9 floor completion, 3 colors, 4 sprites, 5 publish start, 6 upload complete, 10 deferred restore complete. No observer in acceptance/movie cores.

Stress panel: append five `-1 256` full-rotation markers at intermediate waypoints, as in the supplied controller archive. Compare hardware NMI, simulation and publication totals.

### Source geometry category comparison
Build headless-raydump.c instead of headless.c, same unmodified Nestopia library. Set RAYDUMP=trace-rays.bin while replaying a pad stream for each version. source_view.py uses only the supplied WAD, and compare_source_geometry.py matches actual trace poses, reads actual ROM strip bytes and read-only RAM palette data, and calculates wall/floor/ceiling categories. Its software reference is not emulator/gameplay footage. Requires numpy and Pillow for this additional validation.
