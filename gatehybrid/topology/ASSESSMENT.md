# Whole-Hangar scalability — V26 closeout

**Measured conclusion:** the connected 4,808-cell V26 corridor is a
real 2.83× growth in navigable area, but its per-view index atlas is
not an economically scalable full E1M1 renderer. Source geometry and
gameplay physics are tractable; the explicit view-state cardinality
and texture representation dominate the cartridge.

## Actual source topology and rate bound

Read only the owner-provided E1M1 map geometry; exact 2-unit lattice,
BSP source sector assignment, one-sided outer boundaries, 14.5-unit
minimum endpoint wall clearance, step≤24u and headroom≥56u, connected
8-neighbor reachable component from original start. No source art
rendering or ROM generation. All-open is a **physical upper bound**,
not a promise the player can bypass keys/game rules.

| Quantity | Native closed-door source | All 4 source doors raised |
|---|---:|---:|
| Reachable 2u physical cells |173,150|753,872|
| Reachable source sectors |17|68|
| Passable portal linedefs in reachable sectors |31|119|
| Unique adjacent reachable sector pairs |17|71|
| Reachable source samples at 32u spacing |664|2,925|
| Relative area vs V26 |36.0×|156.8×|
| Source camera states at V26 **coarser** new-corridor density |218,068|953,628|
| Direct 576 B/state selector atlas |125.61MB|549.29MB|
| Optimistic 103 B/state shared index +147,456 B dictionary |22.61MB|98.37MB|

That optimistic all-open index budget is **93.8×** 1MiB PRG before
collision/metadata/code/gameplay; using V25's finer camera density
requires 2,711,036 explicit camera states and ~279.38MB (266.4MiB)
of indices+dictionary. This is a direct count of cross-section
source anchor positions at measured regular lane density plus
ordinary yaw medoid density, not an extrapolation from video fps.
The earlier coarse estimate 3146×40 (V21's 32u coarse cells,
different location sampling) ×103≈12.96MB was already over budget,
and doesn't give V26's true 2u longitudinal depth sampling.

The full rectangular physical grid is 2289×1409 (3.225M cells).
A naive global physical bitset is 404,383 bytes, while an optimistic
3-byte sector-run list + row offsets on the actual all-open region
is only **39,637 bytes**. The map's original THINGS/LINEDEFS/
SIDEDEFS/VERTEXES/SEGS/SSECTORS/NODES/SECTORS/REJECT/BLOCKMAP geometry
and metadata totals **55,714 bytes** (475 source linedefs, 85 sectors;
no texture/audio). Sector-local coordinates or banked 16-bit world
positions are necessary; the current 8-bit local grid cannot address
whole-Hangar coordinates at 2u.

## Which architecture next?

**Hybrid, V21 global coarse renderer + a higher-fidelity
portal-local view codec.** V21 already provides actual full-Hangar
constrained gameplay, actor pursuit, items, firing, door use and
deterministic collision. Its 112 raw 8KiB geometry/art banks are
**all occupied**, including 35,699 compressed 8-byte block records,
with 14 other/fixed banks across the 1MiB cartridge. Its 256KiB CHR
layout is distinct from V26's fixed-view tile art. V26 itself fills
essentially all PRG/CHR. Appending the complete V26 ROM to V21 is
not possible on the fixed mapper; bank switching does not create
extra storage. Even 512 high-fi local source states ×103=52,736
index bytes plus a separate full 147,456-byte dictionary takes ~200KB
before metadata. A viable hybrid needs to **replace global ray
work/data where the local view is active** and share existing
material/CHR dictionaries; it cannot be a second full renderer
running alongside V21. Reclaim actual banks, don't count unused
source texture IDs as free graphics memory.

**Generalized source geometry/material representation (preferred
long-term).** Compact source-sector portals and line/plane records
are small relative to an exhaustive view atlas. Precompute local
visibility/portal span topology indexed by source-world region,
separate from source physical state. Runtime projects visible
wall/plane/portal spans with source-relative depth, UV/feature
phase and occlusion, selects reusable native CHR material/edge
codewords and small spatial residuals only at disocclusions.
Do not trace all 475 linedefs for each pixel on the 6502.
Coarse per-region candidate lists, source geometry analytic
projection/lookup and shared local texture dictionaries are viable
testable hypotheses; no proof of full native-time feasibility yet.
The V26 run map demonstrates useful **geometry-scaled** metadata,
but exhaustive view selectors remain the wrong representation.

## Next feasible test: actual first source gate, not another lab atlas

Use original E1M1 door **sector4**, connecting sectors3 and0.
It is the only one of four source door sectors touching the
closed-door start-connected sector set; source door-linedefs
151/152, opening physical headroom from0 to68u. This chooses a
meaningful actual progression transition including closed/open
geometry and portal disocclusion, not a made-up scene.

- Keep V21 global gameplay/physical state intact, use V26 as local
  source-fidelity reference. Replace source ray/profile data for the
  small gate region with a geometry/texture shared representation.
  Before coding, show ≥64KiB (8 PRG banks) reclaimed or an equivalent
  strictly bounded new budget; total standard MMC5 1MiB PRG /256KiB
  CHR, no auxiliary graphics processor. No duplicate atlas/CHR.
- Normal native controller approach, reverse, orthogonal turn,
  near-wall movement, gate closed/open/reset, crossing to other side,
  actors/pickup/door interactions unaffected. Independent source
  linedef collision/portal state audit: closed gate never crossed,
  open gate permits correct safe passage, no crossings through walls.
- Matched exact source-reference poses through gate: ≥20% graded
  actual native RGB MSE reduction over V21 in held-out local views,
  real moving image p95 holds ≤2 ticks in the enhanced region,
  axis/portal-transfer temporal delta error no >5% regression.
  Real material edges/perspective, not pixel changes or pre-rendered
  route. Outside local region, preserve V21 frame/gameplay behavior.
- Both production NES cores, original hard routes plus at least
  20 mixed/portal stress streams, zero late NMI/simulation/publication
  ticks, source crossings or >8 sprites/scanline violations. Actual
  native 60.098814Hz scene publication. Preserve V21's measured
  hard-case minimum245-cycle prepublication margin; aim ≥512 cycles.
- Report exact source geometry/visibility data size and projected
  rate with two further adjacent sectors; reduce bytes per surface
  not per camera sample. If the 64KiB/CPU/quality gate fails, keep
  V21/V26 and publish the measured architecture limit instead of
  masking with another whole-region movie.

This is a bounded engineering recommendation, not a new build.
The measured assessment script and JSON are included separately.
