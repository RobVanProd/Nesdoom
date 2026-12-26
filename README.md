# Nesdoom V11 — source-linedef projection, independent gate interaction

Native NTSC NES reduced E1M1 port: **standard MMC5, 1 MiB PRG ROM,
256 KiB CHR ROM and built-in 1 KiB ExRAM extended attributes**. No new
coprocessor, host renderer, prerecorded camera frames or soundtrack.
Physical cartridge testing remains unperformed. Not the full original Doom.
This checkpoint isolates visual geometry; V10's pickups are intentionally
not added until the subsequent separately verified integration.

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
leaving one bank for future verified gameplay integration.

## Qualification

- Six actual controller streams on two independent unmodified cores
  (Nestopia UE d071ee07... and FCEUmm b931a1e3...): 47,672 callbacks,
  zero NMI/simulation/publication disagreements among active callbacks,
  zero core gameplay/selected-ray-ID differences. All tested trajectories
  and door changes match V10's prior independently certified collision
  path, excluding ammo effects from V10's intentionally absent pickups.
  The six routes comprise the original tour, five-spin stress, independent
  source pool/zigzag route and three fresh random-controller streams.
- 20,054 movement segments across those two-core paths. Source impassable
  line crossings and closed source gate crossings were zero in the
  corresponding V10 paths, which match this checkpoint frame-for-frame.
  This is not a universal no-clipping proof or full polygonal Doom physics.
- Actual live ROM strip geometry compared to an independent WAD reference
  at exact unsnapped controller positions (not reconstructed cell centres):
  775 poses, 446,400 projected sample centers. **89.95%→96.49%** agreement.
  Source-wall-near40 (335 poses) 91.42→96.19%; source-gate-near96
  (205 poses) 88.73→94.37%; height-portal-near32 (250 poses) 88.27→94.35%;
  offsets ≥8 units (339 poses) 88.66→94.82%; offsets ≥12 units
  (196 poses) 88.79→94.69%. False openings 24,258→9,720 and false
  walls 20,621→5,931. This is geometric category error, not pixel-perfect
  DOS rendering or a promise of exact viewpoints.
- Source palette blue-floor false positives 3,813→1,453 on that panel.
  Ground-material classification remains a limited far/near representation.
- Same contrast-preserving source-material fitter as V9, disjoint
  training/holdout cells. 208 reusable CHR patterns changed. Fresh actual
  native source-wall RGB MSE 3,059→2,382 versus V9; gradient MSE
  781→789 (slightly worse). Eight named landmarks' RGB MSE 1,451→1,566,
  gradient 665→675 (worse). The new geometry is the principal improvement;
  art is not uniformly better. Matched source vs authentic-V9/V11 frames
  and synchronized real-ROM video are delivered privately.
- Independent static pixel audit exactly matched 15,759,360 held-out
  background pixels per core, excluding visible actor frames, gun/crosshair
  area and dynamic floor rows. Actual selected CHR/ExRAM bytes, not source
  screenshot resemblance. Instrumented Nestopia measured a minimum
  sprite-zero margin 1,848 CPU cycles across tour/stress/random-51 and
  a worst publish span 7,085 cycles. Actual scene publication remains
  60.10Hz in these tested streams, with quantised view changes.

See evidence/pose-geometry-dense.json, qualification.json, cycles.json,
packing-useatlas.json, profile-study.json and native-art-metrics.json.
No WAD, generated proprietary map/art files, ROM or media in this
source-only repository.

## Rebuild

Install cc65, C++ compiler and Python 3 with numpy/Pillow.
Run make WAD=/path/to/DOOM1.WAD (or supply the owner's doom-box.zip).
Output build/Nesdoom-v11-source-geometry.nes; exact clean reproduction:

    SHA-256 43ae1decf3458aaad86f6dc9baa152c48966de2ca9f2978a652a8267c58110d6

Source conversion, offline geometry, prior interaction atlas, actual native
code and all reusable art generation are in src/. Native validation
tools in verify/. The user's WAD is required privately.
