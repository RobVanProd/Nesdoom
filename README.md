# Nesdoom V21 — bounded source-world texture phase

Research successor to V20, private branch parent
51d5f077a9f8a2caa46e466adcc814848d91ddac. Same standard mapper-5
MMC5 cartridge, 1 MiB PRG ROM, 256 KiB CHR ROM and internal 1 KiB ExRAM.
No host rendering, extra coprocessor, or music; no physical console
qualification. Constrained single-level Doom-inspired native NES adaptation
using the owner's supplied WAD, not the original Doom executable or a
full-game port. The 256x144 playable scene and native 24px HUD keep the
existing timed forced-blank publication interval.

## Why change representation?

Actual source texture coordinates are not recoverable merely from the
6,144 original strip IDs. Across 805,376 actual source rays, 356,336 close
rays have valid UV. On 67,389 held-out rays, appearance-ID recovers actual
texture 73.93%, but texture + quarter-U only 23.95%; even a held-out oracle
conditioned on ID cannot exceed 27.55%. Eight U phases only 12.21%.
No existing close ID has >=65% coherent six-coordinate signature with
at least eight training samples. Fixed screen-column tile phases cannot
solve this.

Rejected screen-phase control: 2,320 independent real source views (960
train and200 disjoint held-out cells; two yaw samples each). Four CHR
tiles per row at zero per-frame CPU cost. Only 10/561 groups pass inner
whole-cell phase selection. On156,153 held-out wall tiles, RGB MSE
2200.145 phase vs2200.092 invariant; same-texture seam219.88 vs217.25.
Extra phase addresses alone are not continuous real surface motion.

Stronger bounded world-U alternative: encode true source texture ID and
quarter-U inside existing ray state ID, not additional runtime reads.
Decode actual V20 native rows and rank by affected unique four-angle block
signatures. Freeze all320 timing-critical dense rows, all gate/subcell
patch records, collision/plane state. 24 extra IDs encode true U phase
on97,571/356,336 close rays (27.38%) within112 raw PRG banks. Native
dictionary34,766→35,699 (+933), one more appearance and block bank.
32 IDs at that ranking require113 raw banks, too many. No extra
per-frame selector reads, no new runtime instructions.

Choose coherent full-column physically projected source UV representative
per new state, not arbitrary screen decoration or user video.
Preserve old110,592 selector bytes and all old selected CHR patterns,
original geometry categories, bottom-three planes and collision/actor
metadata. Fixed-family candidate selects same-category native art or
22 provably unused row CHR slots;331 row selectors change. **Local
palette** candidate selects existing native four-color ramp locally
within new states only, for neutral/bronze portions of actual source
material. Just589 bytes change vs fixed family:321 new PRG attribute
bytes,268 new CHR bytes, no code/world/mapper changes. Local is recommended
V21 experiment, not globally better than V18.

## Verification and limitations

- Fixed-family ROM SHA256
  4946f47d17dc55c06f642217ad256ef17aece5442114f6c9d2417059ea8c58bd.
  Local-palette ROM SHA256
  4680f3525218124bc8dc53766fcb4c8b48e7ead3640b9a79c3524338e3e318aa.
  Both1,310,736 bytes. Independent UV recovery, state repacking,
  art/6502 assembly reproduced byte-exact hashes.
- Both variants146,824 real native callbacks,23 controller streams x
  stock Nestopia UE d071ee07c39b5501bb7de5122beae05e11649fc6 and
  FCEUmm b931a1e327064cd62df9f46ef9263172b8f58ef5. All active
  NMI, sim and publication counters agree. 140,872 aligned non-title
  world/OAM/health/items/actor/HUD states exactly V20. Native source
  geometry:50,568 player segments,576 pursuit edges,6,912 physical
  actor substeps,350 shots/60 hits; zero tested source impassable
  wall/closed-gate crossings, illegal actor overlap/motion or
  >8 sprites/scanline violations.
- Local five hardest routes min prepublication margin245 CPU cycles,
  hard callback1725 logic22255 vs sprite-zero22500 with same actual
  publication; maximum upload7035 cycles. Real raster prediction
  **18,662,400/18,662,400 matching background pixels per core**, one
  preceding-state callback offset, wrong offsets fail. Distinct
  scenery on55,802/61,941 moving/turning callbacks/core (~90.09%).
  Native 60.09881390Hz scene publication, not unique RGB every tick
  or a measured physical console result.
- Fixed V21 full-view native audit237 distinct source poses/core:
  V20 wall RGB MSE2130.80→2126.37 Nestopia, FCE2134.82→2120.17.
  V18 globally better1620.64/1690.07. Gradients improve weakly.
- Offline physically projected44,430 held-out near rows: V20
  RGB MSE1677.96→1313.66 fixed→718.37 local.
  Real native independent unsnapped63 near-wall poses/core:807,800
  common unobscured source wall pixels in actual V21 selected variant
  columns. Nestopia V18/V20/V21fixed/V21local RGB MSE
  726.10/2175.89/2122.12/**611.85**, gradient
  144.94/188.68/56.40/**60.31**, same-texture seam
  220.12/442.52/176.89/**127.67**. FCE RGB
  1025.87/2446.79/2417.72/**861.56**, gradient
  137.57/159.86/45.85/69.19, seam199.15/376.82/157.90/109.92.
  Local wins measured RGB/gradient/seam vs V18/V20 modified subset;
  all-wall close-route RGB still worse than V18 (Nestopia762.05
  vs1295.07; FCE1057.15 vs1548.87). Real previews remain coarse
  and repetitive versus actual source panel seams; most geometry
  strips still use V20 fallback including dense/patch/gate states.
- Motion-compensated actual nearest-pixel luma warp close-wall
  MAE local10.324/10.361 vs V20 10.492/10.254 (mixed), V18
  8.655/8.791; fixed V21 8.633/8.633. Source world anchors are real
  lookup metadata, but cell/yaw quantization and four-color palette
  still produce visible texture steps. Does not prove full original
  Doom quality, continuous UV, or third-party video authenticity.

## Reproduce on Linux

Owner-supplied Doom shareware E1M1 doom-box.zip (DOOM1.WAD
SHA2561d7d43be501e67d927e415e0b8f3e29c3bf33075e859721816f652a526cac771)
or that WAD directly. Source-only repo includes no WAD, generated assets,
ROM, music or native media. Requirements Python NumPy/scikit-learn/Pillow,
C++ compiler, cc65 ca65/ld65. See earlier README and verify scripts for
emulator builds and input panel. The script builds V20 and separately
extracts original source UV from the supplied WAD.

    CA65=ca65 LD65=ld65 bash reproduce_v21.sh /path/to/doom-box.zip ./work-v21
    # fixed-family alternative
    V21_LOCAL=0 CA65=ca65 LD65=ld65 bash reproduce_v21.sh /path/to/doom-box.zip ./work-v21-fixed

Qualified ROM work-v21/variant/Nesdoom-v21-world-phase.nes (default local
palette, hash printed). Genuine mapper5 emulator NTSC, Start, D-pad,
A fire, B use. Evidence JSON in evidence/v21. Source geometry,
actual native RGB and native CPU timings are separate tests.
V18 remains RGB-fidelity fallback, V20 source-family fallback, V16
higher CPU-margin fallback. Next research should change representation
toward compact spatially coherent full-view/region tile selection,
not more palette fits on coarse strips.

## Standalone bounded view codec research
See roomlab/README.md for a separate native V22 view-atlas control. It does not replace full-Hangar V21.

See scrollroom/README.md for V23 native camera reprojection control.

## V29 native live-ray mixture (research only)

See [sentinelgate/README.md](sentinelgate/README.md). V29 integrates real live original geometric rays with the local source strip renderer in the same 6502 loop. Both candidate variants preserve the existing hardware limits; V29A passes the full native gameplay/publication panel and selected original-ray actual pixels, but fails the strict visual seam gate. V29B demonstrates a measured fidelity/transfer tradeoff rather than a promotion. Main remains unchanged.

## V30 unified global material quality (research)

See [worldmaterial/README.md](worldmaterial/README.md). A single shared source-derived world material/geometry cache improves the actual whole-Hangar native RGB comparison by about 23% on both stock cores, preserves every source geometry parent and original world state, and passes all prior native gameplay/deadline checks. The earlier local atlas seam is gone. Source floor error and coarse closed-gate subcell motion remain explicit limitations. Same standard MMC5 1 MiB PRG/256 KiB CHR; separate research branch.

## V31 shared source floor research

The [V31 source-world floor gradient/material dictionary](planematerial/README.md) is the integrated successor to V30B. Same standard MMC5 cartridge and preserved original source geometry/live controller simulation; source-derived palette-specific plane patterns, not another view atlas. Optional ceiling refit is separately rejected; see actual dual-core evidence and reproduction.


## V32 source-wall texture research (not promoted)

The [V32 wall descriptor and subcell phase frontier](wallmaterial/README.md) retains V31G as qualified baseline. Native wall dictionary, physical capacity relocation, actual source material phase variants, and transition guard are measured controls; the global visual/temporal target was not met. See source-only evidence and true native video provenance.

## V33 continuous source-world wall projection (research only)

[Continuous physical wall coordinate research](continuousuv/README.md)
records the actual source linedef/portal identity, continuous U/V/depth,
and a strong offline original-texture projection bound using the
existing V31G CHR dictionary. The two actual native shadow arithmetic
kernels are measured in both stock cores, miss the hard deadline when
appended to V31G, and are not promoted. V31G remains the best qualified
playable ROM. The next architecture should replace the geometry
cache and expand stage with bounded physical segment/portal projection,
not another atlas or palette adjustment.

## V34 actual bounded native physical segment/portal renderer (not promoted)

[Physical source segment/portal renderer](segmentview/README.md) genuinely
replaces the old ray-cache decode/expand in a 24-cell original first-gate
corridor. Native matched source near-wall RGB improves ~41–43% in both
cores and original bounded gameplay/door collision matches, but mid/far,
plane and temporal controls regress and the actual scene publishes only
18.29Hz on the extended route. V31G remains the qualified full map.
Source, actual native timing, independent original-source geometry and
reproducibility evidence record the decisive portal-work blocker.

### V35 source visibility path programs (research; not promoted)

[Bounded physical portal-path programs and actual native evidence](portalbatch/README.md).
Two native experiments preserve V31G game physics and real source texture
coordinates locally. The faster candidate reaches38.676Hz actual primary
scene publication vs V34 18.289Hz; the separately factored common-plane
candidate restores all shared V31G plane selectors exactly but runs34.974Hz.
Native source wall fidelity improves in both, but actual full 60Hz,
temporal behavior and exact arbitrary source visibility still fail.
V31G remains the recommended full-Hangar fallback.

## V36 hardware-first direct physical column research (not qualified)

See [hardwarecolumn/README.md](hardwarecolumn/README.md) for documented 2A03/2C02/MMC5 limits, actual native shared column dictionary and direct ExRAM publication. Primary 55.939Hz, held-out 55.355Hz; 96/94 missing active publications. V31G remains full playable fallback; V35 exact common-plane research variant retained. No main merge.

## V37 native interval compiler (bounded, not qualified)

[Hardware/source interval study](intervalcold/README.md): actual independent MMC5 C000 scalar lookup window, relocated interrupt parity, native executable source visibility intervals and separate exact plane delta scripts. Fast primary57.428Hz, held56.198Hz, still60/76 missing publications. Exact common-plane scripts fit without a whole-column atlas but are too slow; no promotion. V31G full playable fallback.
