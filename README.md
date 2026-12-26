# Nesdoom V6 — source-riser masks and visible floor-plane selection

Playable reduced E1M1 adaptation built from the owner's provided DOOM1.WAD. Native NTSC NES 2A03/PPU, passive standard mapper 5 (MMC5) 1 MiB PRG ROM/8 KiB CHR RAM. No accelerator, coprocessor, ExRAM, extra RAM, multiplication, IRQ graphics assist, or soundtrack. No prerecorded camera or frames.

## Qualified result
The C candidate (100 upper / 200 lower variants) passed every hardware NMI in the full tour and five-extra-revolution stress tour in both independent emulators: Nestopia 4,176/4,176 and 5,464/5,464; FCEUmm 4,175/4,175 and 5,463/5,463. Exact cold Nestopia replay. The same exit state in both cores, 1,830 moving segments with zero original solid/impassable line crossings and 13.75-unit minimum source-wall center clearance. Physical hardware and arbitrary longer gameplay not proved.

An independent source geometry reference at the same 147 actual world poses compared 75,264 center samples of actual ROM tile strips, read through emulator telemetry.

| Candidate | Correct wall/floor/ceiling | Blue true / false | Stair frame 1100 correct /512 | Full Nestopia |
|---|---:|---:|---:|---:|
| V5 | 68,085 | 1,228 / 884 | 284 | yes |
| A: visible floor selection, unchanged upper/lower geometry | 68,085 | 1,263 / 879 | 284 | yes |
| B: 200 upper / 96 source riser masks | 68,468 | 1,276 / 813 | 356 | yes |
| C: 100 upper / 200 source riser masks | **68,596** | 1,244 / **692** | **466** | yes, plus both cores/stress |

V6 source-category agreement 91.14%; lower-riser geometry visibly improves the staircase. The spawn's farther blue pool is partly visible (6/31 source blue tile centers, versus 0); the side pool around frame1400 improves from 6 to 20 of24. Neither blue coverage nor original texture perspective is exact. The overall source classification metric is not a physical-console performance test or a pixel-equivalence claim.

## Method
For each nearer sector floor rise, intersect its projected vertical row interval with the running open portal interval. The exact 16-row mask retains separated visible risers (not a single artificial opaque wall). Rank all 2,667 nontrivial mask variations across the complete level by affected direction frequency and squared changed row area; select the best 200 within ROM limits. The upper-lintel budget is 100, previously 200. Unselected lower masks retain V5's old nearest-riser fallback. Floor-palette voting uses actually available rendered floor rows and does not count hidden/unassigned rows as gray.

The native renderer has 1,506 shared strips, 183 local visibility palettes, 242 reusable quadrant-color patterns and 256 phase corrections covering 36,318 directions. Extra palettes occupy unused aligned tails in normal map, pointer/index/graphics/physics ROM banks; no larger cartridge or additional CPU/PPU memory. All camera inputs and door states are selected live. No changes to source collision, controls, enemy mechanics or simulation acceptance.

## Rebuild
Python3+Pillow, GNU Make, cc65, C++ compiler. Supply the original shareware WAD (SHA256 1d7d43be501e67d927e415e0b8f3e29c3bf33075e859721816f652a526cac771).

    make WAD=/path/to/DOOM1.WAD
    sha256sum build/Nesdoom-v6-risers.nes

Expected SHA256 fab17172656561cf28487ad9f9dc2a7efa38d5bba747ea7a4573d0a60421abe8 (1,048,592 bytes). D-pad move/turn, A fire, B use, Start. No WAD, generated data, textures, ROMs, footage or music committed.

[Actual route traces](evidence/results.json) · [Timing](evidence/timing.json) · [Source category comparison C](evidence/source-comparison-c.json) · [Reproduction](verify/README.md). The independent software reference renders source linedefs/sector planes for comparison only; it is emphatically not NES gameplay footage.
