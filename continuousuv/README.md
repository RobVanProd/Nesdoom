# V33 — continuous physical wall coordinates, source fidelity bound and native deadline rejection

Parent: V32 source-only research 2959c23afb9dc4d4c8349f22bed4c44d0332c4b2.
**No new playable renderer is promoted. V31G stays the recommended ROM**
(SHA-256 `cf4e3ef41a63d161ef28d66432380e50b5f56cb980b17592bb2ac20ed46f9b3c`).
V33 proves a strong visual *potential* for continuous source-world U/V,
and separately measures why appending even a simplified projection kernel
to V31G misses its hard deadline. The actual V33 native ROMs are shadow
instrumentation controls, not a visually improved game.

Same passive standard MMC5, 1 MiB PRG / 256 KiB CHR / 1 KiB ExRAM,
NTSC 2A03 and PPU. No host-rendered pixels, new mapper accelerator,
pre-recorded route, external asset acquisition, music, or claimed physical
cartridge qualification. Original source data is the owner's privately
provided E1M1 WAD; generated numerical inputs and ROM/image assets are
not checked in. Stock Nestopia/FCEuMM and separate instrumented native
cycle observer produce the runtime evidence.

## 1. Actual physical source wall, not a material phase label

The new source-only oracle records the original linedef, sidedef,
material, visible vertical section, eye height, continuous U/V and depth
at the actual ray midpoint. Crosscheck against the independent existing
source projector:

- 1,000,162 radial tasks / 15,002,430 row samples and 201,344 actual
  viewport tasks / 3,624,192 row samples.
- 14,282,787 actual wall row descriptors; **zero wall mask or material
  discrepancies**, all integer U/V/depth within one source unit (float
  boundary rounding), zero invalid start sectors.
- 475 source linedefs (370 axis-aligned), 648 sidedefs; 296 canonical
  physical primary wall plane/material descriptors (excluding invalid).

For a known source line with point a, normal n, tangent t, actual
player position p and perspective ray r, intersect with

    d = dot(a - p,n) / dot(r,n)
    U = dot(p + d*r - source_texture_anchor,t) + sidedef_offset
    V = texture_top + sidedef_Y - eye - (72 - screenY - 0.5)*d/192

This is continuous world geometry, not interpolation among old view
pictures. In 40,425 held-out true primary wall rays, the old radial
center choice remains the same canonical source surface and physically
valid finite segment on 35,733 (88.393%). Conditional on that actual
identity, p95 center world-U error is 23.039 units; analytic projection
at the true position/direction makes it 0.00000765 units (floating
precision). Direct source analytic self-check max depth error
0.0000874u, U 0.0000305u, V 0.00000763u.

Identity is not free: exact screen-ray center camera with the **same**
door state retains the identical original primary wall section on
36,168/40,425 (89.47%). The remaining rays change real source visibility
or surface; a source line can intersect yet be occluded. A continuous
projection is not itself a complete portal visibility solver.

## 2. Geometry factorization instead of another view atlas

Actual canonical source wall coherence across 805,376 possible
32-column native FOVs: median 4 contiguous wall-plane runs,
p95 11, max 22, versus the earlier loose material/depth grouping.
But a full independent angular identity stream requires 78,671 runs,
236,013 bytes plus 6,292 row refs, no identical whole direction rows.
Even host deflate of the raw identities is 84,750 bytes, not a native
random-access decoder. Raw bitpacked identity is 906,048 bytes.
Only 16,384 spare PRG bytes remain in V31G.

Cyclic visibility sequences alone also don't fit: 2,094 distinct orders,
104,676 data bytes plus order lengths and independent angular boundaries.
Exact joint old-profile/physical-plane pairing needs 32,111 distinct
pairs (minimum 15-bit index, 96,333 bytes at three bytes/pair) and adds
25,340 angular runs. A two-byte source plane per old profile consumes
14,848 bytes but recovers only 46,179 / 160,704 held center directions
(28.74%); the same majority profile recovers the right texture 95.58%.
Texture/shape cannot identify a particular physical plane.

A compact, real source-sector/material potential-visible list is more
promising. The experiment uses original physical section tuples across
source center/gate cases, and a texture/depth prior fitted on complete
training cells only. The lists use 2,119 entries (4,238 bytes at two
bytes per entry, plus pointers/physical descriptors). Actual held-out
per-ray list length median 13, p95 31 **before** the true finite intersection,
source front-face and portal-height tests; typical valid candidates
after those tests 1. The actual per-profile texture hint matches
36,556/40,425. Picking the projected source section nearest the learned
depth prior recovers **35,884/40,425 (88.76%)** exact physical primary
wall sections. 35,892 within 2u source U and same source material.
Exact texture and true depth granted as free oracles recover 39,772
(98.39%), so this is a useful compact geometric restriction but not
a complete correct visibility solver. Required per-ray tests/priority
and complete portal clipping still cost CPU. No source-held colors or
controller routes fit those priors.

## 3. Visual hypothesis: strong source-aligned improvement in the existing dictionary

We sample *original world texture bytes* through that analytic physical
plane at every actual screen pixel, including real perspective U/V/depth
and source lighting. No medoid or brightness fit from V32; no new
dictionary training, view-state atlas or per-screen phase. Existing wall
category stays fixed. When the projected finite primary wall cannot
cover an entire native tile, use V31G instead. This is an optimistic
offline choice of every tile selector, **not a native rendered result**.
Palette-model RGB sampled independently from stock cores.

Same 632 sealed source cells, 483,838 matched wall tiles, 379,305 true
primary-line full projected tiles, 356,026 with exact-screen center
line then actual unsnapped projection:

| Mode (offline) | Nestopia palette RGB MSE | FCEuMM palette RGB MSE | Luma corr N/F |
| --- | ---: | ---: | ---: |
| V31G existing chosen patterns | 1013.9 | 954.0 | .024/.024 |
| True physical section + existing G wall-row dictionary | 736.5 (-27.4%) | 676.7 (-29.1%) | .143/.145 |
| Center physical section + live actual U/V/depth + existing G dictionary | 797.2 (-21.4%) | 735.8 (-22.9%) | .135/.136 |
| True physical section + unlimited 2bpp patterns (impossible free-art oracle) | 623.0 | 582.9 | .383/.383 |

Center physical section + live projection improves near 1206.8→848.2
and1159.3→798.0; mid918.8→777.1 and836.7→695.0; far801.2→734.5
and747.8→680.2. Existing-pattern edge energy increases 5.03→6.70 /
4.53→6.13; luma feature correspondence, not simply flattening. This
substantially exceeds V32's narrow static-phase gain under both palette
models. The input identity is an optimistic exact source center section,
not the approximate PVS candidate or a native algorithm. Selecting
the correct shared tile remains real missing runtime work.

## 4. Fixed-point and perspective span cost before native tile selection

Actual held-out near/mid primary source rays: 24,687; 17,349 axis aligned.
Perfect source identity granted for these. Native rounded angular index
alone creates p95 U error4.20u on axis rows. A 1/4 native-angle signed
Q6 slope approximation gives1.62u p95 where representable (15,812/
24,687 all near-mid rays; 15,472 within2u). The remaining diagonal/
grazing rays still need separate accurate treatment. Signed 16-bit Q8
at quarter-angle has0.985u p95 over17,349 axis rays. Source coordinate
precision is worth correcting before native art selection.

Fresh independent 1,264 all-32-column held-out views (40,448 rays),
true exact original wall section runs, perfect endpoint projection free:

| Max column gap between exact anchors | Median exact projected anchors | p95 anchors | Near/mid U p95 |
| --- | ---:| ---:| ---:|
| 1 | 32 | 32 | 0 |
| 2 | 19 | 24 | .578u |
| 3 | 15 | 21 | 1.426u |
| 4 | 13 | 20 | 2.541u |
| 8 | 10 | 18 | 9.040u |
| Whole wall run endpoints | 8 | 18 | 35.640u |

Thus the true perspective mapping is not a cheap single linear U
gradient per visible wall, especially along grazing/portal boundaries.
Adaptive subdivided projective spans or rational world projection
would be required. These are *free* exact endpoint/visibility samples;
actual arithmetic/rendering must pay for them.

## 5. Actual native 6502 arithmetic and deadline

Two reversible shadow kernels in the actual V31G ROM. The existing
camera/pad/game/geometry/art unchanged in ROM. For an original physical
axis wall, source linedef367 with 256-world-unit texture width, use
actual real player position (integer world units) and a quarter-angle
coefficient LUT, signed Q6 world U. Original texture identity is granted
for free. No wall visibility solver, V/depth output, or actual CHR tile
selection; all tested columns share that one plane to make an optimistic
arithmetic-only workload.

- Quarter-square unsigned products with signed adjustment, real 6502
  arithmetic, native modulo-U exact for all valid slope columns.
  8 KiB spare bank101 and a 16-byte fixed-tail trampoline. True
  world normal distance not folded.
- Factored two-part distance product LUT (approximately 1u low bounded
  floor error), 16 KiB spare banks101/102 and21-byte trampoline.
  For |normal distance|<512u true physical U, larger distances folded
  modulo512 *only for arithmetic workload calibration*, tagged in
  telemetry; not far-world fidelity. 808 evaluated true finite frames
  per core/column variant on the hard controller route. No additional
  cartridge space; this leaves no spare bank for actual descriptors/art.

All 1/4/8/32-column variants on real full hard combat-type1-9 replay
in both stock cores: 1,879 actual evaluated telemetry frames per core
and variant, **15,032 exact independent native arithmetic frame checks
per kernel**, each checks first up to8 U bytes, valid count, and modulo
sum over all projected columns. Sum isn't a full per-column dump for
32, so no claim all 32 byte values individually captured. All eight
ROMs reproduced independently byte-for-byte.

| Shadow calculation | Additional aligned logic cycles median / p95 | Fresh native publication misses/core |
| --- | ---: | ---: |
| Q6 quarter-square 1 | 467 / 479 | 0, hard margin168 cycles |
| Q6 quarter-square 4 | 947 / 995 | 2 (first1725) |
| Q6 quarter-square 8 | 1574 / 1686 | 2 |
| Q6 quarter-square 32 | 4560 / 5535 | 26 (first789) |
| Factored LUT 1 | 462 / 467 | 0, hard margin182 cycles |
| Factored LUT 4 | 774 / 779 | 1 (first1725) |
| Factored LUT 8 | 1193 / 1198 | 2 |
| Factored LUT 32 | 3289 / 3607 | 7 (first1665) |

Only callbacks that still match all world and publication state are
included in incremental cycle statistics. True missed publications
are counted against parent, not merely late flag (which remains zero
even in these failed probes). No useful 60fps claim for failed variants.
Original wall/display/scenery checks match on aligned callbacks, but
Nestopia full-view/frame hashes differ when timing shifts; FCEuMM
aligned full output matches. No genuine visual improvement is rendered.
The measurement includes setup, mapper switch and telemetry, so it
does not prove a universal minimum arithmetic count for all designs.
The probe demonstrates that appending these plausible real kernels
with even free visibility/art already fails our existing gate.
No broader dual-core gameplay/geometry/OAM promotion panel is warranted
for a rejected shadow experiment.

Actual native V31G hard callback1725 consumes 1,152 logic, **8,021
render** (old geometry ray-cache decoding), **3,033 expand**,
2,805 floor,6,161 actor and6,225 publication cycles, margin644. To
retain245-cycle reserve, additive work has only399 cycles there.

## 6. Next design, not another art tuning loop

The promising new path is an alternative **source-sector physical
segment/portal rasterizer** that *replaces* the existing ray-cache
decode and expand, not an appended per-ray projection. Use compact
source-visible line lists/region rejection, screen-space clipped
physical spans, shared source material tile dictionary and actual
world coordinates. A source segment can be projected once for
contiguous columns; accurate nonlinear U and proper portal visibility,
all floor/ceiling categories, and exact collision gameplay semantics
remain essential. A first bounded connected area can compare actual
source line/portal selection and native raster to V31G at same
geometry. Require ≤11,054 existing hard render+expand cycles +399
spare (prefer ≥512 reserve), real near/mid wall RGB ≥20% on held-out
native views and source feature/temporal continuity, no baseline
regression, exact world and floor/ceiling parity, unchanged OAM, zero
missed native publications both full stock-core panels before promotion.
The measured source visual potential is strong; cost and visibility
are the blocker, not a lack of source texture fidelity.

## Reproduce

Reproduce V30 and V31G on Linux using earlier source-only scripts and
owner supplied WAD. Requires NumPy, C++/OpenMP, ca65/ld65 on PATH and
earlier real native core/observer executables. The two probes insert
code only into all-FF spare physical banks and all-FF fixed tail of the
hash-pinned V31G, and redirect its exact genuine renderer JSR. The
original game still executes; arithmetic is not host injected.

    bash continuousuv/reproduce.sh V31G.nes V30_GENERATED V31G_GENERATED V30_SOURCE V31G_SOURCE BASELINE_CAPTURE BASELINE_CYCLES HARD_PAD out-v33

See evidence/ for independently reproducible numerical summaries and
raw validation. Private proof archive contains original native control
ROMs, actual silent same-input captured video and raw traces; no raw
WAD or music. The video shows actual boot and publication-timing
regression on matched input, not source-rendered imagery or a new
playable art feature. V31G remains unchanged.
