# Nesdoom V18 — source-perspective art candidate

A real interactive, reduced E1M1 Hangar cartridge, not a full Doom engine.
Standard MMC5, real 6502/PPU, 1 MiB PRG ROM + 256 KiB CHR ROM + built-in
1 KiB extended attributes. The 256×144 game view and 24px live HUD are
unchanged; the lower black border is still required for timed blank
publication. No new processor, rendered movie, per-frame host input
injection or music/audio. Physical NES cartridge not verified.

V18 follows the user's supplied 34.73-second 30fps visual reference. That
clip shows coherent oblique wall panels, ceiling lights, blue computers,
green pools and a nearly full-height view. It cannot identify the alleged
cartridge/mapper or demonstrate actual hardware input and 60Hz. Its visual
pixels are **not** used in the fit. The original owner-supplied WAD is the
source of all compatible game geometry and textures.

## Changed representation

The previous V17 changed floor color but used only four rough wall
material groups and fixed row-bank medoids. V18 keeps all 6,144 geometric
appearance IDs, collision, source gate ordering, state records, whole
controller/physics/actor behavior, live floor selector bytes and lower
three appearance rows. It learns **both the actual reusable 8x8 pattern
and which pattern/palette each source perspective strip selects**, for
top 15 rows. The final offline structured source-medoid fit promotes
actual visible texture edges, not pixel-error-only averages. Two earlier
mean-oriented attempts were rejected for excessive smoothing.

Source fit uses 37,148 actual original-WAD rays in 2,521 disjoint training
cells and 11,096 rays from 625 held-out cells. 539,672 fitting and 161,459
held-out geometry-matched 8x8 patches were collected. No recorded gameplay
route, third-party video reference image or complete image sequence goes
into ROM. Top 15 immutable appearance-table pages and native CHR patterns
change; the only runtime instruction bytes changed are three immediate
palette operands ($07/$17/$27 warm ramp), same instructions and cycles.
Actual palette values measured with both stock cores.

## Results

- Original V17 SHA-256
  ab7362e3340566dafb6fa172a9785091c6af060761656c526bd622c8dffbe556;
  V18 1,310,736-byte candidate SHA-256
  9b51339633ad3f70c9ee39f8c3aeb6f4209d3e5a4f08ac796c9106a227b39e6f.
- **146,824 actual native callbacks** using 23 controller streams twice,
  unmodified Nestopia UE d071ee07c39b5501bb7de5122beae05e11649fc6 and
  FCEUmm b931a1e327064cd62df9f46ef9263172b8f58ef5. All active simulation/
  publication/NMI counters agree, zero observed late ticks. 140,872
  corresponding non-title callbacks reproduce exact V17 game world,
  OAM, item/actor/HUD state. 50,568 player movement segments, 576 legal
  pursuit edges, 6,912 physical actor substeps, 350 actual shots,
  60 confirmed hits, zero tested source wall/closed gate crossings,
  source-blocked shots, actor/OAM/marker/clearance violations.
- Independent native actual RGB audit: 237 unsnapped route poses per
  core, 89,223 common source-wall tiles per core. Nestopia actual wall
  raw RGB MSE **2400.85→1620.53**, gradient MSE **797.40→251.39**;
  FCEUmm **2329.58→1689.96**, gradient **608.65→237.80**.
  Wall edge energy shifts toward source rather than disappearing:
  Nestopia 22.04→9.39 vs source 7.30; FCEUmm 17.77→8.80.
  Common source-floor hue matches are unchanged on both (95.71% and
  92.94%, separate core RGB decoders). Ceiling RGB and gradient scores
  improve, but local structure correlation falls; ceiling is not solved.
- Source-heldout offline wall patch RGB MSE 3029.75→1224.20,
  gradient MSE 1802.27→400.60, actual edge energy 36.93→10.65 versus
  source 14.47. Earlier means drove edge energy near 1–2 and were
  not promoted. V18 is a measured art improvement, **not a claim
  that the output matches the video's high-quality 3D surfaces**.
  The matched actual source/native gallery exposes residual blue
  computer wall identity and large panel perspective differences.
- Actual selected immutable CHR and RGB raster proof: 14,570,496 exact
  held-out pixels per independent core, excluding sprites and live
  floor. One fixed previous-callback presentation lag, no per-frame
  convenient alignment. Minimum prepublication margin **63 CPU cycles**,
  five instrumented stress/route runs, max publication 7,094 cycles.
  V16 remains the broader-margin 448-cycle fallback. Actual distinct
  scenery on 53,903/61,941 moving/turning callbacks per core (~87%);
  native 60.09881390 Hz publication is not every RGB frame distinct.

## Build and controls

Bring your own legal source DOOM1.WAD or owner's supplied zip. WAD SHA-256
1d7d43be501e67d927e415e0b8f3e29c3bf33075e859721816f652a526cac771.
Run make v18 WAD=/path/to/DOOM1.WAD with cc65, C++ compiler, Python
NumPy/SciPy/Pillow/scikit-learn (tested sklearn 1.8.0). Ordinary
make still builds V17. The source repo deliberately excludes ROM,
WAD, art arrays, native private image/video, and copyrighted music.
The private proof contains reproducible actual pad/trace and observed
visual evidence. Start begins/restarts, D-pad forward/back or turn,
A fires, B opens usable doors.

Reduced engine has E1M1 geometry, 12 selected local pursuing monsters,
23 reachable pickups, multi-hit combat, one visible most-recent corpse,
source-linked HUD. No full DOS WAD engine/all maps/weapons/AI, pixel-perfect
source imagery, unbounded controller or physical-cartridge proof.
