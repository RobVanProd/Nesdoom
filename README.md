# Nesdoom V2 — geometry and visual qualification

This is a **separate quality/research cartridge**, not a replacement for V1's tested 60 Hz NROM build. It is a native 6502 adaptation of DOOM's E1M1, using only the owner's supplied shareware WAD at build time. It has no DOS engine, soundtrack, video decoder, emulated co-processor, framework-rendered scenery or pre-recorded camera sequences. No original WAD/EXE, generated graphics, ROM, or video is checked in.

## Why this revision exists

The first cartridge was fast but incorrect in important ways. An independent geometric check against original E1M1 found six crossings of original blocking linedefs on V1's recorded controller tour. It was possible to pass through geometry that its coarse sampling had deleted.

V2 reads original BSP sector membership, heights, one-sided boundaries and the 13 two-sided impassable linedefs, uses a 32-world-unit grid instead of 64, conservatively blocks cells cut by a solid source line, and uses a 12-world-unit clearance box instead of point collision. Its movement tests use exact rasterized source floor/ceiling heights to reject rises exceeding 24 units and openings below the 56-unit minimum. Four original door-sector pairs share the same collision and ray state; the exit requires a nearby west-facing use action.

The newer 32-ray renderer doubles horizontal view sampling, uses eight sub-cell phase bins, separately projects the floor and ceiling of the visible wall's rasterized sector, preserves scene behind a first raised ledge with a partial-wall overlay, assigns palette/material variants and wall texture bands, enlarges the pistol, and uses the original WAD artwork converted into NES tiles. Acceleration skips four or eight exact DDA crossings **only** inside a region proven free of solid/door boundaries and changes of floor. It is still a simplified tile-space renderer.

**Limits:** 32-unit rasterization conservatively thickens some thin/diagonal walls, so the level's walkable subset is smaller than the original. This is preferable to walking through walls, but is not original Doom geometry or physics parity. This implementation does not yet reconstruct arbitrary multi-portal vertical spans, all stairs/lifts/sector specials, exact Doom textures/lighting, or mobile Doom AI. The ledge renderer uses only the first nontraversable upward transition; the rest of the scene is simplified. Subcell ray origins are quantized and depth is coarse. The game has deliberately reduced enemies and mechanics.

## Verified hardware assumptions and result

- Standard mapper 2 **UxROM** with **128 KiB PRG ROM** and **8 KiB CHR RAM** (loaded by actual $2007 writes during cold reset); 2 KiB internal NES CPU RAM, normal PPU VRAM/OAM. Passive bank switching supplies ROM address space, not compute. Both cores use normal NTSC timing; no physical cartridge tested.
- V1's 1,560 movement segments crossed six source lines; V2's 1,830 controller-driven movement segments crossed **zero**. The minimum measured separation of the new player's center from original solid or impassable lines was 13.75 world units (V1: 0.25). These are two respective full tours on different traversable routes; not an exhaustive proof over all possible trajectories. The original geometry checker is separate from the cartridge's collision code.
- Both Nestopia UE and FCEUmm independently completed the new controller-pilot tour from cold startup. They ended with identical position/yaw, 87 health, 36 remaining ammo, 4 kills and 3 opened doors. Nestopia's recorded tour input, replayed byte for byte without the pilot, produces identical state and pixel traces.
- The 32-ray quality route produced scene publications at **22.08 Hz average** (one publication per two to four 60.10 Hz NTSC refreshes). No upload crossed its end-of-frame guard. The boot-to-exit video is native emulator pixels, upscaled with nearest-neighbor only, 7,679 frames at the display refresh rate. **Its MP4 frame rate is not the gameplay scene update rate.**
- Additional forward/back collision probes at three headings (north-facing, diagonal right and diagonal left) registered repeated blocked attempts; the no-use door run stopped in play with door mask zero. The route with normal B inputs passed three doors and cleared the exit.
- The first two attempted 60 Hz fine-grid profiles overran their upload window, corrupted presentation state, and could hang waiting for sprite-zero timing. They are rejected, not shipped. A compact presentation experiment with guard restored (16 independent rays, shorter range and cheaper distant height sampling, same physical map) completed the direct route at 38.36 scene updates/s with zero late uploads. It is not a replacement or a 60-fps pass.

See [reference collision checks](evidence/source-geometry.json) and [full measured results](evidence/results.json). The most productive next renderer direction is a hierarchical 64/32 spatial traversal or a true portal visibility cache that retains fine-cell collision and correct near wall/depth boundaries without casting every fine-grid crossing per column; a measured all-route 60 Hz budget, not a faster isolated scene, would qualify it.

## Rebuild

Python 3 + Pillow 13.0.0, GNU Make and [cc65](https://github.com/cc65/cc65) (tested commit 568b49d4794efd9e65b376452a2ea2883dde4363). Provide your own shareware DOOM1.WAD (or the original ZIP containing it); tested SHA-256 `1d7d43be501e67d927e415e0b8f3e29c3bf33075e859721816f652a526cac771`.

```sh
make WAD=/path/to/DOOM1.WAD
sha256sum build/Nesdoom-v2-quality.nes
```

Expected ROM digest: **8dd74d4f97593054816f2adb0349ddbc35b2abbc5930e89845f43e59aaf9a68b**, byte-for-byte verified from this clean tree. Controls: Start, D-pad up/down/left/right, A fire, B use. Works on an ordinary mapper-2-capable NES emulator. Audio deliberately silent.

The same frontend and route planner can reproduce from original input and generate an independent core tour. The reviewer can inspect the actual pad-byte recording, use it with a genuine emulator, and play differently. The pilot **only reads** the libretro core's exposed memory and chooses normal controller buttons; no host rendering, RAM writes, save states or injected gameplay. See [replay instructions](verify/README.md).
