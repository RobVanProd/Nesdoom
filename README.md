# Nesdoom: compression-only checkpoint (enabling texture work)

Native mapper5 1MiB PRG, 8KiB CHR RAM, same V6 authored scene geometry, physics, assets and game mechanics. No external renderer, coprocessor, new RAM, IRQ or prerecorded frames.

Global exact four-angle-state blocks share angular geometry. 384 expensive cells selected entirely by geometry/visible enemy/neighbour complexity (not controller route) retain V6's direct regional lookup. Others use a lazy, generation-stamped per-cell angular cache. The compressed block stores 4 exact state IDs (8 ROM bytes); each newly viewed window block is decoded only once while the cell remains current. The old display staging space is reclaimed for cache during play. This fits in 98 of 112 data banks, leaving 14×8KiB = 112 KiB free for richer strip dictionary and texture work.

Both independent cores completed full and stress routes with zero missed hardware NMIs (Nestopia 4176/5464; FCEUmm 4175/5463). Exact masked wall/scenery hashes on every matched playable ordinary-tour frame versus V6. No pose/target/visibility/outcome changes. All 4,183 complete OAM buffers plus firing state records exactly matched. Full-frame equality is **not** claimed: 1,709 playable callbacks differ in full pixel hash. Six actual sampled raster comparisons put five differences (28–45 pixels) in one weapon sprite tile (x120–127/y135–142) and one title transition difference (36 pixels) in a lower-border scanline. Actual cause not isolated. The scene and saved actor state are verified, not unconditional pixel parity.

Build with Python3+Pillow+numpy, C++ compiler, GNU Make and cc65, from owner original WAD:

    make WAD=/path/to/DOOM1.WAD
    sha256sum build/Nesdoom-compressed.nes

Expected iNES SHA256 b3a7b72a33bb0bae1682c9e1596d947eac1ae96d6d7d5671060df0ae2aefb2de. This is an enabling checkpoint, not a visual quality claim. All source-only; supplied content, derived ROM/art, music and footage excluded.
