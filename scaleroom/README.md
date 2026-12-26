# V26 — connected source-corridor scaling proof

A separate larger bounded, static E1M1 room/corridor native prototype;
parent V25 commit `02e964b3db91f77fd5c569047794c0d49178a883`.
V21 is still the separate full-Hangar combat demake. All controls,
turn/reverse/reset and physical position are live; actual source
geometry, closed source doors, no actors or full-game engine claim.
No soundtrack, original DOS code execution, host drawing, frame
movie playback or custom hardware. Not physically cartridge-tested.

## Larger actual connected source world

Old physical footprint all 1700 legal 2-unit cells retained **exactly**.
Bounds extended north, original full width retained in previous room,
narrower declared corridor added toward source linedef portal into
sector37; no artificial wall inserted in original legal footprint.
**4808 legal connected cells (2.828× V25)**, 4235 in sector38,
153 in sector40, 420 in genuinely open connected sector37.
The latter has original floor −8u vs room0: true source portal
and source camera eye height from selected source sector. Static
2-D native movement and source clearance, not a full Doom physics
simulation. Check impassable linedefs and original source floor
steps >24u/headroom<56u, endpoint clearance≥14.5u. Declared
corridor bounds are artificial research scope; no claim of all
adjacent sectors, rooms or original Hangar.

## Native spatial scaling architecture and rate limits

Standard MMC5 **1MiB PRG ROM, 256KiB CHR ROM, 1KiB ExRAM** unchanged.
Native 224×144 visible scene in 256×240 raster, original real opaque
borders and safe sprite-zero timing. V25 6128→8162 source view states,
1.33× count for 2.83× legal area. All 67 old ordinary-yaw source
medoids retained with coordinates translated by new origin; 28
additional medoids from geometry-only spatial coverage. Old ordinary
nearest source mean error4.18u exactly unchanged; new area8.15u,
worst17.2u. Eight movement-axis keys use true longitudinal depth
at every legal cell. Denser old-region cardinal4/diagonal6 lane
intervals, new cardinal12/diagonal14. Old mean lateral2.0/4.65u
vs V25 1.36–1.39/2.98u; new5.43–6.23/11.0u. Source sector
and contiguous cross-section runs make selection correct within
stated spatial proxy; lateral and nonaxis room motion is not
globally continuous or full precision.

Replace dense 16-bit per-cell anchor maps (a scaled 8960-cell
rectangular grid would use17,920 bytes per orientation pair
before camera tables) with geometry runs: legal lateral interval,
first canonical lane, spacing, rank, clamp and contiguous source
positions. Four native axis banks4527–4892 bytes including camera
locations/gains; ordinary medoid map 998 row runs,5738 bytes total.
Native physical legality bitset1120 bytes rather than dense grid.
All source state and physical collision data generated only from
owner-supplied WAD.

Visual codec: **103 independent state-index banks** and 18 shared
dictionary banks, 41 larger 4×2 and 62 small 2×2 block neighborhoods;
separate ordinary MMC5 8KiB PRG mapping for index and dictionary,
decoder moved into fixed 6502 code. 840,686 logical index bytes +
147,456 dictionary =988,142, 991,232 actual view/dictionary PRG
bytes (3090 padding) plus five metadata and fixed bank. No custom
processor. CHR is exact V25/V24/V23 original art codebook. Shared
codewords are legal source native selector patterns, chosen from
whole geometry set, not a movement path. Direct expanded source
native codebook weighted RGB error136.06→163.16 after compression
(~20% overhead); do not equate this weighted expanded-area value
with an unchanged visual target across the different region.

Scalability limitation explicitly measured: using original V25
spatial lane density over this connected extension requires
11,182 source axis states **before** ordinary angles (V26 can hold
at most8192 source states). If ordinary medoid density were also
kept at old ~67/1700 physical cells, total ~17k explicit states,
far beyond fixed memory. Exact per-page local palette coding
on V25 actual region index bytes saves only ~5.8% best even
spatially reordered, not sufficient (offline size bound, not
native decode). V26 reduces bytes/view from120 to103 by denser
dictionary sharing, plus compact lookup, but must reduce spatial
sampling density. Full-Hangar camera atlas still impractical:
3146×40 view keys ×103 bytes each ≈12.96MB indices before
dictionary, not 1MiB. Future work should replace whole-state
indices with world-coherent source surface/depth regional
factors, not add more independent full views.

## Native evidence

9 actual controller streams ×2 independent cores, 15,288 callbacks,
15,225 active. 5,300 physical movement segments; independent minimum
swept source wall clearance16u; 112 authentic source-linedef stops,
106 outer grid stops,1158 separately reported declared corridor
scope stops. Zero wall crossings/missed native publications.
22 controller resets, max8 sprites per scanline. 16 genuine
38→37 open sector transfers, 16 back, 1014 active callbacks
inside sector37. Exact previous V25 physical movement/turn/input
parity across old-footprint legacy controls (grid y shifted112,
world unchanged). Native banked selector reconstruction independently
matches ROM and actual CPU buffer, correct native CHR/PPU
RGB13,617,216 held-out pixels per core, zero wrong opaque border
or lower marker pixels. Instrumented stress3052 active callbacks,
max logic/source select/decode7138 CPU cycles (V25 7069),
minimum14,768 remaining cycles until safe forced blank,
4631 attribute upload, completion≤27193 cycles (unchanged),
zero late. NTSC60.098814Hz actual core output.

| Motion control | Actual moving ticks | Distinct native scene |
|--|--:|--:|
| Legacy cardinal |144|144|
| Legacy diagonal |80|80|
| Legacy offset |29|29|
| Portal traversal/reverse |272|272|
| Far sector turn route movement |240|240|
| Connector diagonal route movement |245|245|

All 1184 legacy stationary turn ticks remain genuinely distinct.
Far adjacent source sector37 full stationary turn255/256; connector
turn62/64. Oblique nonaxis general movement still can hold;
stress includes real repeated images. Source independently
projected at over 1100 exact physical camera poses/angles.
Actual old-region source fidelity is **not unchanged** even though
camera cadence, collision and world positions are unchanged:
Nestopia legacy turn source RGB MSE216→234, cardinal movement
112→123, diagonal296→324, offset123→127; selected mixed offset
turn278→327 (FCE often corroborates, some errors rise ~22%).
Source temporal correlation on old diagonal .649→.560;
cardinal .388→.325; offset .293→.299. Other old turns also lose
some source correlation. Prior V25 is the more detailed
original room fallback.

New real connector source motion correlation .516–.603,
adjacent sector37 movement .655–.797 across tested controls;
all real moving ticks in portal/far-turn/connector diagonal
routes visually distinct. Far-sector turning source correlation
.405/.409. This is measured depth motion, not a novelty-only
counter. A turn at the south end of the portal-return path
remains visually poor against exact source (RGB MSE ~1098–1221,
correlation ~.095), and non-axis temporal transfer/pop remains.
Thus **larger region works under real native deadlines and
collision, with disclosed loss in old art fidelity**; not an
unchanged-fidelity delivery, full-Hangar replacement or proof
of arbitrary-pose universal perspective.

V25b partial-view transfer approach was tested and rejected before
this scaled candidate; see `evidence/V25b-rejection.md` (the pop
moved outward and mixed block seams worsened).

## Reproduce

Owner must supply authorized DOOM1.WAD or supplied doom-box.zip;
no WAD, generated ROM, CHR, source art or music included in Git.
Use Python NumPy/Pillow/scikit-learn/SciPy and standard cc65, same
core harness/tooling as V25. From repo root:
```sh
scaleroom/build.sh owner.zip /tmp/v26
# OR using already reproduced exact V25 source build:
scaleroom/build.sh owner.zip /tmp/v26 /tmp/v25
python scaleroom/verify/route_inputs.py /tmp/v26-inputs
```
ROM SHA256 `25c6d207d5340736bd62de8a7bb6c5060f1bfc48a1e22fabdba3a6556d1f6e91`.
Native test harnesses normal D-pad bytes, CSV and full RAM dump.
Use `<run>/captures` for V26, `<run>/v25-controls` for legacy
paired V25 traces/RGB. Source independent scalar oracle:
```sh
python scaleroom/verify/native_qualification.py owner.zip /tmp/v26 <run>/captures /tmp/v26/Nesdoom-v26-connected-corridor.nes --lateral
python scaleroom/verify/raster_audit.py /tmp/v26/Nesdoom-v26-connected-corridor.nes <run>/captures /tmp/v26 --stride 5
python scaleroom/verify/source_motion.py owner.zip /tmp/v26 <run>
python scaleroom/verify/cycle_summary.py <run>/captures
```
Complete source/controller/native evidence archived with original
proof. Both comparison and standalone videos use actual emulator
framebuffers at native rate, nearest-neighbor enlargements and
captions outside raster; no original music.
