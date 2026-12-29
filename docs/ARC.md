# Where the detail comes from

The bright ceiling, small dark shape under a moving sentry and blue reflection give the eye three clues about the same space. The trick is to spend detail where those clues matter. The rest of the dark ceiling can be one blank 8×8 pattern repeated many times.

## Looking closely at Halls of Karmak

Benj Edwards describes the CPU placing monster shadows made of gradient tiles in [Halls of Karmak](https://www.bxfoundry.com/karmak_nes/). Measurements here concern his public **1.6.0-preview.10** build and the [earlier 1.5.8-preview.1](https://www.bxfoundry.com/karmak_nes/?v=noshadows). They describe those versions in emulation. [Repeat the measurement](../study/mmc5/) with the two releases or inspect the [graphics counts](../evidence/lab/mmc5/graphics.json) and [page intervals](../evidence/lab/mmc5/pages.json). The game, its assets and its screenshots are separate from this source tree.

* **The cartridge provides a much larger art library.** The 2 MiB image splits into 1 MiB of program ROM and 1 MiB of graphics ROM. I observed MMC5 extended attribute mode, with `$5104` set to 1. Each 8×8 background position can select one of four palettes and a 4 KiB bank through an extra attribute byte. With the upper bank bits fixed, that is 64 banks × 256 patterns. A conventional NES background shares one palette over each 16×16 area and normally maps 256 patterns at a time.
* **The budget goes to specific places.** At refresh 224 in the first hall, 441 of the 660 visible world cells used solid patterns. The instrument strip packed 103 distinct patterns into 120 positions. The Light Lab, a different scene, used 292 distinct background patterns from 29 banks in 660 cells. Of 140 measured 16×16 areas, 47 mixed palettes inside an area.
* **Dithering turns a few colors into gradients.** In matched first-hall views from the two releases, the count of distinct background patterns rose from 74 to 152. Only 2,335 of the 42,240 output pixels in the 240×176 play area differed. The dots are present in native output. A simulated CRT can soften them further. Other changes between versions may also contribute to the difference.
* **Sprites have a separate cost.** Across refreshes 223 and 224, all 704 background tile numbers and extended attributes in the world rows agreed. The large enemy occupied a 5×4 group of 8×16 sprites on one refresh. A smaller enemy appeared to the left on the other. Scanline 92 had seven sprite entries one time and four the next, with one shared. All ten distinct entries could not fit together on an eight-sprite line. The gun kept its 14 pieces on both refreshes, lower on the screen.
* **The CPU still has to move data.** During 360 NTSC refreshes in the first hall, two 352-byte bursts of tile numbers accounted for each 32×22 world page. Extended attributes and sprites are separate. I counted 149 two-refresh gaps and 20 three-refresh gaps, or **28.37 page changes/s** over that short window. A trace also showed reads of MMC5's 8×8 multiply result. Those reads alone cannot identify which computations used it.

These observations explain the picture and the visible flicker. They establish neither a minimum frame rate for Halls of Karmak nor the provenance of a different video. Arc Fault uses independent code and original art on an MMC3 cartridge.

## The MMC3 implementation

### Constrain what can be visible

[The 12 bays](../arc/rooms.inc) vary in length, width, wall treatment, wave count and the position of the breaker. Stairways and lifts alternate with level passages. Only one shutter can move at a time. A ray can reach through an open shutter into the neighboring bay and cross one set of risers. Up to two sentries are active together. These limits keep the number of intersections manageable even at the longest sightlines.

[The CPU](../arc/cast.inc) intersects rays with boundaries, checks the aperture and projects 32 columns. A turn in a closed bay can [reuse intersections](../arc/turn.inc) for the same world direction and reproject them for a different screen column. Moving or changing the conditions for reuse forces a fresh intersection. Enemy movement, contact, fire, door position and floor height are live game state.

### Give each column two useful edges

The [Vault renderer](../arc/vault.inc) keeps a finer distance estimate for wall edges than it needs to choose the wall texture. Adjacent samples share an averaged endpoint in two-pixel vertical increments. A [lookup table](../arc/vault.py) converts a pair of endpoints to a row and one or two tile IDs. Four vertical phases, seven slope choices and six continuations need 34 reusable edge shapes each for ceiling and floor.

At a discontinuity the renderer preserves the hard corner. Door openings and crossing steps use their own geometry. The tables contain small shapes and arithmetic results. There is no library of finished camera images.

### Put the light in the room

[The lamp pass](../arc/light.inc) starts with a fixture in room coordinates. The lower deck is zero, the source is at 32 and a sentry's representative point is six units above its local floor. For floor elevation `h`, the horizontal displacement from enemy to shadow on each axis is approximately

```text
(enemy - lamp) × 6 / (26 - h)
```

Four [lookup rows](../arc/radiance.py) cover heights 0, 4, 8 and 12. The projected offset is rounded and clamped to ±12 per axis, then bounded by the room. The camera projects the new point. A small, medium or large group of dithered tiles depends on depth. A surface test keeps the stamps off walls and risers. The glow belongs on the ceiling. Enemy shadows disappear when their owners are gone. Moving the lamp shifts the highlights and shadows even if the camera stays put.

In the Vault lamp test, compare refreshes 224 and 226. The bright part of the floor moves left. All 63 darkened pixels beneath the sentry shift right by one tile. [The two control images agree at every pixel](../evidence/lab/vault/shadow.json). The [portrait clip script](../check/shadow.py) marks just those pixels in the magnifier.

This approximation produces contact shadows on horizontal surfaces. It omits arbitrary silhouettes, inter-object shadowing and per-pixel light transport. The ordinary NES 16×16 palette restriction remains visible, especially where surfaces change inside one attribute area.

### Budget display time independently of drawing time

Vault masks the side columns to show 240×184 pixels. The CPU transfers 736 tile numbers, 56 attribute bytes and 16 counter tiles per completed view, **808 bytes** in two halves. Sprite data transfer is separate. The [MMC3 interrupts](../arc/transfer.inc) select the instrument graphics at scanline 192 and provide a short blank interval below the panel. A sprite-zero timing check at (80, 217) monitors the split. The CPU and PPU work on different pages until the new page is ready.

The NTSC CPU has about **59,561 cycles for two refreshes**. In the endurance run, the drawing code averaged 37,325 cycles per active view and peaked at 45,927. Simulation, drawing and queue work together averaged 38,698 and peaked at 47,663. The two-refresh interrupt windows averaged 11,298 cycles. Those foreground figures exclude interrupt time and waiting for the sprite buffer. Different peaks can occur in different views. Subtracting averages does not yield a guaranteed free block of cycles.

The tightest measured margins were **257 CPU cycles** from the last tail transfer to vertical blank and **230 cycles** from the last NMI graphics access to the configured deadline. Hardware timing, mapper behavior and sprite evaluation deserve a physical check even after successful emulation.

### Compare tradeoffs yourself

| Image | Visible world | Instrument area | Pacing in the measured run |
| --- | --- | --- | --- |
| `vault.nes` | 240×184, sloped edges and ceiling glow | Tall | 2 refreshes |
| `meter.nes` | 240×184, gridded surfaces | Tall | 2 refreshes |
| `lit30.nes` | 240×200, gridded surfaces | Short | 2 refreshes |
| `lit25.nes` | 240×200 | Short | 3, 2, 3, 2, 2 |
| `lit20.nes` | 240×200 | Short | 3 refreshes |

[Replay the tests](TESTING.md) or switch between the three 30 Hz builds during a paused replay in the [offline player](../web/). Their controller recordings are identical. The other two schedules each have a separate input movie.
