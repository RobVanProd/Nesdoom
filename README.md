# Nesdoom V12 — integrated source-linedef rendering and original pickups

Native NTSC NES reduced E1M1 port: **standard MMC5, 1 MiB PRG ROM,
256 KiB CHR ROM and built-in 1 KiB ExRAM extended attributes**. No new
coprocessor, host renderer, prerecorded camera frames or soundtrack.
Physical cartridge testing remains unperformed. Not the full original Doom.
This checkpoint independently verifies integration of V11 exact source
geometry and V10 source-derived health/ammo pickups.

## Architecture

The owner WAD converter now intersects actual source linedefs, side/sector
relationships, heights and ordered door portals rather than only casting
the conservative 32-source-unit collision raster. For all 3,146 reachable
cells × 256 angular rays it generates reusable vertical geometry strip
descriptors. A 6,144-entry global appearance codebook preserves every
encountered wall/floor/ceiling **row-category signature** at the sampled
origins. Each selected column remains 18 actual projected tile rows. The
runtime chooses its compressed row/angle data from actual controller pose
and live door mask. It does not interpolate arbitrary full-screen images.
Exact source geometry at sample anchors does not mean continuous exact
source geometry or exact material at every possible camera pose.

1,024 selected static-ray patch tuples use center plus four independently
cast quarter-cell origins. Patch ranking uses intermediate training
offsets disjoint from the held-out ±4/±12 source offsets. The selected
patches cover 38,856 of 805,376 cell-direction slots. Their independent
raw-category holdout error dropped 47,258→44,113 out of 1,271,700 row
samples; the actual runtime scene improvement is measured separately.
Some source ray states remain cell-centered, especially dynamically
gated rays. A prior high-frequency patch ranking increased error and was
rejected. All sampled source-sector wall transitions remain approximations.

A renderer change must not change what a player can operate. The new
source-visible centre ray first changed which doors would open, then a
live interaction cone opened too many gates and missed a publication.
Rejected. A 6,274-byte compact interaction atlas derives the previously
validated collision-grid first closed gate query independently from the
geometry renderer: 238 gate rows, 11 ordered gate sequences, at most 7 runs
per query. Preserve previous view yaw, gate ordering, actual current
position reach, and the original conservative collision field.
The exact lower-row dictionary (161 triples) avoids repeated bank
switching. It also made the geometry-only candidate fit in 111 data banks,
leaving one bank for verified gameplay integration; V12 uses that bank for the item dictionary.

## Integration and qualification

V10's 23 reachable original source THINGS are imported: health bonuses,
stims and medkits, clips and ammo boxes. The 99 HP/ammo cap is deliberately
simplified. At most one billboard is shown, chosen from up to four
conservatively source-visible candidates. Collection state persists until
explicit restart/reset. The unrelated full Doom weapons/monster simulation
is still not implemented.

- Twelve actual controller streams per core, two independent unmodified
  Nestopia UE (d071ee07...) and FCEUmm (b931a1e3...) cores, 94,068 callbacks.
  Zero active NMI/simulation/publication disagreements on either core,
  exact active gameplay/item state parity. The prior geometric 60Hz result
  survives the real gameplay additions.
- Same 36,486 moving segments (two cores), independently checked against
  the owner's actual WAD source linedefs, zero strict impassable wall
  crossings or closed original gate-sector crossings. Collision remains
  conservative 32-source-unit grid, not full original Doom physics.
- Original ammo box hit 37→87, matched adjacent miss stays37; after firing,
  leave/re-enter at86 without replenishment. Original medkit hit91→99,
  matched miss91. Full reset repeats all three item collections and
  preserves no stale state.
- The six original, alternate, turn-stress and arbitrary input streams
  matched V11's selected live geometry strip IDs on every active callback.
  Therefore the earlier 775 unsnapped source comparison remains applicable:
  89.95→96.49% geometry category accuracy, 205 near-gate poses 88.73→94.37%,
  ≥8-source-unit offset poses 88.66→94.82%, false openings24,258→9,720.
  Source art fit remains byte-identical; actual fresh RGB error3,059→2,382
  versus V9, but named landmarks were slightly worse. Geometry is the main
  advancement, not universally superior texture art.
- Actual independent RGB/CHR/ExRAM raster audit exactly matched
  **15,261,696 / 15,261,696 static background pixels per core**. Masks
  exclude visible monster or pickup callbacks, gun/crosshair area and
  the two dynamic floor rows. Instrumented core minimum actual
  sprite-zero margin **1,302 CPU cycles** across health-hit, turn stress
  and random-51; maximum publication span 7,109 cycles. These are tested
  input bounds, not a proof of all possible input paths or real cartridges.
- Same 60.10Hz native scene *publication*, not guaranteed unique scene
  pixels on each tiny subcell movement. The entire game scene is always
  determined by native player/door state, not stored camera frames or
  scripted video.

Full data-bank budget: 112/112 useable 8KiB banks. No changes to
MMC5 hardware assumptions. See evidence/qualification.json,
geometry-preservation.json, cycles.json, raster-*.json and inherited V11
pose-geometry-dense.json / native-art-metrics.json. The WAD, generated
proprietary map/art files, ROM and videos are not in the source-only branch.

## Rebuild

Install cc65, C++ compiler and Python 3 with numpy/Pillow.
Run make WAD=/path/to/DOOM1.WAD (or supply the owner's doom-box.zip).
Output build/Nesdoom-v12-merged.nes; exact clean reproduction:

    SHA-256 645fb81059d07e719efab7bd8e4218027f2366721d2a6860fed1e058897cc691

Source conversion, offline geometry, prior interaction atlas, actual native
code and all reusable art generation are in src/. Native validation
tools in verify/. The user's WAD is required privately.
