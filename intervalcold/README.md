# V37: compiled physical visibility intervals and independent native PRG window

**Bounded first-gate research only, NOT qualified 60 Hz.** V31G remains
the full playable fallback. V36 retained. No main merge. Same ordinary
MMC5, 1 MiB PRG/256 KiB CHR, 2 KiB internal CPU RAM, 1 KiB ExRAM,
native original controller/game play, actual emulators. No added
hardware or RAM, no host-generated views, no soundtrack. Physical
console not tested. Input game art/geometry exclusively from owner's WAD.

## Hardware-first changes

V36 established the actual original full-Hangar hard stage limit:
render+expand <=11,453 cycles to retain >=245 cycle reserve (aim 512).
Measured NTSC native refresh 60.0988139 Hz, approx29,780.5 cycles/frame.
The 2A03 does not have a GPU or DMA for arbitrary scene pixels.
[MMC5 documented PRG mode3](https://www.nesdev.org/wiki/MMC5) maps
four independent 8 KiB windows; [cycle chart](https://www.nesdev.org/wiki/Cycle_reference_chart),
[PPU scrolling](https://www.nesdev.org/wiki/PPU_scrolling),
[PPU rendering](https://www.nesdev.org/wiki/PPU_rendering), and
[8-bit multiply](https://www.nesdev.org/wiki/8-bit_Multiply)
give the native constraints. V36's verified sprite-0 blank and
original NMI/PPU restore unchanged in behavior. No speculative
mid-render ExRAM/VRAM writes. See hardwarecolumn/README.md.

### 1. Source visibility intervals, not pose images

Keep V36's actual source geometry 8-unit anchor and representative
forward cosine .928 (the inherited approximate physical visibility
paths); same 17,682 native column IDs and CHR patterns. Source material
U/depth at actual unsnapped player coordinates, original geometry
door state and absolute half-angle. No route-dependent training or
full view cache. Source interval compiler examines each 8x8 unit
anchor's entire integer subcell domain, exact current source line
normal bounds, compatible actual screen ray parity/cosine range,
all source absolute half-angles and both door states. If every
reachable depth band maps to identical material selector rows, it
compiles the dependency as U-only (or constant). Other records retain
actual live U/depth lookup. All 35,699 physically specialized rays
out of393,216 anchor/door/angle states use exactly the original V36
selector function. No claim each source texel is exact: V36
secondary/profile and path approximations remain.

Split RLE into 128-half-angle quadrants, deduplicating shorter native
paths. Store direct physical bank/pointer with interval endpoint.
Fused native loop directly consumes geometry interval per screen ray,
not gather32 rays then rescan/group. Specialized records:
2,122 distinct paths,31,957 runs,2,864 material records.
Generic dependency-only compiler 2,074 paths,29,444 runs,2,344
records. Actual specialized record bytes121,357; direct quadrant
path bytes144,804; directory9,216. Result663,552 allocated bytes
(vs V36 745,472) and fewer misses. Mode counts in compiler.json.
Exact warm cache requires identical actual player position/door
and absolute world half-angle, with original radial art band check
unless compiler proved invariant over all compatible forward
cosines. Cold path avoids warm probes/fills and invalidates cache.
No enlargement of 512B angular cache.

### 2. Exploit independently mapped native C000

V36 used 8000 for renderer code, A000 for data, C000/E000 fixed
for game. NMI vector originally C163, IRQ C188; both routines require
only 94 bytes (including original PPU commit). Copy actual routine
to unused fixed E000-bank FE00, relocate ONLY the two internal
absolute targets, change NMI/IRQ vectors. Original logic, status
restoration, OAM DMA, PPU commit identical. Mapper mode untouched;
no new interrupt work. Relocation-only control on BOTH stock cores:
1,480/1,480 callback raster and all observed simulation fields
identical; 1,217 RAM hash differences/core exclusively eight stack
byte addresses $01f2..$01f9 from relocated return addresses. No
other RAM change. This is a native independent-window proof, not
a physical console qualification. Every renderer exit restores bank
126 ($FE) to C000 before returning to original gameplay.

Independent window removes conflict between code/data and actual
physical scalar coefficient lookups. Exact scalar signed Q8 U
transfer: round(N*tan/256) mod256 equals
round((N&255)*tan/256) + (N>>8)*tan mod256. Native code selects
live low-normal page from eight banked 8 KiB tables, adds high
term (six small pages), actual live source tangent origin and
phase. 393,216 scalar products exhaustively match integer formula
over N=0..1535, all256 signed half-angle coefficient values. Native
physical ID parity check independently uses actual current source
pose and original multiplier reference. Not a camera-pose table.
The no-LUT variant below uses actual documented MMC5 multiplier.

### 3. Compile actual native interval executable records

Records are real linked 6502 code and compact source material maps
in A000. Entry sets immutable recipe metadata using immediate
operands; per-column selection invokes shared actual U/depth
kernel and absolute-indexed native table load. No per-ray
metadata interpreter/full row staging pass. 2,864 linked native
microprogram records; 5,462 real JSR operands relocated to code
bank. 223,139 bytes programs+maps. Source physical cell transform
bank holds page-aligned Nlo/Nhi/Tlo per real source face and
eleven orientation increment profiles (7,424 bytes); cache exact
orientation delta only for same actual pose. 819,200 bytes allocated
for fast executable/LUT candidate; same mapper/cartridge capacity.
C000 restored after render so original gameplay code runs unchanged.

## Actual native cycle/scene results

Primary same source waypoint route, actual independent native states.
All cycle intervals include cross-refresh work, not just within-frame
difference. Render+expand hard limit11,453.

| Candidate | Median | p95 | Worst | Spilled changed-view jobs |
|---|---:|---:|---:|---:|
| V36 translation |14,392|20,405|34,193|96|
| V37 fused native intervals |13,146|19,361|31,122|70|
| V37 independent scalar LUT |13,067|18,126|29,862|61|
| V37 executable native intervals |12,899|17,819|26,277|60|
| V37 generic sparse plane overlay |16,998|22,037|33,615|649|
| V37 compiled plane scripts |17,951|23,785|35,661|687|
| V37 direct indexed plane scripts |17,951|23,785|35,660|697|

Fast V37 only91/1198 changed primary stages fit full-game hard
budget. First closed stage19,944; first opening25,260. Held-out
median13,296, p95 19,766, max24,480; 22 stages meet hard limit;
76 spills. Not full 60Hz. Real primary57.4278 scene publications/s
(1290/1350 active callbacks), held-out56.1983 (1095/1171). Both
cores exactly same active simulation sequences, 1290/1290 and
1095/1095 OAM frames; all 1,406/1,405 and 1,211/1,210 compared
ticks match respective original G control. Primary moving display
1196 distinct/1197 transitions, hold intervals p50/p95/max 1/1/2;
held-out 1/2/2. Zero unsupported publications. Independent source
collision 44/68 moving segments, zero closed or impassable
linedef crossings and four legitimate gate openings each; min
clearance48/22.5 source units. Geometry approximation retained;
not a full-Hangar combat, hardware or visibility qualification.

Actual physical ID oracle exact 41,280/41,280 primary,35,040/35,040
held-out per core. All upper dictionary bytes and physical mask
correct; physical source tile IDs equal V36 by construction.
Actual native raster decoding exactly matches all 5,772,800
non-sprite audited pixels/core primary (164 poses) and 4,153,600
held-out/core (118 poses). Primary wall RGB MSE713.0/734.5 versus
G1192.7/1172.3, same actual V36 wall art. Prior V36 source wall
temporal and plane error not magically corrected by faster code.

## Exact plane correction, separate slow research controls

V36 full exact combined column/plane cross product did not fit.
V37 factors the original G plane selector separately. 182 actual G
plane profiles, 76 shared 256-direction phase rows in three banks,
one 8 KiB bank of selector/mask info. Category patch only where
physical source and original G agree about being floor or ceiling.
Lower rows15..17 and original floor phase bits handled in real CPU
buffer; upper rows patched in same atomic forced-blank PPU upload.
Source wall selectors untouched. No full merged rendered view cache.

Generic sparse mask patch uses 209 source category masks stored in
unused 16th selector page of the existing upper dictionary group.
Native mask iteration is exact but slow (opening actual publication
23,845.5 cycles; actual max25,355.5), primary scene cadence35.43/
36.01 Hz. Retained as negative timing control.

**Native delta scripts:** Source physical upper plane values/category
and bottom category form only422 templates. Geometry anchor, every
overlapping original G phase, all angles and both compatible G
heading roundings conservatively produce3,275 reachable
template/profile pairs. Of these 715 require zero upper changes;
only364 distinct native patch scripts,9,689 bytes of actual ROM
code. Each changed byte is literal LDA #selector; STA
ExRAM-row,X (7 cycles per byte, X current physical screen column),
RTS. No wall tile writes by scripts. 1,541 group-local template
directory entries (6,676 bytes), exactly resolved sparse profile
bindings12,654 bytes. Replace 64 KiB scalar table with actual
MMC5 multiplier to fit827,392 bytes. Script binding misses counted
as unsupported, never silently accepted.
Opening publication17,046.5 vs23,845.5 generic; max22,683.5.
Overall primary32.58/32.51 Hz, held-out28.46 Hz both cores. Extra
logical plane prep/lookup and renderer costs dominate. Reject for
cadence. Native indexed binding refinement trades 24,576 actual
additional allocated bytes (851,968) for direct local script index
on records of four or more profiles. Opening publication15,124.5,
maximum15,524.5, but primary33.41/33.39 Hz, p95 actual moving hold4
ticks, max27. No overall pass. No further minor tuning.

**Actual correctness:** Compiled-script primary matched completed
views 1168/1146. Common floor tiles70,326/69,580, ceiling
18,514/19,844, zero differences; no physical wall/category changes.
Held-out1002/998 views, floor66,888/66,850, ceiling25,476/25,467,
zero differences, zero physical wall changes. Actual native RGB
recapture verifies these predicted sparse patches, not just CPU
indices: primary5,209,600/5,104,000 and held3,801,600/3,766,400
audited non-sprite pixels, zero reconstruction mismatch.
Generic and direct-indexed negative candidates also tested primary
actual raster exact and common plane selectors correct.
Per-core matched G world state/OAM exact for completed compared
ticks; slow variants diverge in some active dual-core state
sequence alignments (primary script variant1061/1284 exact,
held1090/1090). This is a genuine rejected timing/gameplay
qualification, not promoted from per-core art correctness. V31G and fast V37
remain separate. All plane variants miss native full-game hard budget.

## Decision

The larger improvement is not a new texture fit: native hardware
independent PRG access, compact physical dependency compiler,
linked executable material intervals and exact sparse plane
delta code. Fast V37 improves native cadence/peak but still fails.
Exact plane patch fit found where full column merge did not fit;
it is much too slow. Preserve all controls. Next plausible
architecture should execute multiple rays within one actual
physical visibility interval as a single native batch (not
per-ray indirect entry), reduce cold physical face/geometry
program changes with conservative world interval boundaries and
share exact plane binding at the same geometric run rather than
doing separate every-ray old profile lookup. Preserve independently
verified source pose/multiplier/selector checks, exact gameplay
and 60Hz hard full panel; no more cache or full-view atlas claims.

## Reproduce

Earlier V30/V31G/V34/V35/V36 source-only work generates required
input data from owner's WAD. Run intervalcold/reproduce.sh from repo
root with prior generated input directories (usage in script).
cc65, NumPy and stock-core native observer tooling as previously
documented. intervalcold/verify/qualify.sh performs primary and
held-out exact physical/source/plane audit; supply generated input
dirs via named environment variables in script. Private raw proof
contains actual native controller streams, ROMs, RAM/cycle
traces, and silent native footage. Fresh independent build:
635/635 generated/ROM/build artifacts byte-exact across six
architectures and relocation-only control (seven final ROMs).
Frozen SHA and metrics in evidence. No raw WAD, audio or generated
proprietary game assets in source Git.
