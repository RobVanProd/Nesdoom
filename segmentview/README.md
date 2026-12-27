# V34 — real bounded physical segment/portal renderer, not promoted

Parent: V33 source-only research `9a630eecd984d49b6c566714cd7c13f842c2980c`.
**V31G remains the recommended full-Hangar playable build** (SHA-256
`cf4e3ef41a63d161ef28d66432380e50b5f56cb980b17592bb2ac20ed46f9b3c`).
V34 is an actual replacement native renderer, not another shadow probe.
It delivers an important **near-wall native visual improvement** on
the original source first-gate corridor, but fails the timing, broad
mid/far/temporal and plane-preservation gates. It is not a new
qualified 60-fps port or a whole-Hangar replacement.

## Physical representation

Same standard passive MMC5 cartridge: 1 MiB PRG ROM, 256 KiB CHR ROM,
1 KiB ExRAM, unchanged 2A03/PPU and genuine NES native timing.
Unchanged CHR and existing shared row pattern library, original
physics/door interaction/actor+pickup data and gameplay code. The
source geometry-ray-cache render and expansion calls are genuinely
bypassed. This test reclaims old geometry-cache PRG banks14..108,
not additional memory/hardware. Actual title and HUD unchanged;
PPU uploads real selector bytes during the original forced-blank
interval. All camera/game motion native, no host-injected rendering
or prerecorded images. Source original geometry/art uses only the
owner's privately supplied WAD. No music, external original assets
or physical cartridge qualification.

Bounded 24 source-native cells in rectangle x-index71..76,
y-index13..16, source sectors3/4/0 original first door. The test
relocates spawn to (world1520,-2480), yaw0, inside the authentic
corridor. The original V31G comparison ROM has exactly the same
relocated spawn. Outside these supported cells there is an explicit
unqualified plane-only fallback, not old view images or the original
full level. No supported-area exception in final long replay.

### Independent geometric reference

The source physical BSP contains 236 original nodes, 237 subsectors,
732 physical clipped SEGS (566 axis aligned) across475 original
linedefs. New independent source segment renderer traverses real
BSP front-to-back, projects finite endpoints once, clips angular
span, processes only touched columns, follows actual source sector
and vertical floor/ceiling/portal clipping. Compare to earlier
independent scalar original-linedef source oracle on1,264 held
all-32-column source poses, 40,448 actual source rays, 529,605 wall
row centers:

- Full BSP exact original wall section 524,499/529,605 (99.04%);
  99.95% wall-mask pixel-row agreement. Exact matched section U/V
  computed continuously from source physical line.
- PVS sector/sidedef topology from1,000,162 real source geometric
  rays includes every traversed portal, not only opaque wall
  surfaces. 4,479 sector/sidedef pairs. Median candidate physical
  SEG count732→111 (p95 142), actual wall section match519,926
  (98.17%). Front-to-back BSP order chosen from same physical cell
  center with actual unsnapped ray improves cost predictability but
  loses source identity further (516,835,97.59%). Door sector
  conservative adjacent-sector union therefore needed.
- Source actual axis-only physical replacement is unacceptable:
  only319,261/529,605 wall rows match (60.28%).
  Actual segment diagonals must not be dropped.

The actual native renderer uses a conservative source topology
list of72 local potentially visible physical SEGS, all11 source
orientations, real sector and door state, physical angular interval
bounds for the whole source cell, actual subcell source tangent and
normal coordinate transform, half-heading geometric projection
coefficients, explicit finite segment membership, and native
vertical clipping. It does **not** use the exact source BSP order
at every subcell or an exact all-level source PVS. True source
geometry available independently for validation.

### Native architecture evolution

- Initial direct native source SEG/portal rasterizer processed
  source faces front-to-back and composed all native row selectors
  into internal RAM before native direct upload. Actual boot and
  controller geometry, but moving source render cost ~109k+
  cycles even for close closed door; open ~286k. Failed.
- Factored actual cell-local physical SEG transform records from
  conservative angular candidate list. 9,638 angle-list entries
  for384 physical cell/direction buckets no longer duplicate full
  32-byte segment records. 1,689 physical transform records
  54,048 bytes plus 28,914 bytes interval lists, versus308,416
  duplicated record bytes. Culling before record copy, close all
  columns early, reusing only *exact unchanged real camera pose*.
  Still expensive; preserves visible state but not deadline.
- Directly publish a full opaque wall strip when it covers all
 18 rows, avoiding duplicate upper-selector RAM composition.
  Geometric proof from real finite extreme rays and physical
  source section heights; accepted whole-wall group direct native
  U calculation in signed local plane coordinates. Constant
  art depth-band fast group first closed gate render+expand9,361
  cycles (below11,453 target stage budget), but only23/222
  changed turn ticks under budget and open remains much too slow.
  Not a full native cadence success.
- Final bulk variant clips conservative angular candidate
  envelopes with actual finite endpoint intersections, computes
  real U and radial/forward depth at each physical projected
  column in the opaque group, and advances fully invisible
  portal spans only when every current open row is demonstrably
  inside the conservative source portal vertical interval.
  Actual source texture derived row selectors for49 wall and16
  plane material classes, source-world U phase16, art depth16
  bands, 64 physical projected depth levels. Immutable existing
  CHR; no new art training from native routes. Geometry lookup
  tables are reusable normal-distance/angle arithmetic
  coefficients, not views. Bounded native allocated code/data
  banks95×8 KiB =778,240 bytes; much of material table is still
  over-allocated, cannot claim scalable whole-level memory.

## Actual native result (final bulk ROM)

`d6ccd453199663961c7a439a149a208e4992b99a717dd8047d683276e9141998`.
Matching V31G relocated gate control
`9f44d1025f4e33ec34e9b782e20a8799d8147bf29e09b3d421ccea067c582c46`.
Fresh independent generated source/data and native image rebuild
100 files exact byte-for-byte (including final ROM and control).
Existing full-Hangar V31G unchanged.

Actual pad-only pilot led the source player through closed gate
full turn, use, open gate, both physical door lines151 and152,
full open-side turn, lateral movement and return. Same real pad
stream in both stock cores:4,336 native callbacks/core, actual
world x1520..1600.75, y-2492.75..-2480, all256 headings closed
and all256 open. After known one-frame cold-title offset,
**1,283/1,283 exact active simulation states between cores**.
Original V31G with each candidate's sampled pad inputs replayed
at matched simulation ticks: N1,399/1,399 and F1,398/1,398
exact world states, **1,283/1,283 completed active OAM frames
exact per core**. This verifies original control/collision/door/actor
semantics along this limited replay, not general full-Hangar
qualification. Independent scalar source collision on44 actual
movement segments: no closed-door or impassable source crossings;
four legitimate directed crossings of original gate lines151/152
after opening, verified in both stock cores. Zero unsupported
completed poses. No regression claim for untested full map.
 
### Actual source-aligned native raster, not offline appearance estimate

164 distinct genuine matched simulated poses per core, chosen fixed
stride from1,131 distinct source poses with additional gate event.
Actual stock core output recaptured deterministically and decoded
against real ROM/actual chosen native selectors and CHR; 5,772,800
unoccluded actual pixels per build/core match independently
decoded RGB exactly. Matching control is replayed at equal
*sampled simulation inputs*, not equal wall-clock callbacks. Actual
candidate and control OAM masked together; physical source reference
at true unsnapped position/yaw/door projected independently. Actual
source wall pixels5,207,799 per core, common matched wall5,009,103.

| Actual RGB source error | Nestopia G→V34 | FCEuMM G→V34 |
| --- | ---: | ---: |
| All source pixels | 1221.7→876.5 (-28.3%) | 1144.7→870.6 (-23.9%) |
| Source wall | 1192.7→802.9 (-32.7%) | 1172.3→788.6 (-32.7%) |
| Common matched wall | 1108.8→756.0 (-31.8%) | 1115.2→753.1 (-32.5%) |
| Near source wall (<128u) | 1203.8→691.2 (-42.6%) | 1161.7→689.3 (-40.7%) |
| Mid source wall (128..320u) | 1061.0→1194.6 (+12.6%, fail) | 1214.7→1163.6 (-4.2%) |
| Far source wall (>=320u) | 1329.6→1407.5 (+5.9%, fail) |1219.0→1269.1 (+4.1%, fail) |
| Common matched source floor |1465.7→1273.9|635.6→1087.0 (+71.0%, fail)|
| Common matched source ceiling |1269.7→1149.7|888.7→865.5|

Common matched wall luma feature correlation .015→.050/.051
(native real source feature gain but still low). Source wall category
accuracy increases5,053,679→5,141,517 /5,207,799; overall source
category accuracy falls5,583,543→5,458,387 /5,772,800. On actual
matched floor/ceiling respectively156,088 and25,277 native RGB
pixels changed; prior exact plane-selector requirement **fails**.
Most audited wall pixels near the player; overall wall gain must not
hide far/mid controls. Source wall temporal error **worsens**
489.4→632.2 N /520.7→639.4 F; source-matched wall temporal
466.6→604.3 /500.4→614.4. Actual new art still has coarse 8px
repeated patterns, incorrect chromatic blocks/plane differences,
source depth quantization, visible movement discontinuities.
No assertion of visually faithful original Doom or no-pop result.

### Actual publication capacity

The live physical replacement does not qualify real-time. Long
route both stock cores:1,283 completed active publications over
4,216 active native refresh callbacks (18.289Hz active publication,
not 60Hz). All1,198 actual completed moving scene transitions
visually distinct, but median3/p95 9/max11 real native refresh
interval between moving publications. Zero late flag is misleading:
fresh publication deficit actual, input sampled only at simulation
ticks, and NMI/scene updates diverge.

Actual instrumented cycle marker comparisons: within same host
refresh cycle difference exact; multi-refresh jobs count elapsed
native refresh at29780.5 NTSC CPU cycles ±one clock/crossing.
Original V31G observed full-level hard render+expand11,054 cycles
plus399 allowed overhead=11,453, protecting245 reserve.
Final long changed-view render+expand median51,707 /p95 247,754
/max295,642 cycles;1,056 of1,199 changed render iterations spill
beyond starting refresh (including publication). First close full
opaque V34 bulk view12,845 cycles render+expand, older constant
depth-group9,361; first open gate~234,683 render+expand. The
native V34 bulk group 0/1,199 changed views satisfy11,453 hard
stage budget. At single-face gate closed, actual one callback
is possible due other bounded scene work being cheap, not a
general native deadline pass. Open gate actual185 source ray
transitions,153 portals. Real general segment clip and row
composition is much too costly when performed per ray and per
portal as implemented. The video preserves all actual hitches.

## Decision and next architecture

Do not merge. V31G remains exact source-collision/gameplay/plane
qualified full-Hangar fallback. This is nevertheless a materially
different native architecture and validated visible near-wall
improvement. Source physics/BSP, world U and source geometry can
be rendered rather than using coarse view/phase cache. The
necessary next design is **physical visibility/portal-path
compression and batched span publication**, not more arithmetic
micro-tuning or more view images: represent conservative actual
world visible surfaces/portal opening intervals and source sector
plane bounds, avoid walking invisible portal steps separately
per ray, project physically visible spans only and synthesize
coherent shared source texture U/V/depth. Preserve V31G plane
selection exactly or independently qualify replacement in both
cores; require temporal and mid/far gates, full native budget
and full prior gameplay/OAM/collision checks. Actual source
geometry and capacity estimates in evidence limit any claim of
full-level scalability.

## Reproduce / private deliverables

Source-only code/evidence, private user-owned WAD required. No
original WAD, proprietary generated art, ROM or audio/video in
this source tree. Earlier V31G and V33 source toolchain builds
the original native cores/observer, V30 source geometry and V31G
floor dictionary. `reproduce.sh` regenerates actual geometry and
native replacement, bounded pad pilot, native capture and actual
matched-source test. Our private proof separately contains
rejected stage ROMs, final candidate/control, actual pad streams,
raw traces and silent 789-frame native footage (13.13 sec at
actual60.0988Hz refresh; no sped-up scene motion), and matched
native/source reference image. Actual boot, closed/open door,
crossing and lateral/return in the scene, true native misses
retained. Camera source reference panes in the still are visibly
labeled, never presented as NES output.
