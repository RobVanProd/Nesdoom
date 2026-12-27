# V28 adaptive source transition research — not promoted

Parent V27 gate research e7731bf (full source history retained). The
recommended experimental cartridge here is V28A, not a fidelity release.
Same standard stock MMC5 mapper: 1MiB banked PRG ROM, 256KiB CHR ROM and
1KiB internal ExRAM, native 6502/PPU only. The original V21 Hangar
gameplay, physics, collision, doors, combat, actors, items and HUD stay
in charge. No new hardware, copied source WAD, generated art, ROM or
protected soundtrack in this source-only repository. No physical
cartridge qualification.

## What changed in the representation

Start from the earlier V27 single-dictionary 24u feather, **not** the
later dual dictionary with worse transfer metrics. Preserve its 512
native material columns, exact 256KiB CHR and unchanged interior rows.
At each world-space transition band near source gate sector4 / actual
linedefs151 and152, compile independent source geometry/portal rays
at **4u X anchors** instead of 8u. Preserve 8u Y and interior X
sampling, 128 absolute ray headings. Exact global renderer covers the
outermost 4u of each region. Live fixed-point camera half-cell selects
the locally intended table; never stores complete viewpoint images,
screen movies or controller paths. Two real gate states, other doors
fall back to the original renderer.

- 590 physical position/door anchors; 212 fresh 4u transition samples,
  378 unchanged interior rows.
- 588 distinct all-full 144-byte rows would occupy 84,672 bytes: does
  not fit the ten reclaimed physical index banks.
- Exact sparse sibling mask/delta: 42 records share their adjacent 4u
  row with 1,386 replacement 9-bit ray IDs. 546 distinct full records,
  42 deltas, 81,039 logical bytes packed inside ten real 8KiB banks,
  881 index bytes free. Every source state row decodes exactly.
- Native 6502 copies a sibling's 144-byte base row, replaces only the
  listed mask bits and packed high bitplanes, and caches the decoded
  row. On exit it invalidates the existing global atlas cell cache,
  not gameplay. No new mapper or CHR access; original physical
  codebook selected by actual controller pose.

## Actual native qualification

- Fresh feather compiler output and complete fresh source-anchor
  compile plus native assembly reproduced the exact 1,310,736-byte ROM
  SHA256 `866d80be91286dd8a856dabe48260fc783eb13cd70988fee0fc68fbfd1ae14d8`.
- Original 23-stream two-core panel: 146,824 actual callbacks; exact
  corresponding non-title world, actors, items, combat and OAM for
  140,872. Actual 135,134 global scenery/wall hashes unchanged;
  4,244 local published scenes, zero active misses. Independently
  verified 135,936 selected native ray IDs over 4,248 local logic
  callbacks, 84 actual decoded sparse rows and 20 cached uses.
- Four newly specified slow controller controls (south and off-axis,
  gate held open/closed), actual approach AND retreat, identical
  input and unchanged physics. 21,564 exact non-title world/OAM states
  across both cores, 46,848 exact native selected rays, 20 sparse
  decodes/52 cached uses. Source impassable and closed-gate crossings
  zero; each held-closed approach has real blocked attempts; held-open
  motion crosses both original source gate planes in both directions.
  Independent stationary-pose original source gate RGB controls also
  distinguish closed and opened physical aperture on both native cores.
- Hard native observer panel seven streams, measured worst prepublish
  margin602 cycles; minimum actual sparse-decode margin7,105 cycles;
  max publication6,969 cycles. No deadline misses. The stocks used for
  actual RGB and gameplay validation are uninstrumented.
- The native scene publishes at NTSC60.10Hz; distinct *moving* local
  RGB holds p95≤2 ticks on old and newly tested V28A routes. Slow
  stationary/blocked controls do not count as holds or fake motion.
  No stationary background changes in the four slow controls. Earlier
  8u feather had p95≈2.9 ticks in the offset closed control.

## Visual acceptance decision — FAIL, not a default renderer

The original ordinary gate route passes the fixed outer±2 callback
source-temporal limit: +4.9% Nestopia, +4.7% FCE. The original held-out
route still misses slightly at +6.8/+6.7%. Actual near-gate RGB MSE
improves 42.6–58.9% across these original four route/core checks
against V21. This is real output, not an offline reconstruction.

The new slow approach/retreat tests were deliberately stricter:
score every actual moving camera step, including the entire
world-space transition band 1448–1490 and 1630–1672 (rather than only
renderer mode changes). Actual closed source control gains only
8.7–17.9% RGB across its full near-gate interval, whereas held-open
gains 34.1–42.9%. V28A's worst fixed-band source-temporal regression
+31.9% is NOT inside the +5% gate. Outer handoff metrics can improve
while an inner position/codeword change still produces a pop. Worst
native RGB jump, true source jump, excess jump, per-direction
temporal scores, actual position-row/mode/FOV-group changes and
exact global edge controls are in the evidence package.

We tested three additional bounded source-geometry representations
under identical native physics, hardware, codebook, field of view
and actual controller inputs. None jointly passes the original
transfer, broad slow-band error, moving-hold and RGB criteria:

1. Full pixel (8×144 RGB) source residual graph: lower offline
   neighbor error and improved some slow tests. Worst slow band
   +26.5%; original ordinary route +4.5–4.9%, held-out +7.7–8.2%.
2. Exact min-cost source X-chain within candidate vocabulary: improve
   broad slow-band worst to +18.5% and one open offset/core +1.0%,
   ordinary-route outer +2.2–2.3%, held-out +7.7–7.9%,
   but offset-open native motion p95 rises to ~2.8 ticks and other
   gates still fail.
3. Shared source FOV factor: 1,152 bytes of **two 9-bit profile
   projection maps**, physically derived center/middle/outer
   cosine factors, not extra camera states or artwork. Native code
   fits remaining code bank; 439 ray-index bytes free; exactly
   selected mapped IDs and all world states verified. Worst slow
   band +19.5%, ordinary outer +1.1%, held-out +7.2–7.3%; more
   compact projection itself does not close seam.

Neither a scalar RGB metric nor the first successful route may waive
the held-out transfer gate. Keep V21 and V26 untouched; V28A offered
as the best verified adaptive-memory/ordinary-motion research
checkpoint, not a claim of improved every-scene fidelity.

## Diagnostic bottleneck and next architecture

The exact-camera/screen-column codebook diagnostic is **not native**
and none of its held-out assignments are used to compile ROMs.
Actual stock core palette inferred directly from uncovered native
pixels (100% observed agreement in each core); grant the same
512 native columns arbitrary choices at each true source pose/
screen column with source-aligned temporal dynamic programming.
Seven of eight slow route/core conditions admit a relaxed
RGB≥20%/temporal≤5% point, including both closed cases on Nestopia.
Offset closed FCE max measured RGB ~19% in that particular
relaxation (not a rigorous universal art impossibility).
Thus actual radial screen-relative projection, static approximations
to changing global rays, and art expressiveness matter. Adding
whole viewpoints cannot be the full-map answer: V26 topology
proves an optimistic 98.37MB full source atlas against 1MiB PRG.

Next bounded experiment: reserve one latent ray ID as a sentinel for
the **actual original global ray at this exact current pose**.
Within the same native ray loop, resolve global geometry for only
those sentinels, and source-local geometric/material profiles for
the other visible portal rays. Maintain original source geometry
and real opening state, global row/plane metadata, bottom-three
floor projection and actual actor occlusion. Do not approximate
the global boundary from a sampled image, do not perform two
complete renders, do not use a temporal fade or move the fixed
spatial acceptance windows. Test source-plane/portal reusable
depth/U strip response as the scalable path, preserving current
exact compaction and sparse anchor representation where measured
necessary. Current worst measured near-gate global logic18,557
cycles (not a budget guarantee for a hybrid); local decode max
14,718 cycles. A whole second renderer is not budgeted; selective
resolver must actually fit with minimum245/aim512 cycle margin.

## Exact rebuild, validation and alternative experiments

Use `adaptivegate/reproduce.sh owner.zip V21_LOCAL.nes
V21_GENERATED_DIRECTORY OUT` from repository root with cc65 and
Python NumPy/scikit-learn/Pillow, after rebuilding the original V21
source artifact with the same owner WAD. This creates no copyrighted
music. It asserts the above exact V28A ROM hash.

The reproducible four slow routes are in `verify/make_slow_routes.py`
from prior exact tour. Native stock-core capture uses root existing
read-only full-RAM frontend and `RAYDUMP`. Use
`verify/selector_check.py` with the generated adaptive state directory,
packed build, stock captures and output path. This proves every
native selected ID and every sparse decoded cache byte. The
`verify/audit_native.py` script captures actual RGB from baseline,
feather, and candidate and labels full movement/transition data;
`--cache` optional preserves exact native captured pixels keyed by
ROM/pad/core/callbacks. `verify/slow_collision.py` tests independent
source impassable and original gate plane crossings. Existing
V27 `verify/gate_occlusion.py` checks stationary actual aperture
disocclusion. `verify/codebook_oracle.py` is diagnostics only:
never use the optimization assignments in ROMs.

Alternative compilers in `src/fullpixel_graph.py` and
`src/fov_factor.py` compile from the same generated V28A/source
state rows. Run fullpixel graph with BLAS3 threads, defaults
lambda2.4 / four sweeps; chain variant `--chain-dp --start-ids
FULLPIXEL/ray-ids.npy --lambda-x 4 --sweeps 2`. FOV compiler
takes chain directory as initial, actual source factor maps,
default lambda3.2 / two rounds. `pack_adaptive.py` packs exact
9-bit rows and optional FOV correction maps. Native A/fullpixel/
chain use `local-render-base.inc`; FOV uses `local-render-fov.inc`
copied to generated build as `local-render.inc`. All experiments
preserve source owner WAD locally and use same physical MMC5.

The actual silent matched three-ROM comparison in user evidence is
1,257 native callbacks at 60.10Hz (20.92s, disclosed travel cuts),
not a source geometry illustration or a speed claim.
