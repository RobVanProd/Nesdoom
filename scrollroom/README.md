# V23 — bounded native intermediate camera reprojection

A separate room codec proof, successor to V22 (source parent
5abf4d2ee7d77fa9c404619dbbb43a61ee52c74c). This is not a full-Hangar
gameplay replacement. V21 retains complete single-level gameplay and
combat. Static E1M1 spawn neighborhood and southern alcove only;
live native physical movement, rotation, reverse, actual source
wall blocking/reset. No actors/combat/dynamic doors; all original
source doors closed. No custom acceleration, host rendering,
frame movie playback, soundtrack or interpolation in delivered video.

## Hardware, memory and genuine intermediate views

Standard mapper5 MMC5:1MiB PRG ROM,256KiB CHR ROM, internal1KiB
ExRAM. Genuine NES 6502/PPU. Same source physical 112×96u bounds and
1,700 connected legal 2u lattice positions as V22. Native room
viewport **224×144** (real 16px black margins on both sides of 256px
native source projection), 24px native header. This crop creates
true source overscan for ±15px native horizontal PPU scroll.
Hardware mask + ordinary opaque 8×8 sprites render fixed margins;
no post-capture scene cropping in demonstration. The scene
reference comparison uses equal center224 crop for all candidates.
Physical cartridge timing not tested.

36 representative physical positions (20% more than V22) and40
stored yaw headings, 1,440 explicit source views vs1,680. Each
physical player position uses nearest legal **same-sector** source
representative. Camera center max sample error12.0u, median6.325u,
p95 10.198u. Source view atlas native dither+grade interpolation
source state remains static; physical movement is independent.

Source yaws use nearest key index. Native residual angle:
round(192 tan(delta-yaw × 2π/256)) gives a signed scroll ±15px
at 40 key headings. Use ordinary PPU $2005 horizontal fine/coarse
scroll to synthesize intermediate yaw while retaining real source
perspective, not a different uploaded texture just to count
motion. Key atlas partly approximate at edges; source tests below.

Optional native **depth-gated lateral** correction projects
physical offset relative to selected source representative onto
camera right direction, uses median actual source wall depth only
where coherent (p75/p25<=1.8, wall coverage>=35%, median>=80u);
203/1,440 explicit views enable gain. Signed total scroll capped
to actual safe overscan. No claim of general parallax or forward
dilation. Three variants: yaw-only; lateral plus yaw; 40-heading
snap-only control. User can turn freely within live physical room.

829,440 stored selector bytes vs967,680 in V22 (14.29% fewer);
103 direct view banks vs120. Effective 36×256 native yaw selection
states (90 stored selector bytes/effective yaw state vs576 per
stored V22 state); source pose/yaw synthesis still approximate.
576 native attributes publish each frame, same physical source
CHR dictionary architecture, 14 views interleaved per PRG bank.
Full Hangar 3,146 coarse cells ×40 keys ×576=72,483,840 bytes
raw, not scalable to full game on 1MiB PRG. Exact same-yaw anchor
deltas with72-byte change mask, changed attrs and random-access
pointer tested separately: best749,333B (~9.66% savings), median509B,
92 raw banks optimistic before decoder/bank packaging. Offline
measurement only; no native decoder. Generic exact deltas alone do
not solve whole maple coverage or forward motion.

## Real hardware timing correction

Initial 8x16 border sprites and ordinary 8x8 alternative exhibited
missing border sprites on Nestopia, though FCEUmm retained correct
border. Native per-frame OAM DMA alone failed. Disabling rendering
mid-scanline can seed real OAM row corruption (modelled by Nestopia).
Final native implementation waits ~971 cycles after genuine
sprite-zero hit (at first post-scene scanline168, x248) to a
sprite-free region of scanline177, so secondary OAM address is zero.
Safe black-marker band using ordinary opaque sprites; blank
font space initializes lower nametable before forced blank.
Left8 PPU clipping plus three real 8x8 sprites per band, marker
band masks, max8 sprites/scanline. No emulator configuration
workaround; verified both stock cores. See rejected-mask evidence.

## Verification

Owner-supplied original WAD input; full fresh independent rebuild of
all 1,440 source views, source depth statistics, native tile atlas,
packed PRG layout and 6502 assembly yielded exact ROM for all3 paths.

- yaw-only fallback SHA256
  4dedcb01d9f238405b58a5df4a57165cf77da38c5a2409c84255918dae8c1a3e.
- lateral+smooth yaw recommended experiment
  47aa90fae265698c3d04478ec4b960e422bcb03a3015f77a38f2d6df8e4176c4.
- snap-only control SHA256
  dbb818587df807296f668cd3be797e099bf8bac3bf74d2bd511589be5fc06f52.
  Each1,310,736 bytes.

Five-stream × stock independent Nestopia UE and FCEUmm:

-9,342 native callbacks,9,307 active; actual aligned NMI, sim, pub,
 zero missed native publications. Same physical motion as V22,
 2,316 actual movement segments,844 actual source-linedef clearance
 block events,1,014 declared outer research-boundary blocks,8 resets,
 zero tested physical source wall crossings; max8 sprites per
 scanline. Dual-core corresponding native world state and pan exact.
- Exact **13,198,720/13,198,720** cropped background raster pixels per
 core: expected actual PRG key bank+slot, CHR bits and signed native
 PPUSCROLL. Actual 2,520,576 per-core border pixels and 1,260,288 lower
 marker rows exact black, zero leaks. Incorrect preceding-state
 offsets fail. Stock emulator RGB native palette directly measured.
- Stress actual cycle observer2,266 marked callbacks per path.
 Max native logic yaw461/lateral713 CPU cycles. Safe blank marker
 min22555/max22562, upload4,643–4,670 cycles, complete <=27232 CPU
 cycles, zero misses. Logic-to-safe-blank margin min21,446/21,194.
 Genuine native NTSC scene output rate ~60.10Hz (same 60.09881390
 Nestopia/60.09982652 FCEUmm as prior).
- Aggregate actual native moving/turning scene changes V22
 1,474/6,340→V23yaw5,478/6,340; lateral5,446/6,340. Turning-only
 yaw4,022/4,024, lateral3,992/4,024. Translation-only172/1,032
 both; lateral active386 callbacks, benefit source accuracy in some
 views rather than material pure-forward cadence.

### Independent source interpolation

160 actual camera-center intermediate yaws,110 off-center legal
positions each depth-enabled and depth-disabled strata (not
selected from input route; balanced source guard test):
nearest key yaw RGB MSE516.86→110.38 with correct angular pan;
source geometry row/pixel categories wrong2.258%→0.495%.
Wrong-sign pan847.74 and3.939% mismatch. Enabled off-center
yaw-only MSE825.64→531.23 with depth-gated lateral; category mismatch
2.003→1.863%. Disabled stratum unchanged by lateral. These are
independent uncompressed source projection comparisons, not PPU RGB.

Actual matched native V22 vs 40-key snap vs pan per core:
48 stationary-spin,80 mixed-room,99 wallface true unsnapped source
poses. Nestopia stationary source graded2×2 RGB MSE V22 247.4→
snap275.7→native yaw172.9; FCE245.5→277.7→176.9. Source actual
4×4 temporal delta correlation .217→.552/.219→.567. Mixed source
room and wallface actual local grade/correlation generally improve
with optional lateral, but absolute temporal error is mixed;
do not overclaim. Evidence includes true raw and graded RGB
plus spatial edge and temporal measures, not raw hash alone.

### Requested isolated controls

Same authentic spawn physical position and arbitrary ordinary
256 held yaw ticks, each actual native NTSC framebuffer proper
previous-callback alignment, center224 crop and crosshair excluded.
Both production cores:

- V22 56/256 distinct RGB motion ticks; p95/max image holds5 ticks
 (~83ms). V23 40-key snap control40/256; p95/max7 (~116ms).
- V23 yaw and yaw+lateral **256/256 distinct actual turn ticks**,
 p95/max holds1 tick (~16.64ms). Source true horizontal edge
 progression median5px/tick; V22 actual median0, displacement
 MAE5.371px, zero reliable alignment within2px. Native pan actual
 median5px,tick MAE0.621px,256/256 reliably aligned within2px
 (spatial edge correlation>=.4). True 4×4 source temporal delta
 correlation .257/.261→.633/.646. Native intermediate motion,
 not merely flicker or repeated display updates.

Forward/reverse still fails continuous movement. South wall fixed
yaw64 real moving ticks (24 approach,40 reverse),32 blocked input
ticks excluded. V22 seven distinct RGB vs V23 nine; p95 holds
11→10.5 ticks,max11 unchanged. Source temporal delta corr
.026→.032. Near southern wall boundary too close for reliable
wall/floor edge track. North fixed-yaw56 actual moving ticks,
42 blocked input ticks excluded: V22 five distinct→V23 six,
p95/max11 holds both, source temporal corr.337→.334/.335.
Onlyfour eligible visible wall/floor progression samples,
displacement MAE.5px V22 vs1px V23 and same direction2/4 in both.
No claim of full smooth movement. Next view synthesis needs actual
forward radial/depth-layer progression rather than horizontal pan.
The full native room remains bounded, no combat/full-Hangar claim.

## Reproduce

Owner-supplied Doom shareware DOOM1.WAD or doom-box.zip; original
WAD SHA2561d7d43be501e67d927e415e0b8f3e29c3bf33075e859721816f652a526cac771.
Python NumPy/scikit-learn/Pillow, DejaVuSansMono, cc65. Exact
dependencies inherited from V22. Source only; no WAD, generated
assets, ROM, soundtrack or media in repository.

    CA65=ca65 LD65=ld65 bash build.sh /path/to/doom-box.zip ./build-scroll

Outputs three exact qualified ROMs and generated local assets.
Start reset, D-pad up/down physical2u move, left/right turn.
Actual native video is unmodified stock emulator RGB with nearest
enlargement, native rate, silent; matched comparison captions outside
native raster. Source reference independent WAD projection, not a
native capture. See verify/route_inputs.py and existing parent
emulator read-only frontend source, native qualification, actual
raster, isolated motion and source heldout scripts. This research
cartridge does not replace V21 native gameplay or V22 full-width
room visual control.
