# How the NES draws Hangar

The NES has no framebuffer for a 3D game to draw into. It displays a grid of 8 × 8 background tiles, sprites and shared palettes. Nesdoom spends its geometry budget on **which parts of each strip are visible**, then describes that strip with 22 tile numbers. One strip can contain ceiling, the lintel of a doorway, a guard beyond it, a distant wall, the side of a raised floor and the floor in front.

## From the WAD to a cartridge

[build_sectors.py](../src/build_sectors.py) runs once on the build machine. It checks the input and calls the [geometry compiler](../src/portals/geometry.py) and [ROM packer](../src/portals/rom.py). The initial map has 467 vertex records, 475 linedefs, 85 sectors and 138 things. Every sector has a floor, a ceiling and surface properties. Different sectors can share the same height.

1. Orient each boundary using its sidedef. Recover loops, including holes, for each sector. Six same-sector lines contribute to blocking even though they do not separate volumes.
2. Triangulate inside the outlines, then merge adjacent triangles while the result remains convex. This produces 178 pieces using 381 boundary points. Each piece has a circular edge list. Each two-sided edge knows its neighbor.
3. Preserve all 636 directed sector boundaries. Add 204 directed internal seams for walking the pieces. Seams pass a view through without drawing a wall. The compiler verifies that every directed boundary survived. Of the map's 105 diagonal linedefs, 102 separate volumes or bound the map.
4. Make a 576 × 352 lookup of which piece contains each 8-unit sample center. Mark centers within 12 map units of a one-sided or impassable line as blocked. This table finds the starting piece and handles movement. The renderer gets wall endpoints and distances from the edges.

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

Each edge takes a horizontal interval. A solid edge terminates that interval. An open edge passes it to its neighbor, giving a portal traversal. Sibling intervals are disjoint. A 32-entry stack holds pending pieces. The CPU emits the nearer edge before any farther edge on the same strip. It can reuse bearings at the same location and horizontal intervals at the same heading. Moving doors invalidate the intervals. Vertical projection still runs on every view.

The perpendicular distance to an axis-aligned wall takes a subtraction. For a diagonal, the compiler separates the dot product with the wall normal into two signed table terms indexed by X and Y. The CPU adds them. A second table accounts for heading relative to the normal and the position of each strip. Log distances turn a perspective division into an addition and lookup. Distances, angles and projected heights are quantized. There are no images stored for player poses.

### 3. Keep the opening through each strip

[paint.inc](../src/portals/paint.inc) starts each strip with 44 visible bands, each four pixels high. It projects both sides of a portal relative to the eye. The higher floor and lower ceiling bound what can still be seen. The CPU paints a riser or lintel where needed and narrows the remaining opening, clipping farther surfaces against it. A solid wall finishes the strip. Equal adjoining surfaces can skip work.

Eight possible half-tile patterns give 64 pairs. These handle floor and ceiling boundaries, light, slime, risers and the bright edge of a step. A complete wall tile can use a more detailed pattern. [graphics.py](../src/portals/graphics.py) reduces the WAD to a palette of material IDs and eight main wall profile families. [texture.inc](../src/portals/texture.inc) anchors the vertical profile to elevation so it moves with the wall. [planes.inc](../src/portals/planes.inc) adds a reduced SKY1 panorama and samples the near floor rows using FLOOR4_8 or NUKAGE3. Farther flats use patterns.

This gives the 256 × 176 play area 32 independent horizontal samples and four-pixel vertical boundaries. The picture also contains a dashboard and blank borders. Large surfaces, diagonal edges and sprites visibly step between samples.

### 4. Place the actors

The cartridge keeps the 29 hard-skill single-player enemies from THINGS, including 16 shotgun guards, nine former humans and four imps. It also takes 14 selected supplies and barrels. Barrels are scenery. The assembly [projects each candidate](../src/portals/objects.inc) from its own sector floor. At the candidate's range, the renderer checks its center against the visible vertical opening. Large sprites can lose hidden rows at a ledge.

Two world sprites made of smaller 8 × 16 hardware sprites can appear at once. Each slot has a 1 KiB graphics bank and a choice of scales, attack and death art. That cap leaves room for the weapon, crosshair and status face under the eight-sprites-per-line limit. Center testing and row trimming are approximate, especially near corners.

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
| PRG banks 0–5 | Edges, vertices, bearing and projection tables, wall profiles, actors, level constants, interface and score |
| PRG banks 6–30 | Starting piece and collision lookup |
| PRG bank 31 | Sky and floor sampling |
| PRG banks 32–58 | Distance terms for diagonals and wall phase data |
| PRG banks 59–61 | Additional wall profiles |
| PRG banks 62–63 | Fixed program, interrupt routines and vectors |
| CHR ROM | 16 KiB of banked background, interface, weapon and actor patterns |
| CPU RAM | Loop state, stack, two OAM pages, clip windows, heights, input queue and display records |
| Cartridge RAM | Bearing cache, projected spans, actor state, working OAM, two interleaved tile buffers and distance lookup |
| PPU nametables | Two horizontal pages at `$2000` and `$2400` in 2 KiB CIRAM, using vertical mirroring |

[queue.inc](../src/portals/queue.inc) and [video.inc](../src/video.inc) submit a new page in two halves. Each half sends 16 columns × 22 tiles, eight dashboard bytes and 24 attribute bytes.

* The MMC3 scanline interrupt wakes the CPU in advance. An opaque sprite-zero pixel at (80, 221) behind the dashboard synchronizes forced blanking of the lower border. The CPU writes 232 tile IDs on NTSC or 220 on PAL before vblank.
* NMI writes the remaining 120 or 132 IDs, updates dashboard and attributes, performs sprite DMA, restores the scroll and enables rendering. The second half switches actor banks, the OAM page and visible nametable together. The viewer sees the old complete page until then.
* The CPU polls controller 1 and updates sound after the last PPU access. A 32-slot ring stores button levels and edges while drawing. The capture’s largest backlog was seven. When a view takes longer to calculate, its publication waits.

The two page records at `$0640` and `$0660` describe the camera, actors and movers belonging to the corresponding nametable. They solve a capture problem. The foreground CPU may already be several polls ahead of the picture on the TV.

## Audio

[music.py](../src/portals/music.py) reduces D_E1M1 from the supplied WAD to 1,408 two-byte rows. [music.inc](../src/portals/music.inc) plays the roughly 96-second loop on two pulse channels, triangle bass and noise percussion. Effects borrow pulse and noise time. The regional pitch and beat tables keep the score at a similar tempo on both systems. No DMC samples or expansion audio are required.

See [verification](VERIFY.md) for observed timing margins, replay coverage and the distinction between an emulator trace and a physical cartridge test.
