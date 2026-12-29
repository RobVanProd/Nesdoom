# How the NES draws Hangar

The NES has no framebuffer for a 3D game to draw into. It displays a grid of 8 × 8 background tiles, sprites and shared palettes. Nesdoom spends its geometry budget on **which parts of each strip are visible**, then describes that strip with 25 tile numbers. One strip can contain ceiling, the lintel of a doorway, a guard beyond it, a distant wall, the side of a raised floor and the floor in front.

## What fits in one view

A 256 × 200 bitmap at two bits per pixel would take 12,800 bytes before color attributes. The game describes that rectangle with **800 tile IDs**, 56 attribute bytes and eight status digits. Pattern art is already in CHR ROM. Each half of a view sends 400 IDs, 28 attribute bytes and four digits. The PPU fetches tile patterns and composes the sprites when it draws each scanline.

At the standard NTSC clock there are about 29,780 CPU cycles between refreshes. Even 12,800 consecutive four-cycle stores to the PPU data port would cost 51,200 cycles before fetching any values, rendering or running the game. Ordinary vblank is only about 2,273 cycles. This is why the CPU works with reusable patterns and splits the upload across two lower borders and their following vblanks. A new perspective can take longer to compute than it takes to upload.

There are three different clocks to keep straight. The controller and sound advance at the console refresh rate. A complete new perspective view requires two uploads and the time to project the scene. The PPU can also scroll the existing view during a turn. The [measured rates](../README.md#measured-performance) distinguish a new projection from a change to the visible pixels.

## From the WAD to a cartridge

[build_sectors.py](../src/build_sectors.py) runs once on the build machine. It checks the input and calls the [geometry compiler](../src/portals/geometry.py) and [ROM packer](../src/portals/rom.py). The initial map has 467 vertex records, 475 linedefs, 85 sectors and 138 things. Every sector has a floor, a ceiling and surface properties. Different sectors can share the same height.

1. Orient each boundary using its sidedef. Recover loops, including holes, for each sector. Six same-sector lines contribute to blocking even though they do not separate volumes.
2. Triangulate inside the outlines, then merge adjacent triangles while the result remains convex. This produces 178 pieces using 381 boundary points. Each piece has a circular edge list. Each two-sided edge knows its neighbor.
3. Preserve all 636 directed sector boundaries. Add 204 directed internal seams for walking the pieces. Seams pass a view through without drawing a wall. The compiler verifies that every directed boundary survived. Of the map's 105 diagonal linedefs, 102 separate volumes or bound the map.
4. Make a 576 × 352 lookup of which piece contains each 8-unit sample center. Mark centers within 12 map units of a one-sided or impassable line as blocked. This table finds the starting piece and handles movement. The renderer gets wall endpoints and distances from the edges.
5. Divide the collision map into 6,336 blocks of 8 × 4 samples. Store the 959 distinct blocks once. A directory stores their 16-bit byte offsets. The [capture audit](../verify/sector_capture.py) expands the table and compares all 202,752 bytes with the original, including blocked positions.

The map's bounding corner is (−768, −2048) in WAD coordinates. Internal X increases east and Y increases south. The accumulator keeps 6 fractional bits per 8-unit sample. The displayed coordinates in the [CSV](../evidence/mmc3/ntsc/views.csv) convert back with `wad_x = show_x / 8 - 768` and `wad_y = -2048 - show_y / 8`. Yaw is an unsigned byte, from east at 0 through south at 64. The renderer locates the eye at a sample center. That quantization can hold a view still during a short movement.

## What happens at run time

After a warm-up and title screen, [main.s](../src/portals/main.s) enters a loop. The CPU takes a snapshot of the controller queue, advances the world for each queued sample, projects geometry and actors, draws tiles, builds the HUD and hands a completed picture to the interrupt routines. The next projection can overlap the previous upload.

### 1. Move the player in three dimensions

[world.inc](../src/portals/world.inc) stores the 85 floor and ceiling pairs in RAM. The map's Z values are multiples of eight, so a byte `h` represents `8 × (h − 32)` map units. The CSV heights are already decoded.

* Try X and Y separately. An obstructed axis can slide along a wall. A step can rise at most 24 units. To enter a new sector, its ceiling must clear the higher of the feet and the destination floor by at least 56.
* On a step up, the feet immediately take the new height. On a drop, downward speed builds until the player lands. The eye approaches feet plus 40 by up to 8 units per poll. An occupied lift carries the feet with it.
* Holding Select and Up or Down moves the projection horizon up to 80 pixels. This is a screen-space approximation to pitch. Eye height is a separate input to every projected wall and actor. A change in eye height moves near edges farther on screen than distant ones.

For example, at a fixed heading and tilt the ideal screen row of a world point is approximately `horizon − focal_length × (point_z − eye_z) / forward_depth`. Raising the eye moves a stationary guard down the screen. A horizon shift would move all distances by the same amount. See the [lift measurements](VIDEO.md#the-fixed-viewpoint-test).

### 2. Find the walls

[edges.inc](../src/portals/edges.inc) starts with 32 horizontal samples over roughly 76 degrees. Their centers correspond to a focal length of 20 strips, or 160 pixels. The CPU looks up the bearings of the visible piece’s endpoints. It uses the difference of two log magnitudes and an arctangent table, with quadrant corrections. Shared vertices reuse one rounded result so adjacent edges agree at the join.

Each edge takes a horizontal interval. A solid edge terminates that interval. An open edge passes it to its neighbor, giving a portal traversal. Sibling intervals are disjoint. A 32-entry stack holds pending pieces. The CPU emits the nearer edge before any farther edge on the same strip. At a fixed position the CPU can keep a wider set of angular intervals during a turn. The last reversal helps choose the next center. The painter selects the visible part for the current heading. If an opening closes across an entire interval, its precomputed link skips the hidden subranges. The CPU still resolves height and clipping for the current view. The [optimization notes](FLIGHT.md) explain the timing tradeoffs.

For an axis-aligned wall the CPU biases the camera coordinates once per position and indexes signed distance tables directly in PRG ROM. For a diagonal, the compiler splits the dot product with the wall normal into X and Y terms. Each diagonal uses a 512-byte table with block bases, local offsets and rounding bits. The CPU combines the terms for the current position. The horizontal texture coordinate also needs the component along the wall. A second table accounts for heading relative to the normal and the position of each strip. Log distances turn a perspective division into an addition and lookup. Distances, angles and projected heights are quantized. There are no images stored for player poses.

### 3. Keep the opening through each strip

[paint.inc](../src/portals/paint.inc) starts each strip with 50 visible bands, each four pixels high. It projects both sides of a portal relative to the eye. The higher floor and lower ceiling bound what can still be seen. The CPU paints a riser or lintel where needed and narrows the remaining opening, clipping farther surfaces against it. A solid wall finishes the strip. Equal adjoining surfaces can skip work.

Eight possible half-tile patterns give 64 combinations. These handle floor and ceiling boundaries, light, slime, risers and the bright edge of a step. Whole tiles can have finer patterns. The playfield has 32 projected strips and 50 four-pixel bands. Full tiles supply detail within those samples. The user sees 240 × 200 pixels of the projected rectangle between two 8-pixel masks. Diagonals, actor scaling and changes of distance still show discrete steps.

#### Surface detail

* [surfaces.py](../src/portals/surfaces.py) packs patterns for copper panels, vents, steel, door stripes, screens and liquid. [texture.inc](../src/portals/texture.inc) computes the phase along the wall from the player position, distance and angle. In map coordinates the relationship is `u = dot(eye, tangent) + D × tan(beta)`, where D is perpendicular distance and beta is the ray angle relative to the wall normal. Eight horizontal positions and 16 projected scales share strips of tile codes. The vertical origin follows elevation. Short consoles and tall panels have different profiles. Two distant scales use the same two-tile period. Sharing those entries keeps the 25 visible rows, tilt range and repeated texture samples within 1,018 bytes of each 1 KiB allocation.
* [grid.py](../src/portals/grid.py) precomputes the shape of straight projected lines at 96 headings and 64 distances. The [floor pass](../src/portals/floors.inc) locates nearby joints from the player's coordinates and height. The [ceiling pass](../src/portals/roof.inc) reflects the projection around the horizon. They only change exposed tiles of the right material. Using one lookup per row or column bounds the cost. Joints can break where a surface occupies part of a tile.
* [lights.inc](../src/portals/lights.inc) projects a regular grid of fixtures at ceiling height and tests the destination before drawing. These are decorations generated by the renderer. [planes.inc](../src/portals/planes.inc) draws a reduced SKY1 panorama. The waste surface cycles through four tile patterns.
* A 16 × 16-pixel block of background shares a palette on the NES. The four tiles vote for its color family. The CPU packs the result into attribute bytes in cartridge RAM before submission. The compromise is most noticeable where bright materials meet.

In Hangar Lights, [worklights.py](../src/portals/worklights.py) builds a small set of gradient tiles. [worklights.inc](../src/portals/worklights.inc) places a light pool and projects shadows after visibility has selected the actors. Only exposed steel or blue floor patterns can receive them. [See the projection and limits](FLIGHT.md#how-the-light-follows-a-guard).

### 4. Place the actors

The cartridge keeps the 29 hard-skill single-player enemies from THINGS, including 16 shotgun guards, nine former humans and four imps. It also takes 14 selected supplies and barrels. Barrels are scenery. [A coarse visibility table](../src/portals/rom.py) stores possible viewing directions for pairs of 32 × 32 map-sample bins. It rejects distant or off-axis actors before doing the more expensive bearing calculation. Close supplies survive in any direction. The [independent check](../verify/sector_verify.py) uses the actual ROM angle tables to verify that every displacement and heading accepted by the fine calculation survives the coarse test.

A linked list retains candidates for a camera bin and viewing direction. The renderer caches bearing and range and ranks visible actors during the wall pass. The assembly [projects each candidate](../src/portals/objects.inc) from its own sector floor. At the candidate's range, the renderer checks its center against the visible vertical opening. Large sprites can lose hidden rows at a ledge.

Two world sprites made of smaller 8 × 16 hardware sprites can appear at once. Each slot has a 1 KiB graphics bank and a choice of scales, attack and death art. Each actor ends above scanline 160, where the weapon slots start. The gun, sight, cue and side mask share the hardware limit of eight sprites per line. The Lights edition switches palettes by sprite cell on uniforms, the pistol and glove. An individual cell still uses at most three visible colors. The muzzle flash and actor poses are reduced from WAD patches. Center testing and row trimming are approximate, especially near corners.

[Enemy movement](../src/portals/chase.inc) advances visible hostiles every 16 controller polls, checking steps and headroom. Enemies attack at short range on a shared cooldown. A shot at a visible target in the aim cone scores one kill. The pistol uses the most recently computed target. Armor reduces damage, health and ammo pickups replenish supplies, and the slime hurts. This is deliberately simpler than the original combat and inventory.

### 5. Change the level

Indices below are zero-based WAD indices. The code handles the known trigger pairs in this map. It does not interpret an arbitrary table of line specials.

| Original line or pair | Effect in this build |
| --- | --- |
| 151–152, 247–248, 340–341, 324–325 | Using the door raises the ceiling of sector 4, 68, 76 or 81 by 72 in nine increments. Each stays open. |
| 308, special 36 | Crossing between sectors 72 and 73 lowers the hidden wall in sector 59 from +96 to −40. |
| 195, special 88 | Crossing between sectors 60 and 71 calls sector 70. It descends from +104 to −48, waits 180 polls and goes back up. The trigger works again after the cycle. |
| 330, special 11 | Using the switch in sector 82 clears the level. |

A paused map stops world ticks. The PAL build uses the same number of input polls for movement, so the route takes longer in real time.

## Fitting a picture into the PPU schedule

The NES has 2 KiB internal CPU RAM. The MMC3 board adds 8 KiB of volatile work RAM and selects ROM banks. There is no additional arithmetic unit. [cart.cfg](../src/portals/cart.cfg) puts the reset stub and vectors in the final fixed PRG bank. The stub selects MMC3 PRG mode zero before jumping into the last 16 KiB of code.

| Storage | Job |
| --- | --- |
| PRG banks 0–3 | Directed edges, vertices, bearing and projection tables, axis distances and coarse actor masks |
| PRG banks 4, 12 | Switched 6502 code for color selection and surface detail |
| PRG bank 5 | Sector and actor data, movement, automap and score |
| PRG banks 6–7, 8–11 | Collision block directory and shared samples |
| PRG bank 13 | Palette votes and projected line bounds |
| PRG banks 14–21, 56–57, 59 | Wall profiles and scale variants |
| PRG banks 22–23 | Ceiling fixture positions and projection tables |
| PRG banks 24–30, 39–54 | Projected floor and ceiling line shapes |
| PRG bank 31 | Sky sampling |
| PRG banks 32–38, 58 | Packed diagonals and wall texture phase |
| PRG bank 55 | Simulation code and, in Lights, the floor and shadow routines |
| PRG bank 60 | Sprite writers for both DMA pages |
| PRG bank 61 | PPU transfer routines in R7 at `$A000` and lighting tables in Lights |
| PRG banks 62–63 | Fixed program, interrupt routines and vectors |
| CHR ROM | 16 KiB of banked background, interface, weapon and actor patterns |
| CPU RAM | Loop state, stack, two OAM pages, clip windows, heights, input queue and display records |
| Cartridge RAM | Bearings, actor lists, projected spans, palette votes, two interleaved tile buffers, plane rows and wall texture addresses |
| PPU nametables | Two horizontal pages at `$2000` and `$2400` in 2 KiB CIRAM, using vertical mirroring |

[queue.inc](../src/portals/queue.inc) and [video.inc](../src/video.inc) submit a new page in two halves. Each half sends 16 columns × 25 tiles, four status digits and 28 attribute bytes. The top palette quadrants include an unused row above the scene. The bottom ones assign four colors to the status labels. The cartridge marks its layout at `$FFF0` with `VIEW`, first playfield line 8, exclusive end 208, synchronization line 217 and 25 tile rows. The capture tools use that read-only descriptor to distinguish the layouts.

* The [sprite writer](../src/portals/dma.inc) draws directly into the free DMA page at `$0200` or `$0700`. Two copies of the writer use absolute stores. The CPU can work on the next page while the PPU receives the previous one.
* At the dashboard split an MMC3 interrupt selects the dashboard patterns in register R1, restores normal color and zero horizontal scroll, then sets up the lower-border interrupt. The first scanline of the status row at 208 is black in both banks. This hides the transition even if the PPU prefetched some tiles from the previous bank. The map uses the dashboard patterns for the whole image.
* The lower interrupt wakes the CPU in advance. An opaque sprite-zero pixel at (80, 217) just below the status row synchronizes forced blanking of the lower border. The CPU writes 284 tile IDs on NTSC (11 columns and nine more tiles) or 268 on PAL (10 columns and 18 more tiles) before vblank.
* NMI writes the remaining 116 or 132 IDs, updates dashboard and attributes, performs sprite DMA, restores the scroll and enables rendering. The second half switches actor banks, the OAM page and visible nametable together. Until that flip the previous complete page remains visible, with any horizontal shift described below.
* The CPU polls controller 1 and updates sound after the last PPU access. A 32-slot ring stores button levels and edges while drawing. The largest backlog on the main NTSC route was six polls in both builds. When a view takes longer to calculate, its publication waits.

The two page records at `$0640` and `$0660` describe the camera, actors and movers belonging to the corresponding nametable. They solve a capture problem. The foreground CPU may already be several polls ahead of the picture on the TV.

### Scrolling while drawing

On a turn, the CPU compares two known headings. It can move the old scene by up to eight pixels toward the next heading before the flip. On landing, the new page starts slightly offset in the opposite direction and settles toward zero. A change of sign may require changing the horizontal nametable bit as well as the fine scroll. A three-unit turn can lead by four pixels on the old view and start four pixels back on the incoming one.

The left-edge mask and thirteen black 8 × 16 sprites at X = 248 cover the outer columns so a pan cannot reveal a half-written neighboring page. The CPU adjusts world sprite X coordinates by the scroll delta after the dashboard split. The gun, reticle, use cue and dashboard stay put. Normal play uses the PPU's three emphasis bits to darken the scene. Damage uses the region's red emphasis. The [RGB check](../verify/sector_capture.py) follows the moving picture between flips and checks the fixed borders and dashboard.

## Audio

[music.py](../src/portals/music.py) reduces D_E1M1 from the supplied WAD to 1,408 two-byte rows. [music.inc](../src/portals/music.inc) plays the roughly 96-second loop on two pulse channels, triangle bass and noise percussion. Effects borrow pulse and noise time. The regional pitch and beat tables keep the score at a similar tempo on both systems. No DMC samples or expansion audio are required.

See [verification](VERIFY.md) for observed timing margins, replay coverage and the distinction between an emulator trace and a physical cartridge test.
