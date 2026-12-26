# V22: bounded native NES room-view codec control

This is a **separate research cartridge**, not a new full-Hangar build.
A static-view atlas tests whether actual source room perspective can
become more recognizable on a standard MMC5 NES while the physical
player is controlled live. It can move around the bounded original
E1M1 spawn neighborhood and southern alcove, turn, reverse, hit real
source walls and reset. It intentionally has no combat, enemies,
dynamic doors or unrestricted map traversal. V21 remains the separate
full-Hangar gameplay candidate. No soundtrack, extra coprocessor,
host renderer, framebuffer playback or scripted player trajectory.

## Cartridge and view state

- Standard MMC5 mapper5: **1MiB PRG ROM, 256KiB CHR ROM, built-in
  1KiB ExRAM**. NTSC renderer. 256×144 visible room view, 24px static
  native test header. Lower forced-blank interval is explicit. No
  physical console test.
- Exact WAD source-linedef/sector/perspective views for the complete
  set of30 representative camera positions ×56 uniformly sampled
  headings =1,680 source camera states. This is a viewpoint lookup,
  not a live ray tracer. Every controller sample selects a view
  independently, not a prerecorded sequence. All source doors closed.
- Source rectangle width112u ×96u, from (1000,-3584) toward south.
  Native physical2u grid56×48,1,700 legal connected positions
  including original source spawn(1056,-3616), actual source
  sectors38/40. Independent inside-polygon and conservative actual
  impassable-line clearance14.5u. Movement cardinal or diagonal
  maximum2.828u per callback. Exact swept source-line tests are
  separate from the explicitly artificial codec boundary.
- Physical camera snapped to nearest same-source-sector legal
  representative. All reachable positions maximum12.806u,
  p95 10.770u, median7.211u sample error; yaw half-bin maximum3.214°.
  Actual observed maximum12.166u. View snapping is visible; it is
  not continuous first-person motion.
- 240 fixed CIRAM tile addresses shared by each corresponding
  layout group;62 selectable normal native 8×8 CHR tiles per
  group =14,880 slots. Source views quantized to genuine four NES
  4-color background palettes (shared universal color), not
  RGB software framebuffer. No source art in Git; owner WAD local.
- Each 8KiB passive PRG bank has14 complete view selector maps.
  14×576=8,064 bytes, transposed by tile position, remaining128
  byte pad. Live controller selects ROM bank and slot via 6502.
  Code unrolls 576 LDA absolute,X / STA ExRAM. Actual playfield
  rendering remains native PPU and MMC5 extended attributes.

## Tested presentation alternatives

Three separate ROMs on same exact code and physical data:

1. Raw nearest-color/codebook — original source dark hues often
   collapse into black/olive; strongest raw pixel RGB metric.
2. Tone gamma0.64 — blue source pool much more legible, flattened
   dark floor/ceiling, excessively gray.
3. **Dither+grade gamma0.78 (chosen visual control)** — source-driven
   ordered mixture of real palette colors and source-structure-aware
   2×2 tile fitting. Delivers visible bronze pillars, blue pool and
   actual perspective floor/ceiling lines. Pixel grid and stepped
   views still obvious. No display smoothing/interpolation in proof.
   Source palette mixture is an encoding of the static source view,
   not fake screen decoration or a video from another system.

Actual ROM hash SHA256
8c6bd536744a45221e5ceceeaa869290b8d3d039f036e4b9e86d7ab7c8d1c3ad
(1,310,736 bytes). Raw control39c1d097b19315b1b1b8b57b23561ebae0216b63c5709ac2a29c2193a3859bec;
tone22273e74e87a22390ee0f2d459d8805fff1461dd7a4ffb66f8f34690e646cbda.

## Native proof

Five arbitrary fixed controller streams×two stock emulator cores,
9,342 callbacks (9,307 active). Different first boot delay on
Nestopia and FCEUmm; all corresponding active physical pose, yaw,
view selection and blocked counts exact. 2,316 movement segments,
844 actual native source-line clearance block events,1,014 declared
research outer-boundary blocks,8 resets. All actual legal physical
positions inside source polygon; no impassable-wall segment crossings.
Minimum observed exact swept clearance15.232u. Native NMI/sim/pub
counters aligned, no actual publication miss.

Native stress cycle observer (2,266 marked callbacks per candidate):
maximum logic415 CPU cycles, minimum remaining logic-to-sprite-zero
21,049 cycles, actual native complete view upload4,643–4,670 cycles,
zero late flags. Independent real framebuffer raster audit9,052,800/
9,052,800 pixels exact **per core**, expected directly from ROM
tile/selector bytes and actual RAM publication bank/slot. One fixed
preceding-state offset; incorrect alignment controls fail.

Native NTSC output60.09881390 Hz Nestopia /60.09982652 Hz FCEUmm.
**Only1,474/6,340 moving/turning callbacks produce distinct camera/RGB
states (~23.25% on this panel)**. Native scene publication is 60Hz,
not actually unique 60fps visual movement. The V21 full-map strip path
has much higher distinct movement rate. This is precisely the
quality/coverage/continuity tradeoff that this bounded test exposes.

Actual old/new matched stationary turn at exact original source world
spawn and same native yaw. 48 independently sampled matched spin poses per core,1,688,064 common source pixels each. Common source mask excludes actual OAM/sprites, same preceding-state lag. Another80 arbitrary moving poses per core,2,944,000 common source pixels each, recorded in evidence. In Nestopia, raw 2×2 RGB MSE V18/V21/V22dither
1,600.8/1,991.6/**434.9**; FCE1,788.7/2,160.0/**817.8**.
Source luma correlation .186/.035/**.417**, FCE .174/-.056/**.412**;
2×2 gradient-direction correlation .047/.030/**.311**, FCE
.058/.024/**.313**. Blue source pixels recovered20,399/47,091 (43.3%) dither vs9.3%
both previous controls (tone85.4% but flat; raw essentially none).
The raw-color V22 control has better raw RGB and full-resolution
luma correlation; dither improves perceptual 2×2 color, genuine source
material contrast and visible shape compared with prior full-map
strip builds. Source reference is independent original WAD projection,
not an emulator capture or original software-renderer screenshot.
Actual arbitrary moving-pose comparisons also recorded.

The delivered video is true original native emulator RGB, not an
artificial moving preview: cold boot, turn face real south wall,
input continues while source collision stops movement, reverse,
turn and move to other bounded locations. Matched older-room spin
video uses the exact same recorded stationary spawn/rotation input.
No soundtrack.

## Scaling result (why this is a control, not the whole solution)

Selector memory967,680 bytes +15,360 pad =120 of128 8KiB PRG banks.
Only8 banks left for all other data/code. Existing full Hangar3,146
32-unit cells ×56 yaw ×576 bytes =101,477,376 bytes (~97MiB) even
without fine camera positions or live gate/actor states. At30 positions
×every256 yaw the tiny control needs4,423,680 bytes; all1,700 physical
positions×256 yaw need250,675,200 bytes. The complete-view representation
cannot simply be scaled on this cartridge.

Lossless fixed-block dictionary tested directly against native dither
attributes with2–32 tiles/block: all tested exact dictionaries larger
than direct967,680 bytes. Entire atlas zlib766,588 bytes (not a random
access native decoder); independent-view zlib912,574 bytes (~5.7%
saving). No codec/decoder timing claim from these offline sizes.

Next architecture must share viewpoint-dependent spatial appearance,
rather than exhaustively storing each camera state. A hybrid source
surface-projection/compact local view residual with existing native strip
fallback is worth research; need prove actual interpolation/occlusion
and measured distinct motion without weakening physical collision or
native publication. Do not trade whole-map gameplay for this visual
control and call it a completed full port.

## Reproduce

From this directory, provide owner Doom shareware DOOM1.WAD or supplied
doom-box.zip, WAD SHA256
1d7d43be501e67d927e415e0b8f3e29c3bf33075e859721816f652a526cac771.
Python NumPy/scikit-learn/Pillow, DejaVuSansMono font, cc65 ca65/ld65.
Use exact versions in evidence/toolchain.json. Original parent verification
provides genuine stock Nestopia and FCEUmm frontend source. No source
generated art or ROM committed.

    CA65=ca65 LD65=ld65 bash build.sh /path/to/doom-box.zip ./build-room
    # raw/tone optional:
    ENCODING=raw bash build.sh /path/to/doom-box.zip ./build-raw
    ENCODING=tone bash build.sh /path/to/doom-box.zip ./build-tone

ROM path ./build-room/Nesdoom-room-atlas.nes. Real mapper5 emulator,
D-pad up/down movement, left/right turn, Start reset. Native boot into
bounded room test. Generate actual pad streams with
python3 verify/route_inputs.py ./routes; use stock headless native
frontends from parent verify/ files and RAYDUMP read-only full RAM
captures. Run verify/native_qualification.py and verify/raster_audit.py
with supplied WAD/reference data, actual ROM and actual captures.
Detailed raw verification JSON in evidence/; actual capture/proof
distributed privately, no WAD or raw generated assets in Git.

Independent fresh complete WAD projection (all1,680 views), native tile fit, bank packing and 6502 assembly reproduced the selected ROM byte-for-byte; evidence/reproduction.json.
