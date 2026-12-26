# V24 — world-depth source anchors in the existing NES room codec

Experimental successor to V23, commit `aa4c05daad61162a948aff83c54a666cba8ee398`.
A **bounded E1M1 room renderer**, not a new full Doom port. V21 remains
the separate full-Hangar demake with combat. This prototype has live
physical movement, turns, collision, reverse and reset. The room is
static, with all doors closed and no enemies. Hardware has not been
physically tested. All images in the video come from stock NES core
execution, not a host renderer; there is no soundtrack.

## Why and how

V23 uses fixed spatial representative cameras and native horizontal PPU
scroll to make every yaw tick visually distinct in a stationary turn.
Forward motion requires real depth/parallax and source disocclusion;
simple whole-image shift cannot provide that. The V24 bounded control
uses the previously unused **324** raw view state slots for actual
source-derived cardinal-depth cameras. The world position and sector
choose a view, not a frame timer or recorded path.

For each of four cardinal key orientations, find every legal connected
same-sector lateral run on each longitudinal 2-unit slice. Retain
existing V23 camera anchors for free, select the natural source spawn axis
when it belongs to a run (otherwise its midpoint), and distribute all
remaining anchors by reduction of spatial coverage error on the complete
legal grid. Exact source map projections are encoded using the unchanged
V23 tile codebook. The native 6502 selects the nearest lateral anchor
on the actual depth slice when it is in the same source sector, within a
conservative depth-sensitive lateral tolerance, and no worse than the
original Chebyshev camera error. Otherwise it falls back to V23.
Horizontal overscan remains native PPU scroll, not host interpolation.
No movement/collision bit or source state in the original 1,440 views
is altered.

**Hardware:** standard MMC5, 1 MiB PRG ROM + 256 KiB CHR ROM and internal
1 KiB ExRAM, same as V23; no custom coprocessor. 224×144 actual playfield
inside the original native 256×240 raster, two real opaque 16px borders.
126 × 8192-byte view banks, 1764 explicit source selector states of 576
bytes (1,016,064 bytes) + 16,128 bytes bank padding. Fixed bank 16 KiB,
including 3,560-byte anchor lookup; code/RODATA end at $FC98. The
previous 829,440 selector bytes and every CHR byte are identical.
The prototype fills the data-bank capacity, **not a compression win**.
Geometry independent coverage of 1,700 legal positions in each
cardinal key: 579 east, 257 south, 374 west and 310 north select an
anchor; 143/109/107/109 respectively exactly match physical position.
A natural lane in the direction of travel is dense, but off-axis
motion and non-cardinal motion remain partly/uncovered.

## Native results

All input sequences were sent through normal controller bytes in
Nestopia and FCEUmm. Actual emulator framebuffer is compared at the
known fixed one-callback latency; count changes only when physical
movement/turn is observed, excluding blocked movement. Rendered
source-view reference is independently generated at exact WAD position
and yaw, not a native capture. Source-delta correlation uses graded
4×4 lowpass luma and common crosshair exclusion.

| Fixed-yaw forward/reverse control | Actual moves | V23 distinct RGB | V24 distinct RGB | V23→V24 p95/max hold | Nestopia source delta corr |
|--|--:|--:|--:|--|--|
| South natural lane |64|9|64|10.5/11→1/1|0.032→0.607|
| North natural lane |56|6|56|11/11→1/1|0.334→0.651|
| East natural lane |79|12|79|9/9→1/1|0.084→0.470|
| West natural lane |80|12|80|9/9→1/1|0.097→0.473|
| Offset (six cells sideways) |62|8|13|11/11→11/11|0.306→0.331|

Both cores agree exactly on distinct scene counts. Natural cardinal
lanes **279/279 live actual moving ticks visually distinct**, versus
39/279 before. Actual source-luma temporal correlation increases
substantially, not just pixel novelty. Graded 4×4 source RGB MSE on
Nestopia South 318.10→139.59; North 174.67→100.13; East
313.15→123.60; West 346.34→114.60. FCEUmm corroborates all. Fully
stationary spawn turn: 256/256 actual distinct and **bit-identical
visible RGB V23/V24** on both cores. V24 does not globally synthesize
full 3D perspective at arbitrary position; source texture runs still
display dither/cache approximation and steps outside covered lanes.

Independent mixed-input pose check: 412 exact source poses, 260
motion pairs selected from room, spin, wallface, offset on each core.
All 80 pairs within extra-anchor coverage improved actual source MSE:
Nestopia 232.15→107.79 mean, FCEUmm 291.85→157.59. All 144 sampled
fallback pairs are unchanged. The 36 entry/exit pairs have modestly
better average still error (Nestopia181.29→167.95, FCE189.95→176.81),
but only 18/36 and 15/36 respectively improve; **temporal delta MAE
gets worse at coverage switches** (for example room Nestopia
3.03→5.69). The transition pop is real, and off-axis holds persist.
V23 remains the fallback when representation uniformity matters;
V24 demonstrates room-limited actual depth-lane continuity, not
continuous movement everywhere.

Qualification: 11 streams×2 cores, 14,066 callbacks, 13,989 active.
Zero publication or source-wall crossing failures; exact original V23
x/y/yaw/mode/input on shared/added routes. 2,998 physical movement
segments; 958 source-linedef clearance blocks, 1,230 artificial
boundary blocks, 20 native reset events. Minimum independently checked
source-wall swept clearance15.23 units, maximum 8 OAM sprites per
scanline. Real raster 9,915,136 held-out RGB pixels/core predicted
exactly from ROM selector and CHR bytes with known lag; both border
and lower marker bands have zero wrong pixels. Every active
publication succeeded. Instrumented stress 2,266 active callbacks:
max logic 1,116 cycles (V23 lateral713), minimum spare until safe
blank 20,795 cycles, upload4,643–4,670 cycles, safe blank22,555–
22,562, final completion ≤27,232 cycles unchanged. Native NTSC
60.098814 Hz; the cadence claim is restricted to this emulator-tested
scene and explicit measured runs.

## Reproduce

User must supply own authorized DOOM1.WAD or the original supplied
doom-box.zip; no WAD, generated ROM data, CHR, media, or raw source art
is in Git. No original games' audio is decoded/used. Install Python
NumPy, Pillow, scikit-learn, cc65, and a DejaVu font plus the native
core tooling described in parent `scrollroom/README.md`.
From repository root:

```sh
depthrow/build.sh /path/to/owner/doom-box.zip /tmp/v24
# or use an already reproduced exact V23 directory:
depthrow/build.sh /path/to/owner/DOOM1.WAD /tmp/v24 /tmp/v23
python3 depthrow/verify/route_inputs.py /tmp/v24-inputs
```

Output `Nesdoom-v24-depth-anchors.nes` SHA256
`bde106845f39fcc6915ad386adc9be1e0a6bb42804cd571eb547be64245e727a`.
Fresh source projection, codebook encode, and assembly reproduced it
byte-for-byte. The previous independent V23 rebuild's source selectors
and CHR were verified exact.

Use the normal headless native core harnesses from the parent source.
Directory layout: capture V24 under `<run>/captures/route.csv`,
`route-ram.bin`, optional `route.rgb`; FCEUmm suffix `-fce`. Capture
V23 under `<run>/v23-controls` (or reuse previous exact V23 captures
under sibling `scrollroom-final/lateral-final`). Capture RGB for
room/spin/wallface, fullturn and all five approach routes; every
route requires CSV/full RAM (2048 bytes/callback). Trace names match
the generated pad stream basenames. `RAYDUMP` enables full RAM in
the existing harness; no RAM is patched. Run:

```sh
python3 depthrow/verify/native_qualification.py owner.zip /tmp/v24 <run>/captures /tmp/v24/Nesdoom-v24-depth-anchors.nes --lateral
python3 depthrow/verify/raster_audit.py /tmp/v24/Nesdoom-v24-depth-anchors.nes <run>/captures
python3 depthrow/verify/depth_motion.py owner.zip /tmp/v24 <run>
python3 depthrow/verify/arbitrary_motion.py owner.zip /tmp/v24 <run>
python3 depthrow/verify/matched_video.py <run> comparison.mp4
```

`evidence/` contains aggregate benchmarks, reproduction details and
source motion checks. Private delivery includes ROM, both native
comparison videos and original controller traces. The uncompressed
full native capture can be generated again from the ROM.
Further scaling needs shared depth/spatial synthesis rather than
more axes stuffed into fixed PRG. The next high-value issue is
position-continuous depth representation that avoids anchor-switch
pops and advances off-axis perspective throughout the room, then
shares geometry and source-view residuals among rooms. The current
global 1MiB budget is exhausted; more complete stored views are not
a viable full-Hangar design.
