# V35 — shared physical portal-path programs, actual native improvement; not promoted

Parent: V34 source-only branch `f0713b45042bc1a6d338b3f6e8a0296cb29dd014`.
**V31G remains the qualified full-Hangar playable fallback**
(`cf4e3ef41a63d161ef28d66432380e50b5f56cb980b17592bb2ac20ed46f9b3c`).
V35 is a bounded real native replacement architecture. It approximately
holds the actual world visibility program at 8-world-unit spatial anchors
and computes real physical source wall U/depth using the live player
subcell and actual heading. It is not another full-view image atlas or
another shadow calculation. Source visual error improves materially,
including mid/far walls, and actual scene publication doubles versus V34.
The full original 60 Hz deadline and temporal fidelity gates still fail.

## Hardware, scope and physical geometry

Same standard passive MMC5: 1 MiB PRG ROM, 256 KiB CHR ROM, original
1 KiB ExRAM, native NES 2A03 and PPU. No new cartridge RAM, host renderer,
accelerator, prerecorded route or audio. Original CHR exactly unchanged,
original native input, collision, doors, actor/pickup state, OAM and HUD.
Actual original first gate, source linedefs151/152; supported 24 cells
x71..76/y13..16, source sectors3/4/0, with intentionally relocated spawn
(1520,-2480,yaw0) in both the candidate and V31G control. This is not
whole-Hangar coverage. Outside the supported region the native test has
an explicit unqualified plane-only fallback. Original user-owned WAD
required for regeneration; no source WAD/art/music in this repository.
Both stock emulators independently executed the actual NES code; no
physical console or flash-cart claim.

### Architecture: ordered source portal paths become shared visible programs

`compile_paths.cpp` traces original finite directed source linedefs and
sector connectivity, independently of V34's native BSP order/candidate
loop. Source door state determines closed/open physical geometry. Each
of384 spatial anchors (8u spacing over24 cells) has512 absolute half-angle
source rays and two door states. Four forward-cosine groups independently
probe the vertical visibility plan. Intersections and vertical aperture
clipping generate ordered physical sidedef paths and contiguous source
wall/plane row labels — no colors or pixels. Native initial/fast/overlay
select the single `cos=.928` representative geometry program and true
current yaw. Exact actual native wall material U/depth computed separately.
At the original anchor positions, this single representative geometry
program agrees with the true other representative projection row labels
96.78%,97.77%,97.08% (cos1,.975,.863). This does not prove unsnapped
physical source visibility; its measured limitations are below.

The actual source dataset contains231 distinct ordered portal paths,
3,924 source geometric span programs across all cosine tests, 2,416
geometric programs used at .928 (10 complete single-wall columns plus
2,406 mixed programs),49 distinct visible source sidedef/part wall
identities and25 source-sector plane identities. The half-angle RLE
root dictionary stores 1,475 shared 256-direction geometric records,
42,051 angular runs, with 16 checkpoints per record; actual compressed
angle path bytes149,753. No source image strips/views are encoded in
this dictionary. Material pattern selection uses shared source texture
local U/depth codebooks and existing row CHR,21 used material banks.
Source physical line/local cell transform records9,408 bytes. A genuine
32-column native selection traverses these geometric runs, not repeated
per-column physical portal intersections. Source-facing line coordinates,
physical U origin, actual subcell displacement, signed relative heading,
normal range and the same source perspective projection tables remain
native; geometry row bounds are disclosed approximations.

## Measured architectural alternatives

1. **Initial:** native grouped identical geometric program, physical
   wall U/depth per group, source vertical run paint. Physical visible
   programs genuinely replace scanline portal walks. Actual data/code
   allocation622,592B. Short gate first closed render+expand11,038 cycles;
   first open84,598 vs V34 ~234,683. 375 changed short turn ticks median
   11,658 cycles, p95 32,726. First open dominated by repeated composition.
2. **Fast:** source plane-only base template once per visible geometric
   program; only actual wall intervals are painted dynamically. Physical
   normal/tangent transform cached across different row programs sharing
   a real wall face. Direct opaque strip publication retained. Exact
   interval copy uses suffix sharing by the end row (171 native entry
   points, no per-row countdown). Actual allocation655,360B; short open
   57,020 cycles, short turn median11,951. This is the fastest coherent
   broad candidate. Final actual primary-route timing below.
3. **Face-linked queue diagnostic:** dynamically collect up to four wall
   intervals per ray into linked lists by **actual source face**, shared
   across disparate geometric shape programs; signed physical U/depth
   lookup, exact interval copy. Same655,360B. Uses only existing NES
   internal RAM (including the low128 bytes of the stack page for
   the diagnostic queue). Did not promote or fully qualify this storage
   variant. First open56,721 cycles — essentially no improvement — and
   first closed15,424 vs fast11,578, short turn median15,926. Measured
   extra queue construction and processing defeats the hoped-for gain.
   No claim that this queue is safe generally or a faster design.
4. **Exact common-plane preservation:** independent plane-only factoring
   described below, keeps every source wall selector from fast exactly,
   fixes common old G plane parity. Actual745,472B, no new hardware.
   Additional native cost, not the fastest. Keep both variants private.

## Actual native result

V35 fast ROM SHA-256
`89402cea580520311d219ff6251a719869833379fe0c8f95fbe5d245fe228c4a`.
V35 common-plane ROM
`0d81d3356310f40d55d4dce5203e6e489f75788a8100c6deb8772d3e13ffeb88`.
Same relocated-spawn V31G native control
`9f44d1025f4e33ec34e9b782e20a8799d8147bf29e09b3d421ccea067c582c46`.
Fresh independent regeneration reproduced **372/372 actual files**
including both final ROMs, initial and rejected face-linked ROMs,
source geometry path tables, all physical data banks and actual upload
code. SHA-256 exact, not only visible output.

Actual controller-only primary route goes through full closed turn, use,
original gate151 and152, full open turn, lateral/reverse and return. Same
pad stream for both stock cores of each build. Native state compared at
actual accepted simulation tick (cold title offset of1 between cores),
not misleadingly aligned by elapsed wall clock. Each variant:
1,289/1,289 exact active simulation states between cores, exact matched
V31G active state and OAM at all1,289 completed ticks/core. 1,198 genuine
moving transitions all distinct, closed/open all256 yaw headings, actual x
1520..1600.75, y -2492.75..-2480. Independent source collision on44 movement
segments/core, no closed-door/impassable strict crossings; four legitimate
source door lines crossed and min closed/solid clearance48u. Zero
unsupported completed poses. Actual alternate held-out route further
traversed y -2518.25..-2454.5, uses gate and turns on both sides, with
68 source movement segments, no illegal crossings, four legitimate open
gate crossings, min clearance22.5u, and1,094/1,094 exact active simulation
states/OAM per core/variant. These are bounded route tests, not the
previous full-Hangar/combat panel.

| Native actual cadence | V34 | V35 fast | V35 common-plane |
|---|---:|---:|---:|
| Primary native active publications/sec |18.289|38.676|34.974|
| Actual active callbacks |4,216|2,003|2,215|
| Actual completed publications |1,283|1,289|1,289|
| Moving holds p50/p95/max (native refreshes) |3/9/11|1/3/3|2/3/4|
| Held-out active publications/sec |not measured|35.178|30.566|
| Held-out moving holds p50/p95/max |not measured|2/3/3|2/3/4|

The monitor refreshes at NTSC60.10Hz (FCEuMM60.09982652; Nestopia
60.09881390), but scene publication is **not 60Hz**. The zero late flag
would not establish success; hundreds of actual publications miss the
native callback. Distinct moving scene count is from actual RGB/scene
hashes, not from simulated tick increments alone.

### Actual physical coordinate correctness, limited geometry approximation

Independent actual published native RAM audit of all1,289 primary active
views of fast per core:41,248/41,248 actual selected geometric program
columns match independently generated geometric path index. All640,889
actual physical wall tiles match independently calculated native source
line U/depth profile and actual material strip selector, not a cached
image. No invalid native normal-angle run. The *true unsnapped original
finite linedef* ray test at actual fractional pose is stricter:50,328 of
52,522 source-wall runs intersect the selected actual finite source line;
2,194 (4.18%) do not, from approximate spatial-anchor/path boundaries
and half-angle lattice. Thus not exact visual occlusion even though
physical collision is independently exact on these routes. For the valid
finite lines actual source modulo U median error .917u, p95 5.967u,
max43.463u;16-phase source texture quantization differs14,164/50,328.
Physical art depth-band median error8.36u, p95 112u, max720.66u. Do not
claim exact continuous source image rendering, no wall pop or arbitrary
full-map geometry. Independent future exact endpoint path correction
must remove those miss cases, not hide them with a brighter tile.

### Actual source-aligned native raster improvement

164 distinct common actual poses per core (same1,131 available distinct
live source poses as V34, fixed stride not favorable selection), same
matched owner WAD source reference independently rendered at actual
unsnapped player pose. Actual stock output decoded from real ROM
selector/CHR/palette independently matches **all5,772,800 unoccluded
pixels/build/core**; original render/selector validation and actual OAM
shared mask, no host-only visual claim. Source wall pixels5,207,799/core.

| Native source RGB MSE (lower better) | G N / F | V34 N / F | V35 fast N / F | V35 common-plane N / F |
|---|---:|---:|---:|---:|
| All source pixels |1221.7 /1144.7|876.5 /870.6|780.1 /787.6|800.2 /762.2|
| Source wall |1192.7 /1172.3|802.9 /788.6|717.6 /740.5|722.8 /741.8|
| Near wall <128u |1203.8 /1161.7|691.2 /689.3|682.8 /694.5|687.8 /695.5|
| Mid wall 128..320u |1061.0 /1214.7|1194.6 /1163.6|768.0 /923.8|773.0 /923.8|
| Far wall >=320u |1329.6 /1219.0|1407.5 /1269.1|1059.0 /942.7|1066.9 /951.4|

Fast actual source-wall error −39.8%/−36.8% vs G; near−43.3%/−40.2%,
mid−27.6%/−23.9%, far−20.3%/−22.7%. The source mid/far regressions of
V34 now improve against G in both cores. Common-plane variant also
improves all three wall ranges by >19%. Actual native source category
accuracy5,647,471/5,772,800, versus G5,583,543 and V345,458,387; source
wall category match5,142,915/5,207,799. Native wall selector invariance
between V35 variants below. Source wall metric includes some pixels
where candidate geometry differs and a candidate plane value changes.
Actual common matched wall pixels are exactly unchanged by overlay.

Actual **temporal error still fails**: source-wall temporal MSE G
489.43/520.69, V34 632.22/639.37, fast596.02/614.77,
common-plane600.74/617.64. Mid/far temporal improves versus V34 but does
not beat G consistently. Near-wall temporal not improved. Do not infer
smooth true texture motion merely from all distinct moving publications.
Actual visually coarse 8px patterns remain, including quantized source
hues and high-frequency texture alias; source image fidelity nowhere
near original software DOOM. The native media is honest evidence.

## Source floor/ceiling parity repaired locally without a second atlas

Fast's source plane template used V34 fixed material row selectors, so
actual floor/ceiling visual changes were severe (all74,970 common floor
and7,305 of19,178 common ceiling selectors changed from native G on the
primary route per core). The G profile analysis reproduces exact old
native G physical appearance IDs (41,312/41,312 control ray IDs in
actual primary Nestopia trace): original source cell, exact original
4u phase/central-vs-quadrant state, original rayoff and door state. A naive
fused geometry+old-G plane atlas over all1536 phase anchors and both
half-angle rounding variants would require an optimistic1,002,580 bytes
vs only about860KiB reclaimed PRG, before full packing constraints.
Instead factor only the **existing G plane selectors**, not G wall or
view image:182 reusable exact G plane profiles (including native bottom
floor phase mask),76 unique absolute-angle profile rows,1,265 shared
plane-only base templates and8,666 sparse geometric-program/plane
profile bindings. Median2 possible G plane profiles per geometry
program. Physical V35 wall U/depth and the existing V35 geometric
occupancy are unchanged. A common plane-category tile chooses the exact
old G base selector and, where applicable, the same bottom phase mask;
nonshared plane geometry remains V35. Independent actual full completed
native tile validation in both cores:

| Per core actual matched simulation views | Primary1,289 | Held-out1,094 |
|---|---:|---:|
| Physical wall selectors unchanged fast→overlay |640,889/640,889|527,627/527,627|
| Shared original G floor exact after overlay |74,970/74,970|69,680/69,680|
| Shared original G ceiling exact after overlay |19,178/19,178|26,167/26,167|
| Category and nonshared plane changes after overlay |0|0|

Actual decoded native RGB common matched floor and ceiling differences
on164 audited poses/core **zero**. This solves the requested *common
plane parity* locally, not exact full original source floor visibility or
all-source plane RGB on mismatching geometry. Fast overall floor error
regressed on FCEuMM despite better category accuracy; overlay restores
exact common-plane colors in each core. Other source geometry/color
limits remain. It costs ~90KiB more cartridge allocation and time.

## Actual native capacity, not a 60fps pass

Prior V31G hard full-level observed render+expand11,054 cycles and only
399 spare to retain245-cycle minimum reserve (target11,453). The bounded
source proof region has cheaper non-render work and can occasionally
complete above that hard stage limit; still no full-Hangar 60Hz claim.

| Actual primary changed render+expand CPU cycles | V34 | V35 fast | V35 common-plane |
|---|---:|---:|---:|
| Median |51,707|18,384|24,094|
| p95 |247,754|57,077|69,551|
| Max |295,642|67,713|84,230|
| Changed views at or below hard11,453 |0/1,199|211/1,199|0/1,199|
| Iterations that spill beyond starting refresh |1,056|595|692|
| First actual open-gate render+expand |234,683|57,012|69,545|

Separate actual instrumented fast ROM with native cycle markers on the
same short controller route. Open gate render stage60,324 cycles
(includes marker costs), of which path setup/decode5,363,
24 mixed program/plane base passes17,132,48 actual physical profile
passes21,792,47 mixed wall interval copies8,193, opaque bottom copy89,
unattributed7,756. Closed near render11,638, path setup/decode4,624,
physical profiles4,134, opaque copy1,887. Cross-refresh cycle estimates
use actual elapsed native refresh at29780.5 NTSC cycles ± one clock per
crossing; within refresh direct cycle measurements. Instrumentation is a
diagnostic separate from final ROMs. Even granting profile and wall-copy
for free would leave ~30k cycles in the current open design. Further
minor U arithmetic tuning alone is not the answer.

**Decision:** retain these bounded research builds, no main merge. The
next credible architecture is a compact native *source visibility/row
program publication representation* that avoids decoding/copying whole
plane bases and per-run dispatch for each different mixed column. Shared
native column/span programs, sparse tile-changing deltas and direct
source-material strip selection must be **world conditioned**, rather
than a full stored camera-state atlas. Investigate exact physical endpoint
path correction (4.18% finite-line miss), reuse source faces/cached
visibility paths across camera motion and eliminate the current
~17k plane-base work + dispatch before spending more cycles on physical
U. The exact G common-plane factoring can be retained, and both cores
must still prove real source visibility, temporal behavior, all existing
full-Hangar collision/gameplay/OAM and native timing before promotion.

## Reproduction and private deliverables

Use the earlier V31G and V34 source-only build instructions and original
owner-supplied WAD to regenerate the input source textures, V34 geometry,
actual data banks and labels. With cc65, Python/NumPy, C++/OpenMP and
previous stock native frontends available, run:

```
bash portalbatch/reproduce.sh OWNER_WAD V31G.nes V30_GENERATED V31G_GENERATED SOURCE_TEXTURES V34_ROOT V34_NATIVE_DATA out-v35
```

The physical source path compiler and actual native renderer are included
for all four tested candidates. `verify/plane_bound.py` and
`verify/plane_factor.py` reproduce the two representation capacity studies
from the recorded earlier local generation layout. `verify/profile_breakdown.py`
parses the actual separate diagnostic's short gate cycle-marker trace.
The existing source repo contains all native tooling; owner-private
proof ZIP separately includes actual generated ROMs, actual native
traces/controller streams, exact rebuild report, native media, and
matched actual source+V31G+V34+two V35 native visual gallery. No raw WAD
or proprietary source assets or music in Git. No image/movie source is
used by the native renderer. Videos are actual native Nestopia output at
original refresh, real missing publications preserved, only labeled
travel cuts. Fast692 frames11.514s; overlay717 frames11.930s. Source
reference pane in gallery explicitly not NES output.
