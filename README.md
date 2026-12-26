# Nesdoom V10 — actual source pickups and robust native cadence

A native, reduced E1M1 port for NTSC NES using **standard MMC5, 1 MiB
PRG ROM, 256 KiB CHR ROM and built-in 1 KiB ExRAM extended attributes**.
32 angular rays; the V9 256×144 (18 projected tile rows) viewport/material
fit is unchanged. No additional CPU, host rendering, movie frames, music
or sound. Emulated, not physically tested on a cartridge. Not full Doom.

## Gameplay additions

All 23 original health/ammo placements reachable in the conservative grid
are imported from the owner's supplied WAD: health bonuses (+1), stims
(+10), medkits (+25), clips (+10) and ammo boxes (+50). Some original THINGS
are outside the conservative reachable grid and remain omitted. Collect on
entering the correct source cell when below the simplified 99 HP/ammo cap.
Each item has independent persistent state until explicit restart/reset.
At most four candidate items are considered per cell; at most one actual
item billboard is shown, using source WAD sprites reduced to 16×16 or 8×8.
No billboard is visible through a closed door: source-grid sight is more
conservative than full original Doom. This is not original Doom's complete
inventory/weapon/monster simulation.

A real hit/miss experiment exposed the risk of qualifying only scripted
tours: before optimisation three fresh random-controller streams missed
one, two and one publications respectively. Caching the unchanged
cell/yaw/item revision and selecting only the four potential item IDs
removed most but not all misses. A further exact compression interns the
bottom three attribute bytes of all 3,545 appearance columns into **223
triples**. Their 10,635 original bytes become 4,352 bytes with aligned
indexes/dictionary. The exact byte audit found **0/10,635** differences.
The 6502 now selects the same lower rows using one fixed bank throughout
expansion, eliminating per-column bank switches and an extra traversal.

## Qualification

- Two independent unmodified cores: Nestopia UE (d071ee07...) and FCEUmm
  (b931a1e3...). Twelve input streams per core, 94,068 total screen callbacks.
  Original route, five-spin stress, independent southeast/pool route,
  four pickup hit/miss routes, ammo re-entry, reset/replay and three
  random-controller routes. Zero active NMI/simulation/publication
  disagreements; same gameplay/item state on every corresponding active
  callback. Boot-dependent absolute NMI offset is not gameplay divergence.
- Actual source WAD geometry, not the generated raster alone: 36,486 total
  moving segments across both cores; zero strict one-sided/impassable
  source-line crossings, zero closed source gate crossings. This is a
  conservative raster collision field, not full polygonal Doom physics.
- Ammo hit 37→87; stop one adjacent cell away 37→37. Fire one shot,
  leave and re-enter the collected cell at 86 ammo: no replenishment.
  Source medkit restores 91→99 (cap); adjacent miss remains 91. Reset causes
  identical three collections on the second replay; no duplicate pickup
  state across either run.
- Source-based billboard/RGB evidence in the private owner delivery.
  Independent authentic-core CHR/ExRAM pixel audit: each core matched
  all 15,261,696 held-out static background pixels. Enemy/pickup-visible
  callbacks, gun/crosshair region and the two dynamic floor rows excluded.
  This is a check against actual selected ROM bytes, not screenshot similarity.
- Cycle observer in a separate instrumented Nestopia core found the worst
  prepublication completion in the random-51 panel at cycle 20,652;
  minimum sprite-zero margin **1,848 cycles**. Worst publish span 6,986
  cycles over health-hit, stress and random-51. These are sampled actual
  native cycles, not a proof for every possible input. ExRAM writes occur
  in the lower masked border plus vblank, not during the 144px playfield.
- Hardware-rate distinct motion is bounded by angular and spatial
  quantisation: original tour 1,742/1,830 moving-tick scenery changes and
  2,020/2,112 turning changes. 60.10Hz scene *publication* is real; not
  every tiny movement produces new wall pixels.

See evidence/qualification.json, packing.json, bottom-proof.json,
cycles.json and raster-*.json. V9 source-art fitting evidence is inherited
unchanged where applicable; earlier renderer and gameplay checkpoints
remain separately preserved in the repository.

## Build

Requirements: Python 3 with numpy/Pillow, C++ compiler, cc65/ca65/ld65 and
the owner's original DOOM1.WAD (or the originally supplied doom-box.zip).
Run make WAD=/path/to/DOOM1.WAD. Output build/Nesdoom-v10-pickups.nes.
Clean rebuilding from scratch with the same source/WAD produced exactly:

    SHA-256 7e5be4374f669e858777bd41c12a5e670ff4b771032058583b99067443c44cdb

No original WAD, generated maps/art/profile data, ROM or capture is
redistributed in the source-only GitHub branch. All assets/data are rebuilt
locally from the owner's input. See verify/README.md for recording and checks.
