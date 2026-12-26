# Nesdoom V5 — source-height clipping and source surface colors

A reduced playable adaptation from the owner's shareware DOOM1.WAD. Same passive, standard mapper5 1MiB PRG/8KiB CHR RAM, native NES CPU/PPU, no extra processor, no MMC5 multiplication, ExRAM/expanded attributes or expansion audio. Geometry/visibility are selected live, not prerecorded frames. This is not an unrestricted general DOS engine port.

## Verification
All 4,176/4,175 hardware NMIs produced one simulation tick and scene publication on the full Nestopia/FCEUmm NTSC routes respectively. Both five-extra-spin stress tours likewise passed all 5,464/5,463 NMIs. Exit reached on both. Exact cold replay on Nestopia. Over each 1,830-segment moving route, zero strict crossings of source solid/impassable lines; minimum measured clearance 13.75 units. Physical console and unrestricted actions/performance still unqualified.

An independent source-linedef software reference at **147 matched physical poses** compared center samples of actual emulated tile columns (not host-rendered gameplay). Wall/floor/ceiling agreement against reference rose from **66,547/75,264 (88.42%)** to **68,085/75,264 (90.46%)**. False-wall samples fell from 3,799 to 3,218; source-wall samples missed fell 4,918→3,961. Correctly blue-floor samples rose 104→1,228 of 1,742 source blue-floor samples; blue false positives rose 814→884. Native actual imagery recognizes the blue pool, and portal ceilings are visible. The near staircase at matched frame 1,100 is *worse* (377→284 correct of512); the far pool at spawn is still missing. These failures are retained, not concealed by aggregate scores. Source reference is a distinct geometric comparison, not authentic Doom gameplay or console evidence.

## Renderer changes
- Source height-class portal clipping prevents distant wall spans extending through nearer ceiling/floor openings. Full front-to-back composition would need 19,780 distinct columns/316,480 bytes just for strips, before indexes, so this candidate keeps 1,392 reusable columns with the 200 highest frequency/area upper-lintel variants; other variants keep clipped wall fallback. Existing nearest step overlay remains incomplete for multi-riser stairs.
- Actual owner WAD flats and predominant E1M1 representative wall textures (STARTAN3, BROWNGRN, COMPUTE2, DOOR3). Gray/blue/earth floor pairs come from the first projected source-sector plane intersections across each snapped column. Color uses genuine standard 16×16 PPU attribute quadrants, not additional hardware. Dynamic door rays use neutral floor palettes to retain compact exact gate selection.
- 232 distinct actual five-byte attribute-half patterns, paired and cached; legacy unused V1 strip space reclaimed. Extra local visibility palettes occupy previously unused halves of ordinary PRG banks, and unused fields of the two single-gate banks.
- Early filter from the V4 source-grid enemy LOS atlas and fixed OAM slots for the gun (recomputed only when the firing state changes) give critical CPU headroom. Live enemy aim/damage/kill behavior, controls and physics preserved.
- 256 phase-certified corrections cover 36,212 cell-angle slots; 4-unit normal movement bin, otherwise snapped 32-unit cell geometry. Tangential texture phase and some near geometry still snap.

## Rebuild
Python3+Pillow, GNU Make, C++ compiler and cc65. Supply a legal original DOOM1.WAD, SHA256 1d7d43be501e67d927e415e0b8f3e29c3bf33075e859721816f652a526cac771.

    make WAD=/path/to/DOOM1.WAD
    sha256sum build/Nesdoom-v5-color-patterns.nes

Expected iNES SHA256 eda63587ea332975812dd49837777e7467aff264850737b1ab80d13d096d5a40 (1,048,592 bytes). No provided WAD, generated data, art, ROM, footage or music committed. Start, D-pad, A fire, B use.

See [actual trace results](evidence/results.json), [cycle stats](evidence/timing.json), [source geometry comparison](evidence/source_geometry_comparison.json), and [reproduction](verify/README.md). The source reference uses only the owner's WAD and is separately labeled; it is not a substitute for actual NES gameplay evidence.
