# Nesdoom V17 — native source-floor colors

**Visual research candidate**, compared with V16 (the robust fallback).
Reduced playable E1M1 engine running entirely on an NTSC NES cartridge
model: real 6502/PPU, standard MMC5, 1 MiB PRG ROM, 256 KiB CHR ROM and
built-in 1 KiB ExRAM extended attributes; no extra processor, host
renderer, prerecorded views or audio. The scene is 256×144 with a live
24px source Doom HUD, and the lower black border is still required for
timed blank publication. This is not the full original Doom engine and
has not been verified on a physical cartridge.

## What changed

Floor color follows the actual source WAD sector and the original flat
mean RGB class (warm, green, blue, neutral), including far floor spans
when an opened source gate changes the selected geometry. The former
heuristic treated several brown flats as green. The first candidate
corrected palette selectors but the floor tiles didn't use the amber ink,
so the real gate floor stayed gray. We rejected that visual-only result.
V17 adds color-conditioned real CHR floor pattern variants and a single
additional row-bank selector lookup on each affected live floor tile.
Neutral floor variants remain intact. Source art is quantized to actual
NES palettes: warm floor transitions now really appear amber; neither
core is claimed to reproduce the original DOS RGB.

The higher material variety initially needed 114 raw banks, beyond the
available 112. Two existing wholly unused all-FF ART banks 4 and 5 now
hold the outer bottom attributes and metadata. Existing ordinary MMC5
banking addresses them; no additional hardware, PRG or CHR capacity.
6144 appearance columns, 1024 phase patches, 320 dense rows and 7296
live descriptor states fit in 112 raw banks, zero spare raw banks. The
held-out static geometry patch error count changes 44113→44114 out of
1,271,700; independently observed live geometry accuracy is unchanged.
No accepted collision, pursuit, item, combat or HUD behavior changes.

## Verified result

- Clean independent build produces the exact 1,310,736-byte ROM SHA-256:
  `ab7362e3340566dafb6fa172a9785091c6af060761656c526bd622c8dffbe556`.
- **146,824 native callbacks**, 23 actual pad streams each on independent
  stock Nestopia UE d071ee07c39b5501bb7de5122beae05e11649fc6
  and FCEUmm b931a1e327064cd62df9f46ef9263172b8f58ef5.
  All active-play NMI, simulation and publication counters agree; zero
  missed ticks in the observed panel at NTSC 60.09881390 Hz.
  140,872 corresponding non-title callbacks across both cores reproduce
  V16's underlying world, OAM, actual item, actor, combat and HUD state.
  The actual image is not identical on every camera tick: measured
  distinct scenery hashes on 53,903/61,941 movement or turning callbacks
  per core (~87%), by actual native RGB, not publication counts.
- Source verification of 1,167 independently sampled unsnapped player
  poses across ten routes: 649,976/672,192 source ray/tile-center geometry
  samples correct in both V16 and V17. Common correctly classified
  floor material selectors improve 71,634→116,929/122,168 (labels only).
- **Actual unobscured source-common floor tile RGB hue class**, independent
  stock-core captures at 307 matched poses and 24,421 floor tiles:
  Nestopia 11,469→23,647 correct (46.96→96.83%);
  FCEUmm 18,569→23,336 (76.04→95.56%). Opened gate-conditioned
  floor 1,702→6,339/6,339 correct on Nestopia; 1,829→6,339 on
  FCEUmm. Both cores classify all 4,637 warm gate tiles correctly after
  the change. Native palette calibrations differ; for example FCEUmm
  still classifies the small green sample differently, and this measurement
  is coarse source hue class, not original-pixel identity.
- Independent actual RGB wall color checks do not regress on average:
  common source wall tile mean RGB MSE 1486.39→1472.23 (Nestopia),
  1636.94→1618.64 (FCEUmm), using a source ray/tile vertical average
  reference, not exact texture reconstruction. 14,570,496 held-out
  static scene pixels per core exactly match the expected real selected
  cartridge patterns, excluding live floor and sprite regions.
  A new death/reset HUD audit matches 7,643,136 held-out actual
  HUD pixels per core; HP99→71→31→0→99 selects the four actual source faces.
- Native qualification again observes 50,568 movement segments,
  576 legal pursuit edges and 6,912 fractional actor substeps across
  the cores, zero tested source-wall/closed-gate crossings, illegal or
  dead movement, actor overlap, clearance, marker or OAM violations;
  all the 23 routes pass, 350 shots, 60 actual hits, 676 corpse-display
  callbacks. OAM never exceeds eight sprites on a scanline. All previous
  pickup, no-clip, miss, blocked pursuit, continuous actor motion,
  multi-hit/health, corpse persistence and reset controls remain.
- **Timing caveat**: a separate instrumented Nestopia observer on five
  stress/tour/combat/death streams found a minimum remaining prepublish
  margin of just **63 CPU cycles** (~35 microseconds), compared with
  V16's 448 cycles, and maximum publication span 7,094 cycles.
  This is a tightly timed visual candidate, not a universal 60 fps
  guarantee. V16 remains the recommended robustness fallback. Physical
  console/cart tests and unrestricted player input are not qualified.

## Scope, controls, build

A conservative source-derived collision field and portal/phase-selected
geometric perspective strips supply live rendering instead of tracing
every ray at runtime. E1M1 Hangar uses the user's supplied source geometry,
textures, floor material, selected actors and pickups. There are 12
selected local pursuing monsters, 23 reachable pickups, multi-hit health
and one most-recent visible corpse. Combat and AI are reduced, not the
original full engine. No original full WAD-engine compatibility, all
levels/weapons/monster behaviors, exact source pixels, or physical NES
qualification. No music or sound included.

Start begins/restarts, D-pad up/down forward/back, left/right turn,
A fires, B uses/opens source doors.

Bring your own legal DOOM1.WAD or the owner's original supplied zip.
Source WAD SHA-256:
`1d7d43be501e67d927e415e0b8f3e29c3bf33075e859721816f652a526cac771`.
`make WAD=/path/to/DOOM1.WAD` with cc65 (ca65/ld65), C++ compiler and
Python NumPy/SciPy/Pillow generates the mapper-specific cartridge.
The source repository contains only original code and test/evidence
summaries; no supplied WAD, generated cartridge data, ROM or reference
art/videos. Private proof contains native traces, ROM/visual evidence
and owner-specific material generated from the supplied WAD. See
verify/README.md and evidence/README-v16.md.

V1 original NROM proof of concept was not source-geometrically qualified;
V2 corrected geometry at ~22Hz. V4–V7 used live mapper-bank selection of
precomputed geometric strips and V8–V17 use standard MMC5 extended
attributes. All subsequent architecture, evidence and limitations are
preserved on the private research branches; V16 is the verified fallback.
