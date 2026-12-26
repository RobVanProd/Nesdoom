# V27 gate-local geometry and material research — not promoted

Parent V26 source checkpoint 2e5bda0ea3d2b46ee9a37c27703d95923beb35b5;
V21 global gameplay is the safety baseline. This is a native 6502/PPU
research cartridge for standard MMC5 with 1MiB PRG, 256KiB CHR and 1KiB
ExRAM, not an original Doom executable or a full-fidelity full level.
No original WAD or source art, music, generated ROMs or video are in
this source-only tree. An authorized owner-provided WAD is needed to build.

## First gate, original physical world

The source door is sector 4 between sectors 3 and 0, at actual linedefs
151 and 152, x=1536/1552. The original collision, pickup masks, door
logic, enemies, native combat and HUD all remain the V21 path.
The renderer switches only within the disclosed 208×128-source-unit
region. It uses 506 legal sampled 8-unit camera cells (separate door
states), 128 absolute ray-heading samples in the interior, and exact
256-heading original global profiles at the two boundary strips. The
source geometry compiler traverses the genuine original WAD linedefs,
heights, portal openings and material textures. The codebook stores
independent radial **columns**, not complete viewpoint images or a
controller trajectory. Every screen view assembles 32 columns from
the live camera yaw/position and current door state. Camera translation
is quantized to 8u here; a 60.10 Hz publication isn't sixty unique RGB
scenes every second. Other doors or rooms use unchanged V21 visuals.

The memory prerequisite in `compact/` frees 98,304 real PRG bytes, with
all original 180,864 ray references exactly reproduced. Initial planar
first-hit material patches reduced RGB error 67.2% on selected local
walls but only 7.9% across all near-gate views because far geometry
through the portal dominates. Independent per-tile same-CHR oracle
showed up to 70.9% RGB MSE reduction was available.

The live radial representation made that gain real. Initial unblended
512-profile version improved actual native near-gate RGB error by
46.9–50.8% but transfer error increased ~65%, so reject it. The 24u
world-space feather limited transfer error to +7.8–8.2% across the two
routes/cores (limit +5%). Exact 256-heading edge strips made observed
outer boundary RGB exact but the next 8u cell still popped. Wider spatial
feather, source chroma fitting, and global-source-residual neighbor
optimization were tested on every legal sampled state, **not** fitted to
either held-out controller route. Blue original computer-panel identity
is more faithful with chroma weighting. None passed the strict transfer
criterion.

Final dual-material experiment: 38 edge rows contain 14 distinct byte
sequences. Exact row sharing permits 482 physical ray records / 496
144-byte slots, 71,424 packed index bytes; 24 state rows share identical
bytes. Nine physical index banks 96–104; code/metadata and bottom rows
bank 95; two independent 512-profile transposed material-strip banks 94
and 105. Native live-row selector chooses the interior vs transition
dictionary. No larger mapper or new CHR. The 512-profile interior
dictionary preserves source chroma/geometry; the second contains all
133 exact global-edge profiles and 379 learned boundary/transition
profiles. Neighbor optimization lowers numerical source-residual
variation, but is not a complete temporal projection solution.

## Qualification and remaining seam

- Fresh original WAD radial compilation, independent source data
  recompaction and 6502 assembly reproduce the exact 1,310,736-byte
  final research ROM SHA256
  `73716c67ea2a34edb536304f70d3b1515cb7d15aad9d85679e5158d14fb4a040`.
- Two stock independent emulators, **146,824 original panel callbacks**
  on 23 streams × 2 cores; all 140,872 corresponding non-title world
  states (player, combat, items, enemy motion and OAM) exactly V21.
  135,030 active global scenery frames / wall hashes exactly V21;
  4,348 local scenery callbacks, no missed publications. All 139,264
  locally selected original-panel ray IDs and unmodified lower rows
  independently verified against native RAM over 4,352 local logic
  callbacks. Difference in counts is one callback visible lag and mode
  transitions, not a dropped frame.
- Two additional controller paths independently approach a closed first
  gate, retry it, retreat and turn, legally open it and cross both source
  planes in both directions. Across each core, 49 and 41 genuine blocked
  attempts respectively, no player crossing of source impassable
  linedefs or closed gate. Four original plane crossings per path only
  after opening; 25,120 and 35,200 independently identified revealed
  source-door pixels have actual candidate closed/open images correctly
  discriminated at the identical stationary camera.
- Across the two routes and cores, actual matched near-gate native RGB
  MSE falls 39.0–57.5%; closed subset gains 14.1–22.5%, open subset
  51.9–69.8%. The larger improvement reflects actual rendered source
  structure, not merely palette metadata. Motion p95 holds 2 ticks in
  local region (blocked and stationary camera excluded). Actual source
  delta correlations remain low; texture/color is still stylized.
- Hard instrumented native CPU panel seven streams: minimum
  pre-publication margin 588 cycles (V21 worst245; research aim512),
  max publication6,969 cycles, zero deadlines missed. Stock core output
  independent of observer instrumentation.
- **Transfer gate FAIL:** actual source-aligned temporal error in fixed
  ±2 native-tick windows around spatial transitions increases
  7.5–12.9% for the final dual candidate. The target is ≤5%. The best
  earlier single-dictionary feather is 7.8–8.2% across both routes.
  Do not merge/promote this renderer as qualified; V21/V26 are intact.
  The memory-compaction-only candidate is separately proven.

## Rebuild and test

Run from repository root. Prerequisites Python/NumPy/scikit-learn/Pillow,
cc65 and local authorized source data prepared for byte-exact V21 per
root README. `gatehybrid/reproduce.sh owner.zip V21_LOCAL.nes
V21_GENERATED_DIRECTORY OUT` generates all data from source, preserving
the original V21 palette. It asserts the exact final ROM hash.
The old stock-core frontend and existing controller-panel scripts are
under root `verify/`. `verify/make_gate_routes.py` creates both exact
gate routes from the previous verified tour controller file. Run both
independent stock cores on each and export full RAM per callback via
`RAYDUMP`, as in the root validation instructions.
`verify/native_radial.py` performs fixed-pose source RGB, source-aligned
temporal and genuine per-camera hold measurements;
`verify/gate_occlusion.py` compares proven source linedefs and matched
actual closed/open RGB; `verify/radial_selector_check.py` validates the
complete native selected profile and unmodified lower-row bytes.
`verify/make_gate_video.py` creates a **silent** actual matched
emulator recording at native cadence with disclosed hard travel cuts.

All labels in `evidence/` are measured numeric diagnostics, not original
WAD asset bytes. No qualifying claim for physical hardware.

## Next scalable design — stop adding full view rows

The independent topology analysis is in `topology/`: actual all-open
source upper bound 753,872 connected 2u cells, 68 sectors and 119 portals.
Even the optimistic V26 full-view atlas needs 98.37MB against 1MiB PRG;
raw original map geometry is only55,714 bytes and a possible sector-run
physical representation ~39.6KiB. Therefore the remaining architecture
must reduce **world-position × ray-direction** dependence, not add more
complete views.

The bounded next test is a source-plane/portal graph renderer with
texture-coordinate/depth material strip profiles shared across neighboring
positions, keeping only far portal-visible residuals where analytic
strips provably fail. Avoid the near-wall-only test's 7.9% global gain by
including the outgoing portal and far room as one local graph. Use a
short global V21-compatible overlap with continuous 4u transfer samples
and world-coherent projection, not a screen-space fade. The dual-cardinal
candidate has only 8 of its 504 144-byte index-row slots unused; adding
36 first-intermediate half-cell rows is therefore infeasible without
another representation/one material dictionary. Single-dictionary
exact row sharing leaves 64 slots, enough to independently test 4u
sampling in first intermediate bands. That specific test is unrun at
this checkpoint. Do not weaken the visibility/collision, 5% transfer,
2-tick motion or cycle gates to fit a target.
