# Hangar Lights on an MMC3 cartridge

The test starts at the bottom of the Hangar computer-room steps. At the top a guard can still shoot you. Pause there, change one button and replay from reset. If you fire at the right instant, the bullet, the guard’s shadow and your health all tell the same story.

[Play the comparisons](../web/) · [Build and run](../README.md#start-playing) · [Measured data](../evidence/flight/) · [Physical console procedure](BOARD.md)

## Two small experiments

The [landing test](../check/gallery.py) takes the first 1,391 input bytes of the exit run. It lets the player stand still, then supplies a short sequence of buttons. All four runs start from power-on on exactly the same NTSC cartridge. Numbers below are zero-based TV refreshes. The offline player lets you step through them and take over.

| Button in the player | Input change | What to look for |
| --- | --- | --- |
| Compare lamps | `control` to `off` adds Select + B for one poll at 1,422 | At 1,500 the camera and guard agree. The fixture, pool and contact shadow account for all 2,017 changed pixels. |
| Compare shots | `pacifist` to `tap` adds A for one poll at 1,635 | Both runs switch lamps four times. The extra shot leaves 75 health, 36 rounds and four kills. With A released, the guard survives and you finish with 71 health, 37 rounds and three kills. |

In the lamp pair the guard moves eight pixels left between refreshes 1,440 and 1,500. The left edge of the shadow moves from x=104 to 96. By 1,700 the shadow difference has fallen to zero while the ceiling and floor pool still differ. The test checks the [raw RGB pixels](../evidence/flight/lights/gallery.json) before video encoding. Holding the lamp chord or pressing Select slightly earlier produces the same pictures as single taps over all 1,721 refreshes. A separate door test checks that using the lamp chord leaves the door and sound mode alone. B by itself then raises the door.

### Elevation is part of the game state

Follow the [exit recording](../check/inputs/demo.pad) in the uncut film. The [route report](../evidence/flight/lights/routes.json) lists the actual page changes. Looking down shifts the horizon. Climbing changes world position and how near and far surfaces project.

| Native refresh | Observation |
| --- | --- |
| 474–1,349 | The player climbs from −8 through 8, 24, 40, 56, 72 and 88 to 104. Eye height settles 40 map units above each tread. |
| 1,196 | The player stands at 56 and a guard at 104. |
| 1,825 | Looking back down, feet stay at 104 and eye at 144. The look control reads −10. |
| 1,908–2,028 | The player descends both flights, landing at −8. |
| 3,090–3,138 | The door in sector 4 rises from closed to 72 in nine increments. The last visible stripe moves from row 159 to 55. |
| 5,902–6,001 | Sector 70 lifts the player 152 units from −48 to 104. At fixed X, Y and heading, the guard below moves down the picture. |

The [pixel check](../verify/sector_capture.py) locates the guard’s shirt from the cartridge’s character patterns and accounts for overlap with the sight. Its first green row goes from 73 to 141 before the guard is clipped. [Capture report](../evidence/flight/lights/ntsc/capture.json)

An independent [step test](../verify/stair_byte.py) edits a single floor byte in disposable cartridges. The same controller input climbs 16 and 24 units, changes the projected rows of the guards and hits a target. A 32-unit step stops the player one sector short and the shot misses. This is a collision and aiming test. The timing runs always use the unmodified game.

## How the light follows a guard

[Halls of Karmak](https://www.bxfoundry.com/karmak_nes/) by Benj Edwards shows how much detail can come from a few well-placed gradients and carefully budgeted sprite art. Our [MMC5 measurements](../study/mmc5/) found 152 distinct background patterns drawn from 31 graphics banks in the first hall. Extended attributes let neighboring 8×8 tiles select different graphics banks and palettes. Of 140 sampled 16×16 regions, 35 mixed palettes. The mapper also provides an integer multiplier. The trace cannot tell us which equations used it.

Hangar keeps the existing **MMC3** board. Four neighboring 8×8 background tiles share a palette. The 2A03 has no multiply instruction. The solution uses the software already projecting the ceiling fixtures, then asks a smaller question for each visible guard.

1. [Project the ceiling grid](../src/portals/lights.inc) in depth order. Retain the first source whose center can reach the visible deck. The source can be above the screen while its pool is still visible below.
2. Project the pool onto the floor relative to eye height. Only eligible steel or blue floor and seam tiles can receive light. The pattern lookup maps every other tile to itself.
3. [Cast the shadow](../src/portals/worklights.inc) from the visible actor’s feet. The guard’s own floor determines the vertical separation to the light. Extend a ray through a point eight map units above that floor to estimate the offset. A patch stays under the feet when there is no usable source.
4. Use a short, quantized offset. The palette family stays the same. A patch cannot overwrite wall tiles or consume an extra hardware sprite. When the guard leaves the visible actor list, the next page needs no special erase operation.

For the projection, let `H` be the lamp height above the guard's floor in eight-unit steps. Let `D` be lamp depth divided by actor depth. The unrounded screen displacements for the sampled point are approximately

```text
dx = (actor_x − lamp_x) × D / (H − D)
dy = (foot_y − horizon) × (D − 1) / (H − D)
```

The CPU subtracts logarithmic depths and uses precomputed thresholds. It limits horizontal displacement to one tile for most actors and two for the largest, and vertical displacement to one tile. The [standalone projector test](../check/cast.py) matches the 6502 routine against the quantized geometric model in [34,864 cases](../evidence/flight/lights/shadows.json). This is a local shadow with coarse edges. It does not trace the silhouettes of limbs or test arbitrary occluders between light and actor.

The [art compiler](../src/portals/worklights.py) reduces the pool and shadow to six reusable gradients each, with separate patterns for two floor materials. Those 24 tiles occupy the last free background slots. It also shades the copper vents, steel risers and CRT traces, gives each uniform row a palette and uses a separate color group for the glove. CHR ROM remains 16 KiB.

## Where the cycles went

The display is a **256×240** NES picture. Inside it the world occupies 240×200 visible pixels with a masked strip at either side. The engine projects 32 columns and can clip their edges in four-pixel bands. Texture and sprite detail come from the smaller pixels in each pattern. A full page takes two transfers of 432 bytes each. Queueing the next page lets the CPU prepare another view while an interrupt finishes the upload.

* The [portal walk](../src/portals/edges.inc) reads parallel edge tables and shares endpoint calculations. During a turn the CPU retains a wider angular range around the previous reversal. If the player moves, it rebuilds the affected geometry.
* The [wall pass](../src/portals/paint.inc) shares plane projections and wall addresses, combines stair-edge writes and skips whole subtrees once their openings are covered. Reusing addresses still leaves heights and clipping under runtime control.
* The [actor pass](../src/portals/objects.inc) keeps a short list of nearby candidates, ranks visible ones during the wall pass and writes the selected sprite rows directly. Only two world actors can be drawn at once.
* The two switchable program windows now have distinct jobs. Register R6 selects working code or data at `$8000`. R7 supplies the PPU upload routines and lighting tables in bank 61 at `$A000` when needed. Bank 55 holds simulation code and the light pass. See the [bank map](ENGINE.md#fitting-a-picture-into-the-ppu-schedule).

| NTSC controller run | Prior mean draw cycles | Lights mean | Lights 95th percentile | Gaps over three refreshes | Views/s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Stairs to exit | 66,772 | 63,729 | 103,577 | 322 / 2,794 | 22.88 |
| All 29 | 62,012 | 59,565 | 95,234 | 308 / 4,067 | 24.24 |
| Corridor | 67,392 | 64,984 | 94,012 | 80 / 773 | 22.29 |
| Stair overlook | 85,315 | 74,306 | 82,443 | 92 / 1,374 | 20.17 |

The [previous renderer](https://github.com/RobVanProd/Nesdoom/tree/f51dc12f7640d1e8504def317205bed6b7dfe66d) averaged 17.84 views/s at the overlook. There, the number of gaps longer than three refreshes fell from 432 of 1,216 to 92 of 1,374. That share fell from 35.5% to 6.7%. Even so, the [six individual sweeps](../evidence/flight/lights/ntsc/overlook.json) averaged between 18.77 and 21.85 views/s on Nestopia. The same inputs run at different page timings, so the samples need not be identical poses. See the [fixed-pose checks](../evidence/flight/) for a separate comparison.

Three NTSC refreshes give roughly 89,342 CPU cycles. At the overlook, mean foreground work including simulation and submission was 76,023 cycles. The separate interrupt measurement averaged 12,770 for three-refresh windows with two uploads. That leaves little margin. Some views take much longer than average. The exit and sweep recordings contain intervals as long as six refreshes. The evidence supports a variable rate. A locked 20 FPS across E1M1 remains open.

## Reproduce the demonstration

Start with the [build setup](../README.md#start-playing) and the [emulator tools](TESTING.md#2-build-the-measuring-tools). Export `WAD`. Leave Python assertions enabled. The following commands build the two editions and matched FM2 inputs. The comparison buttons in the player use the same `.pad` files generated here.

```sh
make sectors sectors-lit arc
python check/gallery.py build/sectors-lit/Nesdoom.nes build/sectors-lit/gallery > build/sectors-lit/gallery.json
python check/movies.py build/arc build/play-kit --hangar build/sectors/Nesdoom.nes --lights build/sectors-lit
```

For FCEUX 2.6.5, use New PPU, default speed and one NES controller. Load `Hangar-Lights.nes`, then `Hangar-Lights-Exit.fm2`. The other seven recordings cover all 29 enemies, the overlook, the corridor comparison and the two pairs above. A movie contains controller bytes. The playable cartridge accepts a fresh route on every reset. The optional self-test cartridge has a fixed test sequence and is labeled separately.

For the three films install FFmpeg with libx264, ffprobe, Open Sans and DejaVu Sans Mono in the Linux paths listed in [flight.py](../check/flight.py). Allow about 4 GiB of scratch space.

```sh
sh check/film_hangar.sh
```

This writes `build/film-lights`. The raw files stay in `build/sectors-lit/gallery`. The annotated phone film uses real-time excerpts. The comparison film pauses briefly to inspect the two runs. The large 3× uncut recording keeps all 7,727 callbacks and the emulator soundtrack. The captions, button diagrams and counters around the game picture come from the host. The annotated cuts convert the 60.0988 Hz timestamps to 60 Hz. A [decode test](../check/flight_check.py) compares each encoded game window to the original luma, checks page coverage and correlates decoded audio with the input.

### Optional side-by-side reference

If you have the original 744×700 clip identified by [this SHA-256](../evidence/flight/lights/reference.json), compare its full 34.73 seconds to the corridor route. Choose **Corridor** in the player to try the route yourself or play the matching `Hangar-Lights-Corridor.fm2` on FCEUX. The left half plays every source frame twice. The right half shows 2,087 NES refreshes sampled at 60 Hz, with the game’s audio. The runs follow different paths. The game’s 32 strips produce visible steps on diagonal edges. The reference file contains 30 video frames per second and supplies no register trace for measuring its own rendering rate.

```sh
mkdir -p build/corridor
build/tools/nestopia build/sectors-lit/Nesdoom.nes check/inputs/corridor.pad \
  build/corridor/corridor.csv build/corridor/corridor.rgb build/corridor/corridor.s16
python check/compare_clip.py /path/to/reference.mp4 build/corridor build/compare.mp4
```

The script decodes the result, checks both windows against their sources and verifies that every displayed game page survives the conversion. The reference stays outside the ROM and this source tree.

For independent verification use the [test commands](TESTING.md#hangar) and [physical cartridge checklist](BOARD.md). The current evidence covers emulator execution. It cannot authenticate a third party’s video or certify a physical console.
