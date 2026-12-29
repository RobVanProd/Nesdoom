# Inspecting the light in Halls of Karmak

Run the two-ROM comparison below and open `build/mmc5/Inside-the-Light.html` offline. Use the scene buttons to view the same first-hall shot in two releases or a separate view of the author's Light Lab. The bank and palette views come from the mapper at fetch time. The magnifier shows the final screen including sprites.

## Repeating the measurements on Linux

Use Python 3.10 or later with NumPy and Pillow, Git, patch, GNU Make, GCC and G++. Download both ROMs from [BX Foundry](https://www.bxfoundry.com/karmak_nes/), including the [earlier build](https://www.bxfoundry.com/karmak_nes/?v=noshadows). The source tree contains no Halls of Karmak cartridge data or images. Run from the repository root. It only accepts two specific builds, which it verifies against the SHA-256 digests published in the author's web player. Later releases will need separate measurements.

```sh
sh study/mmc5/reproduce.sh Halls-of-Karmak-1.6.0-preview.10.nes Halls-of-Karmak-1.5.8-preview.1.nes
```

The command extracts upstream Nestopia revision f7f5868259ded630f4d6a6cb5837d11425b37864 in a fresh directory, applies observe.patch and compiles a temporary libretro core. Set NESTOPIA to a local checkout containing that revision to work offline. The program records the return values from MMC5's multiplier, CPU register writes and the actual extended attributes and tile numbers on scanlines 4, 12, 20 and so forth. It runs both power-on input movies without savestates or pokes. It checks the multiplier products and reconstructs the HTML from the pixels and the graphics selected in those samples. The extra diagnostic columns in the generic test host's CSV follow a different game and do not enter this analysis.

## What to expect

| Scene | Refresh | Addresses | Distinct 16-byte background patterns | 4 KiB banks | Mixed 16×16 regions out of 140 |
|---|---:|---:|---:|---:|---:|
| Earlier hall | 224 | 83 | 74 | 18 | 37 |
| First hall | 224 | 179 | 152 | 31 | 35 |
| Light Lab | 386 | 332 | 292 | 29 | 47 |

With the Start input, refreshes 200 to 559 inclusive in the newer build produced 25,023 multiplier result-byte reads. A result can be read in parts. The count alone cannot identify the computations. Changed patterns and final RGB values describe a pair of views, including any changes between releases. These captures do not establish whether another video was interactive or whether this build runs on a specific physical cartridge.

## What is on the screen

There are 441 solid-background tiles among the 660 first-hall positions. Below them, columns 1–30 of rows 23–26 use 103 distinct patterns among 120 status locations. The sprite comparison reads the PPU object list immediately after DMA. At refreshes 223 and 224, the 14 entries for the gun match exactly. Scanline 92 uses seven entries in one refresh and four in the other, with one identical entry. The total across the pair would exceed the NES limit of eight on that line. These are nominal sprite rectangles. Individual transparent pixels do not release slots.

## How quickly the background changes

The file pages.py counts changes to the MMC5 nametable page at display fetch time. It cross-checks the PPUCTRL page bit and each of the 704 tile numbers and extended attributes in rows 1 to 22. In the current first-hall build the CPU writes the numbers in two bursts of 352, plus other writes for palette and status. The earlier build sends longer bursts. Writes to MMC5 extended RAM are counted separately.

| Start run | First and last page switches | Intervals | Background pages/s |
|---|---|---|---:|
| With lights | 201 to 559 | 149 of two refreshes, 20 of three | 28.3707 |
| Earlier release | 201 to 558 | 119 of three refreshes | 20.0329 |

The window is refreshes 200 through 559 inclusive. The rate divides the interval count by elapsed emulated time from the first switch to the last at 60.0988139 Hz. A held page may have moving sprites, and a page change may show identical content. These two runs take about six seconds each. The measurements do not isolate the speed cost of lighting.

The [timing](../../evidence/lab/mmc5/pages.json) and [graphics](../../evidence/lab/mmc5/graphics.json) reports are machine-readable. Repeating the experiment writes fresh copies under `build/mmc5`. The observer records uncompressed temporary logs in its own temporary directory and removes them when the script exits. Allow about 500 MiB of scratch space.

Halls of Karmak and the screenshots are by Benj Edwards, BX Foundry. The observer patch derives from Nestopia, distributed under GNU GPL version 2 or later. See COPYING. No emulator binary is bundled.
