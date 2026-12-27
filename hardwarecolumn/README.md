# V36: native hardware-direct column publication

**Research result, NOT a qualified 60 Hz game.** Replaces the previous
ray/profile expansion and upper tile upload in one bounded first-gate
test (24 source cells). Full playable V31G and V35 exact common-plane
experimental variant are preserved. No production merge. Original
owner-supplied shareware WAD needed only to regenerate descriptors and
existing art. Runtime arbitrary input, real stock MMC5/6502 code, no
stored screen views, additional accelerator or soundtrack. Emulators
only; no physical cartridge/console test.

## Hardware budget

| Native resource | Consequence |
|---|---|
| 2A03 1.789773 MHz, about 29,780.5 CPU cycles/NTSC frame | Original full-game timing is not a disposable rendering budget. |
| 2C02 341 PPU clocks/scanline, 262 NTSC scanlines, 3 PPU clocks/CPU cycle | Approximately 2,273.3 CPU cycles from NMI to rendering: not enough for arbitrary full display uploads. |
| NES CPU 2 KiB internal RAM | Reuse only the 512 bytes formerly used for upper-column staging; no extra RAM. |
| Nametable 32 x 30 cells, 8 x 8 pixels, 2 KiB CIRAM | Existing fixed tile indices retained; geometry does not rewrite full nametables. |
| MMC5 extended attributes: 1 KiB ExRAM, per-cell 6-bit CHR page and 2-bit palette; global high CHR page | 32 x 18 scene selectors (576 bytes). Same 1 MiB PRG + 256 KiB CHR and mapper. |
| MMC5 unsigned 8 x 8 multiply at $5205/$5206 | Compose signed Q8 texture-U product from three unsigned partial products; calculate depth in logarithmic art-band space. |
| Rendering-memory writes restricted; OAM DMA 513/514 cycles, 8 sprites per scanline | Keep proven sprite-0 forced blank and NMI restore. No new mid-render ExRAM/VRAM writes, OAM expansion or fictitious GPU. |

References: [CPU](https://www.nesdev.org/wiki/CPU),
[cycle reference](https://www.nesdev.org/wiki/Cycle_reference_chart),
[PPU rendering](https://www.nesdev.org/wiki/PPU_rendering),
[nametables](https://www.nesdev.org/wiki/PPU_nametables),
[scrolling](https://www.nesdev.org/wiki/PPU_scrolling),
[PPU registers](https://www.nesdev.org/wiki/PPU_registers),
[MMC5](https://www.nesdev.org/wiki/MMC5),
[8-bit multiplication](https://www.nesdev.org/wiki/8-bit_Multiply).

Unrolled indexed ROM load plus ExRAM absolute store has favorable
8-cycle lower bound per byte with no banking/indexing changes. Copying
480 upper selectors costs at least 3,840 cycles; all 576 cost at least
4,608. Neither fits ordinary vblank. The existing genuine sprite-zero
forced blank below viewport and NMI restore remain essential. Change
the source of upper bytes, not when the PPU may fetch them. Unchanged
column IDs need no upper copy; bottom triples feed original floor.
Original title/status upload and actors/OAM generation remain.

Actual V31G hard prior full-Hangar combat callback1725: logic 1,152;
ray render 8,021; expand 3,033; floor 2,805; actors 6,161; publication
6,225 CPU cycles; measured margin644. Replacement render+expand no
more than 11,453 cycles with existing work to retain >=245 reserve
(aim11,186 for >=512). A bounded quiet room is not a substitute.

### Competing hardware solutions

* **Scroll/scanline tricks:** measure dirty tiles in V35 moving states
  (1,198 per core). Median18 dirty upper columns, p95 30.15; median135
  upper tiles, p95 234. Even optimistic exact whole-tile horizontal
  shift (+/-3, vacated cells counted) leaves median97/p95 167. Door
  opening changes 469/480 upper and 94/96 bottom tiles, shift cannot
  improve it. PPU scroll, MMC5 split/fill, scanline palette/sprites
  cannot synthesize arbitrary independently changing perspective.
* **Live per-row/per-run:** V35 exact common-plane variant retained
  original plane selectors but expensive material/plane work.
  Eliminate repeated 18-byte materialization and dispatch.
* **Sparse exact dirty native publication:** compare complete column
  ID, not 15 separately reconstructed row bytes. Read selectors
  directly from banked ROM by ID, retain unchanged IDs in ExRAM. No
  general per-pixel compare loop.

## Physically keyed shared full-column dictionary

Source geometry at 8-unit anchors and representative forward cosine
.928 (V35 approximation), 512 half-angle visibility paths, two true
door states. Material study samples 4-unit physical coordinates over
bounded area and four source forward cosine groups. No controller
route, camera movie or stored full screen. 6,291,456 geometry samples;
2,767,472 mixed columns, 27,773 unique exact mixed columns. Native
primary visible face uses actual normal distance/tangent origin,
half-angle and forward cosine. Signed rounded Q8 tangent projection
via real MMC5 multiplier and Q4 log-depth tables replaces former
~128 KiB projection tables. Physical key = geometry recipe (ordered
physical wall/plane spans) plus primary U/depth band. Select shared
native tile-column ID from sparsely observed profile combinations.
Secondary faces approximate representative combination; missing phase
uses nearest observed column; clamp depth to recipe range. Not exact
arbitrary source geometry or a full view atlas.

| Source dictionary representation | Mixed sample exact | Selector tiles exact | Columns |
|---|---:|---:|---:|
| Sparse primary key | 82.4801% | 98.4574% | 17,682 |
| Primary+secondary feasibility | 96.4831% | not built natively | not packed |
| 3-bit phase dense | see evidence | 86.61% | 21,006 |
| 2-bit phase dense | see evidence | 77.30% | 13,362 |

Dense4-bit 34,766 columns require 660,554B+154,672 mapping+~149KiB
paths beyond 860,160 bytes reclaimable PRG. Sparse full-phase:
17,682 columns, 70 upper groups, 35x8KiB top banks (two groups
of 256 indexed columns/bank), 7 bottom banks. 2,455 source recipe
IDs, 2,398 unique direct physical records, 1,475 angular RLE records,
41,792 runs. Final actual 91 bank allocation745,472B. Upper strip
payload265,230, bottom53,046, direct physical recipes166,946,
angular paths148,976, angle dir4,608, physical cell transform9,408B.
Separate warm/cold code banks. No added RAM. Native audit independently
reconstructs selected ID from actual unsnapped RAM pose and source
geometry/dictionary.

## Native experiments

| Candidate | Measured result |
|---|---|
| Direct uncached | Expand52 cycles; short-turn median replacement render+expand16,907.5, p95 22,615.2. Cold open31,831. |
| Exact radial cache | Freed512B RAM holds absolute half-angle tags, source recipe and radial material data; invalidate on movement/door. Short-turn median14,549/p95 18,218. |
| Exact complete-column cache | Same actual position, door, absolute half-angle and forward group required. Short-turn median13,284/p95 16,051.5. Cold open39,756.5 worse. |
| Hybrid cold/turn code bank | Native cold on movement/door, exact cached warm rotation. Primary55.738Hz,101 misses. |
| Final translation-aware hybrid | Same anchor/yaw/door consecutive moves reuse physical recipe/exact unchanged material key;17/45 move/door events,336 retained primary keys. Primary55.939Hz (96 misses), held-out55.355Hz(94 misses). |

Measured markers include spills (multi-frame count uses 29,780.5
clocks/refresh). Final primary1,198 changed-view stages, min11,199,
median14,392, p95 20,405.45, max34,192.5, just16/1198 under11,453.
First closed20,374; first open34,192.5. NOT60.10Hz scene update.
V35 fast38.676Hz/35.178Hz primary/held, V35 exact common-plane
34.974/30.566Hz. Real architectural speed gain, not general pass.

Both stock Nestopia/FCEUmm: primary1291/1387 active publications;
held-out1097/1191. Primary1196/1197 distinct completed moving
transitions, held-out1001/1001, moving p50/p95/max interval1/2/2.
Primary256 closed/open headings. Original G exact world state all
1407/1406 compared ticks,1291/1291 OAM frames/core. Held1213/1212
world ticks,1097/1097 OAM/core. Independent exact source collision:
44/68 moving segments, zero illegal walls, four true opened gate
151/152 line crossings each route, min clearance48/22.5 units.
No full-level/physical cartridge/gameplay timing certification.

Primary41,312/41,312 native complete physical IDs/core correct;
619,680/619,680 upper dictionary bytes;41,312/41,312 floor mask
and bottom row15;38,304/38,304 dirty flags.37 predicted depth
clamps. Held35,104 actual columns/core all correct. Same native
CHR, actors, collision/input. Physical path still V35 8u anchor/
representative-cos approximation (prior finite-line miss ~4.18%);
ID identity does not prove exact source visibility. Actual MMC5
multiply verified in selected ID calculation, not exhaustive hardware
test. Zero unsupported completed frames on these routes.

## Actual source RGB

164 audited poses/core; 5,772,800 actual native non-sprite scene
pixels/core decoded exactly from published state. Lower MSE better.

| Source wall RGB MSE | Nestopia | FCEUmm |
|---|---:|---:|
| G |1192.7|1172.3|
| V35 fast |717.6|740.5|
| V36 |713.0|734.5|
| V36 near |678.6|689.7|
| V36 mid |758.9|909.9|
| V36 far |1058.1|936.8|

Wall MSE ~40%/37% better versus G, very similar to V35 fast.
Wall temporal590.4/610.3 vs G489.4/520.7 and V35 596.0/614.8.
No temporal pass. Exact G plane colors not preserved (common matched
floor1315.8/1168.7 vs G1512.1/787.1). Keep V35 common-plane control.
Actual matched gallery uses real emulator RGB, source reference
separate labeled NOT NES. Mainly a speed architecture leap, not a
major visual gain over V35.

**Exact full-column merge with G plane:** 182 reusable G profiles,
76 unique rows,8666 geometry-plane bindings;85,720 conservative
material-column x plane pairs (11,130 unchanged);48,323 exact
merged columns. Raw18-byte selectors869,814B already >860,160
available. Optimistic total1,456,912 before code/dirs. This is a
conservative exact merge layout for this representation, not proof
every compressed method is impossible. Need sparse physical plane
patch or separate factorized publication, not duplicate full atlas.

## Decision

Freeze all five variants; V36 proves world-conditioned native MMC5
multiply, shared complete IDs, dirty direct ROM-to-ExRAM and real
speed. NOT qualified: cold gate/anchor takes up to34.2k replacement
cycles, warm median exceeds hard budget, plane/temporal parity fails.
V31G is playable fallback. Next credible architecture compile cold
visibility/coefficient interval program directly from physical world,
factor near-edge correction from row selectors and test sparse exact
plane patches. Cold cannot rely on earlier visited poses. Require
arbitrary corner/first-open gate/reverse/combat and actual source
texel/plane temporal tests. Full-level and native60 require independent
whole-game panel, not warm averages.

## Reproduce

Regenerate V30/V31G/V34/V35 inputs from their source and owner's WAD.
Run hardwarecolumn/reproduce.sh with prior generated inputs and
cc65/native frontend dependencies. Fresh independent rebuild
matched 4/4 geometry study arrays, 3/3 vocabulary arrays and 492/492
bank/build files across five variants. Final ROM SHA256
04de8d23b187aaa1f321627385c7ab285af14fc2e7109a24489e26aa6ef21c40.
The private proof contains real controller streams/traces, ROMs,
silent actual emulator media, and generated coefficients for local
validation. No raw WAD/proprietary assets/generated ROM/music in Git.
