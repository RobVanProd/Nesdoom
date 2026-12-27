# V29 — live global geometry sentinel (experimental, not promoted)

V29 tests a distinct architecture inside the existing real 6502 renderer. Neither of these two candidates meets the strict visual transition gate. Keep V21 global integrated gameplay as robust fallback, previous V28A and both V29 variants as experimental quality controls. Main is unchanged.

## Hardware, scope, method

Ordinary NTSC 2A03/PPU, standard MMC5, 1 MiB PRG ROM, 256 KiB CHR ROM, 1 KiB ExRAM extended attributes. No extra RAM, chipset, host rendering, prerecorded complete views, prerecorded controller route, soundtrack or physical console claim. The only WAD input is owner-supplied, not included in the source repo. This is the existing reduced Hangar/E1M1 adaptation, not the full Doom engine. The native 60.10 Hz publication measurement does not imply every column on every tick is visually distinct.

V28's source locality model has 590 legal position anchors, 4-unit rows in adaptive boundary bands, 8-unit rows inside, 128 absolute headings. V29 reserves local profile ID 511 as **resolve the original global source ray at the actual current fixed-point camera, true angle, phase, and door state**, not a baked baseline column. IDs 0–510 use the shared local source tile strip. The source compiler fits native pixel RGB and residual changes along X-anchor chains; no held-out controller route enters compilation. V29A selects 1,151 sentinels in the full 590×128 source index. The native local lookup marks sentinel rays, reuses original geometry preparation and executes the same native column resolver only for these rays. Original plane metadata and dynamic floor selectors are computed for sentinel columns. The ordinary MMC5 bank/ExRAM publisher writes the scene, no blending on host.

### Measured failure and repair

The first mixed native candidate allowed V28's sparse row decoder to occupy its existing 144-byte internal CPU RAM region also used for the global angular cache. Closed offset retreat callback 2667 missed publication on both stock cores (Nestopia/FCEUmm); the late flag alone did not show it. Instrumented render ended at 20282 cycles and readiness at 23102, beyond publication. Failed ROM SHA256 f30712a1a4ae7afa01972ebbbf0f0d90232eff3a84646443c8ccf86c2d047d95. The repair chooses exact sparse spatial siblings only for wholly local rows, with non-nested bases. All mixed rows are direct 9-bit records. Every physical row decodes to the intended 590×128 index. V29A 551 direct, 39 sparse, 939 replacements, 81,200 bytes in ten reclaimed real 8KiB banks (720 B free); V29B 548 direct, 42 sparse, 1,208 replacements, 81,133 bytes (787 B free).

## V29A actual native checks

- Prior panel 23 independent controller streams × two stock cores (46 runs), 146,824 callbacks; 140,872 non-title matched world/physical/combat/item/actor/HUD/OAM states. Zero active missed publications. Global scenery hashes 135,134/135,134 exact; 4,244 local scenery samples. At native logic, 4,248 local callbacks (668 mixed), 135,936 selected rays incl. 1,532 sentinel rays, exact original profile IDs, metadata, floor bytes; all local profile IDs also exact. 52 sparse callbacks (48 decodes, 4 cached reuses).
- Four independent slow gate controls on both cores: 21,564 corresponding non-title callbacks, zero source impassable/closed gate crossing, closed blocking, held-open crosses both original lines 151/152 each direction. Independent stationary actual door RGB disocclusion passes. Every slow sentinel column matches original actual native RGB: 516 columns, 592,128 unoccluded pixels, zero mismatches.
- Two independent 256-step stationary-turn routes on both cores, 12,728 matched non-title callbacks per variant. All native turns publish. Instrumented CPU cycle markers on original hardest combat streams, tour/stress, four slow controls and two turn controls: max publication 6,969 cycles, minimum measured margin 504 (hard limit 245, aspiration 512 just missed). Slow and turn minimum 1,526 cycles. Emulator measurements, not physical cartridge qualification.
- Original ordinary route actual source RGB improves 44.39/47.88% (Nestopia/FCEUmm), transfer residual regresses +30.99/+32.44%; held-out source RGB +59.85/+60.22%, transfer +34.69/+38.77%. Both p95 local moving holds ≤2, strict seam fails.

## V29B explicit exterior temporal penalty

38 true exterior geometric source anchors and baseline-relative temporal excess penalty over the 40-unit fixed band (not fitted to controller paths). Source sentinel choices 10,424. The four slow controls on both cores keep all world/OAM and active publication state exact. 5,844 sentinel columns / 6,405,504 actual unoccluded native pixels match V21 exactly. Four instrumented slow/turn tests retain 1,526-cycle minimum margin. Beyond this, the full prior gameplay panel was not repeated, because visual qualification already failed.

### Slow paired native RGB frontier

Original limits: ≥20% near source RGB gain, ≤+5% full fixed world-band temporal residual regression (1448–1490 and 1630–1672 source units), ≤+5% original candidate-specific outer ±2 callback window, ≤2 p95 actual local moving RGB hold ticks. Both approach/retreat scores equal for these independent controls. Native actual RGB at same controller pose, one-callback display lag, OAM excluded; not source-rendered footage. Positive RGB reduction good, positive temporal regression bad. Cells list the four numbers respectively.

| route | actual core | prior V28A | V29A live mix | V29B boundary control |
|---|---|---:|---:|---:|
| south-closed | nestopia | 13.57, 31.95, 0.12, 1.80 | 18.00, 25.47, 125.90, 1.80 | 13.18, 14.16, 0.33, 1.80 |
| south-closed | fceumm | 8.72, 30.43, 0.05, 1.80 | 11.31, 20.60, 116.95, 1.80 | 8.92, 11.86, 0.24, 1.80 |
| south-open | nestopia | 34.13, 16.02, 64.93, 2.00 | 36.80, 7.87, 284.36, 2.00 | 32.41, 8.59, 146.14, 2.00 |
| south-open | fceumm | 37.90, 22.66, 61.23, 2.00 | 40.73, 14.28, 316.48, 2.00 | 35.69, 12.22, 164.85, 2.00 |
| offset-closed | nestopia | 17.89, 17.63, 0.00, 1.80 | 20.67, 12.53, 50.24, 1.80 | 11.58, 5.31, 2.78, 1.80 |
| offset-closed | fceumm | 11.15, 15.12, 0.00, 1.80 | 12.37, 10.09, 40.20, 1.80 | 6.91, 3.94, 2.30, 1.80 |
| offset-open | nestopia | 36.69, 11.99, 77.84, 2.00 | 40.54, -0.92, 294.64, 2.00 | 35.91, 8.29, 164.07, 3.30 |
| offset-open | fceumm | 42.89, 18.16, 71.43, 2.00 | 46.57, 4.85, 322.99, 2.00 | 41.41, 12.79, 180.78, 3.30 |

V29A improves broad-band temporal error in every route/core case versus V28A, and the offset-open full fixed band passes on both cores with actual RGB improvement 40.54/46.57%. But it worsens the actual outer transfer and closed RGB gain remains below target. V29B makes closed outer windows pass (+0.24–2.78%); closed RGB is weaker, the broad band still not jointly qualified, open outer jumps +146–181%, and offset-open p95 hold becomes 3.3 ticks. The stronger fallback does not solve the fidelity objective.

### Stationary true-angle versus rounded-angle diagnostic

Three real full 256-tick turns at x1459.75, 1468.25, 1481.0, y−2545 with independently held open/closed door, on each core. V27's first pose uses the exact 256-angle boundary, matching V21 actual raster at this sampled pose. Move 8.5u into interior: the 128-heading rounding makes 100% of absolute-even-angle per-column updates repeat the corresponding preceding odd-angle column (V27 exact-to-rounded and V28A). V29A limited actual global sentinel cuts that to 99.5% at x1468.25; still 100% at x1481. Odd-angle changes are selective. Whole scene may change all 256 turns while individual columns alternate; don't mistake frame counters for full source-coherent motion. V29A's closed adjacent source-temporal error rises versus baseline (437.0 vs 371.6 Nestopia; 470.6 vs 380.4 FCEUmm); inner band is closer. Absolute angle parity grouped from actual ray offset and current yaw, not screen parity. This is a measured angular confound, not a demonstrated explanation of fixed-yaw approach/retreat popping: yaw remains fixed in those tests and the seams fail independently.

## Decision and next architecture

Live condition-selected global geometric rays are feasible, identical to original native pixels where selected, and remove portions of the broad seam error without deadline loss. But competing geometry/material representations still cause a measurable loss/transition tradeoff. Eliminate the local/global renderer seam instead of widening a second atlas: investigate a single world-wide source geometry/material representation with reusable source depth/height intervals, surface family/UV phases and shared strip vocabulary selected at actual fixed-point pose. Full Hangar atlas estimate remains ~98 MB against 1 MiB target. Measure same held-out source-aligned motion and gate/collision/gameplay; no unsupported full game claim.

## Reproduction

First build the V21 local ROM and its generated data per previous repository instructions. Run sentinelgate/reproduce.sh owner.zip V21_LOCAL.nes V21_GENERATED_DIR OUT from root with Python/NumPy and cc65. It regenerates radial geometry, exact compaction, V28 anchors, fullpixel source assignment, both sentinel compilers, exact packer, native code, palette patch, final hashes. All owner WAD and source-derived generated art/maps/ROM/video are omitted from Git. Create independent input routes with prior adaptivegate/verify/make_slow_routes.py and sentinelgate/verify/make_turn_routes.py. Read-only stock core capture uses existing headless full-RAM tools and RAYDUMP. Source verification and numeric evidence supplied here, including gameplay_preservation.py, slow_collision.py, gate_occlusion.py in earlier folders. No emulator RAM injection. Video is actual native three-ROM matched controls: 1,257 frames at 60.0988139 Hz/20.92 s, nearest-neighbor scaling and explicit travel cuts only, silent. Not a reference/source-rendered movie.

V29A ROM SHA256 951fa842484fdd52d606010402428c7c5581d7806c1e963c75fd7224b6e75464.
V29B ROM SHA256 217d13d4f735cc11ae379ba2482ab6f32ee58edef380fe84a3239ab6d359ac2e.

Fresh V29A reproduction: from independently regenerated V28 adaptive anchors, fullpixel compiler and V29 compiler+packer+assembler rebuilt exact initial output: 951fa842484fdd52d606010402428c7c5581d7806c1e963c75fd7224b6e75464, with byte-identical source-index file. See evidence/reproduction.json.

Fresh V29B also regenerated its source indices and reproduced the byte-exact candidate ROM SHA256 217d13d4f735cc11ae379ba2482ab6f32ee58edef380fe84a3239ab6d359ac2e.
