# Nesdoom V3 — native geometric tile-strip impostors

A different renderer architecture, following the lesson of hardware tile games: select reusable geometry-conditioned strips and stream changed tiles, rather than raycasting every grid crossing at runtime. This cartridge is a playable reduced adaptation of DOOM E1M1 built from the owner's supplied shareware WAD, not the original DOS engine.

**Qualification:** on the recorded full Nestopia NTSC tour, 4,175 hardware NMIs, 4,175 game ticks, 4,175 scene publications and no missed upload. Two independent cores cleared the level with identical final state. The FCEUmm tour and extended 360-degree stress tour each missed one update. This is a route-qualified 60.10 Hz result on the first core, not an unconditional full-game 60 FPS claim.

**Tradeoff:** visibility uses the centre of the current 32-world-unit cell. The 256 possible camera headings remain independent, physics/controls remain fine fixed-point, and door state and world-space floor texture respond live. Wall motion occurs in discrete spatial steps. This does not produce an exact image at arbitrary physical origins. Rates of scene publication and rates of unique wall pictures are deliberately distinguished.

## Architecture

- **Hardware:** standard mapper 5 (MMC5) mapping 1 MiB PRG ROM and 8 KiB CHR RAM. Stock NTSC 2A03, normal NES PPU, 2 KiB internal CPU RAM; no accelerator, external frames, extra CPU, MMC5 multiplication, expansion audio, ExRAM, extended attribute mode or mapper IRQ timing assist. Only normal PRG/CHR and nametable banking is used. A 1 MiB mapper-5 cartridge is not an NROM cart or Mario 3's MMC3 board. Physical-console execution remains untested.
- V2 conservative 32-unit geometry/collision is preserved: fine occupancy derived from supplied E1M1 BSP/source walls, player clearance box, step/headroom checks and door states. On the full route, 1,830 moving segments cross zero original solid/impassable linedefs; measured clearance ≥13.75 source units.
- Precompute directional *geometry* at the 3,146 traversable render-cell centres. Each row has 256 live angle entries; the 32 on-screen columns sample that spatial lookup using current yaw. Data describes nearest wall span, source-derived material, first raised ledge and occluding gate candidates in front-to-back order. No entry contains a screen image, gameplay action, time or frame sequence. Arbitrary yaw, forward/back movement, alternate route, gate use, restart and enemy state select different combinations.
- 73 regional dictionaries share 256-entry local vocabularies of exact appearance-state IDs. They allow 805,376 angular indexes to fit in 1 MiB without slow RLE decoding on cell transitions. The 1,315 unique 16-tile wall/ledge strips are independently reusable. Ordered gate state is selected live.
- Unchanged spans remain in PPU nametable; changed upper columns stream straight into PPU VRAM with increment-32 from selected ROM strips; lower floor rows retain a CPU-RAM staging buffer.
- Static enemies use separate conservative source-grid snapped-origin sight masks. For the actual 12 fixed placements, every nearby unobstructed enemy sight line was door independent (0 gate-conditioned visible pairs); the build asserts this property. This cannot be applied unchanged to arbitrary moving enemies or later maps.
- Sprite-zero pins a lower scanline. If upload crosses NMI, NMI defers OAM/scroll restoration until upload completes in VBlank. The tour's only deferred restore finished at CPU cycle 1,401 into VBlank (~872 nominal cycles before its end). Maximum active computation before publishing: 22,077 cycles; whole NTSC budget ~29,780.5. No CPU clock change.

Still a reduced sector/grid adaptation with simplified portal/steps, coarse tile/material patterns, fixed enemies and no audio. No claim about external footage or pixel-accurate DOOM. V2's conservative rasterization shrinks some thin corridors.

## Performance experiments

The exact directional free-span certificate (129,888 bytes) raised a direct route only about 23→24.8 scene Hz. Exhaustive phase analysis found unique exact plane outcomes for ~50.5% of origin/angle pairs. The exact candidate-set implementation (512 KiB MMC3) was slower: candidate evaluation exceeded budget. Direct RLE profile dictionary with MMC5 yielded ~36 scene Hz; RAM angular cache ~47.7; lazy sections + direct strips ~56.6; regional visibility palettes ~58.6; direct dirty strip streaming and VBlank handoff achieved the route-qualified result. These are successive implementation studies, not a fixed-input benchmarking comparison.

Next target: phase-certified subcell near-wall corrections or interpolated geometry, preserving the independently tested fast profile.

## Rebuild

Python 3 + Pillow (13.0.0), C++ compiler, GNU Make, cc65 (tested commit 568b49d4794efd9e65b376452a2ea2883dde4363). Supply your own shareware DOOM1.WAD or original owner ZIP; WAD SHA256 1d7d43be501e67d927e415e0b8f3e29c3bf33075e859721816f652a526cac771.

    make WAD=/path/to/DOOM1.WAD
    sha256sum build/Nesdoom-v3-impostor.nes

Verified rebuilt digest **87e35b2fb71d083f3f4694917f362328200629cc3021cf3564a7f70c8c71ae72**, 1,048,592 bytes. No source WAD/EXE, generated geometry/art, cartridge, video or music committed. Controls: Start, D-pad, A fire, B use.

See [verification](verify/README.md), [actual trace statistics](evidence/results.json), [CPU timing](evidence/timing.json), [source walls](evidence/geometry.json) and [offline studies](study/README.md).
