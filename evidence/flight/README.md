# Recount the Hangar measurements

With a checkout and Python 3.12, run this command from the repository root. The recount uses only the standard library. It needs no WAD, emulator, ROM, video or network connection.

```sh
python check/recount_hangar.py
```

| Cartridge | Whole-run flips | Bytes in complete transfers | Active views/s for demo · sweep · corridor · overlook |
| --- | ---: | ---: | --- |
| [Hangar Lights](lights/bus.json) | 10,113 | 8,737,632 | 22.8769 · 24.2410 · 22.2919 · 20.1699 |
| [Standard](standard/bus.json) | 10,128 | 8,750,592 | 22.9229 · 24.2589 · 22.2631 · 20.2136 |

These results come from emulators. The recount checks saved data. To make fresh traces from a built cartridge see [the emulator instructions](../../docs/TESTING.md#hangar). For a physical bench test see [the board checklist](../../docs/BOARD.md).

## Where the numbers come from

Each edition includes a `traces` directory. The [byte-level reader](../../verify/registers.py) first processes the `.writes.gz` logs with no access to emulator RAM. A record contains a CPU cycle, register address, written value and count of writes to PPUDATA since the previous record. A HUD split writes `$A0` or `$A1` to `$2000` and sets the MMC3 reload via `$C000` six cycles later. This identifies the visible page even when fine scrolling wraps across a nametable.

A flip must follow exactly two half transfers. Each contains 400 tile numbers, 28 attribute bytes and four digits. A wrong burst size, mistimed HUD interrupt, extra transfer or early switch fails the check. For just one register capture, including pauses and end screens, run

```sh
python verify/registers.py evidence/flight/lights/traces/demo.writes.gz --cold
```

The [recount](../../check/recount_hangar.py) then opens the matching `.csv.gz`. These files preserve the controller, page number, camera and selected game state at every callback. It checks the controller against [the original input](../../check/inputs/), the displayed page against the register trace and the intervals against both published reports. The controller byte is ordered Right, Left, Down, Up, Start, Select, B, A from the low bit.

For the active rate, take consecutive flips within each half-open window in `routes.json`. Count the gap if its starting page shows normal play with the map closed. Divide the number of gaps by their summed length in seconds at 60.09881390 Hz. The overlook only includes the interior of each turn. A complete-page change can present identical pixels and a scroll can move pixels between changes. The number of pictures in a video is another quantity.

To refresh the compact records after [making fresh observer captures](../../docs/TESTING.md#hangar), use

```sh
python check/recount_hangar.py --edition lights --pack build/bus-lit
python check/recount_hangar.py --edition standard --pack build/bus
```

## What each report tests

| File within an edition | Test |
| --- | --- |
| [routes.json](lights/routes.json) | Controller hashes, test windows, gap histograms, drawing and simulation cycle distributions, interrupt costs and actual elevation changes. `renderer_lab` is the previous NTSC release at `f51dc12`. |
| [bus.json](lights/bus.json) | HUD writes, transfer counts, register-derived intervals and agreement with the independent gameplay capture. |
| [cold.txt](lights/cold.txt) · [reverse.txt](lights/reverse.txt) | Two runs of 82,848 synthetic CPU cases per edition. Each starts with two memory fills. The first exercises cold projection, the second cached turns. Standard compares tile, attribute, actor, HUD and interaction state. Lights compares underlying surfaces before lighting, actor placement and interactions while allowing intentional changes to the art. |
| [stream-0.txt](lights/stream-0.txt), `stream-2`, `stream-3`, `stream-4` | CPU comparisons at common controller boundaries. Each uses mixed or fixed batches of input. These runs omit video interrupts. |
| [map.txt](lights/map.txt) | Host model of the open portals. 64,465 sampled positions × 256 headings × 32 strips gave 528,097,280 resolved columns with zero coverage errors. |
| [standalone.json](lights/standalone.json) | Standalone FCEUX 2.6.5 New PPU, including exact FM2 digests. All twelve Hangar movies across the two editions reached the checked outcomes. FCEUX delivered one extra page on both overlooks and the standard exit run. |
| [web.json](lights/web.json) | [WebAssembly Nestopia](../../web/replay.cjs) checked against native state from callback 92 onward. Twelve recordings total 59,884 checked refreshes across both cartridges. |

Each `ntsc` and `pal` folder includes `result.json` for gameplay on Nestopia, FCEUmm and Mesen, `timing.json` for the interrupt observer, `overlook.json` for dense views, `one-button.json` for the door, `stair-byte.json` for the floor edit, and `testcart.json` for the controller-free positive and negative self-tests. The diagnostic has its own ROM checksum. The NTSC `capture.json` includes native pixel and audio checks on the exit route.

| Tightest observed margins in CPU cycles, including the overlook | End of lower upload to vblank | Last NMI PPU access to test deadline |
| --- | ---: | ---: |
| Lights NTSC | 183 | 158 |
| Lights PAL | 155 | 301 |
| Standard NTSC | 183 | 140 |
| Standard PAL | 155 | 283 |

These margins measure the safety of the PPU transfers in Nestopia. A long projection can hold the previous page for several more refreshes while every transfer still meets its deadline.

## Lights only

* [Lamp and shot tests](lights/gallery.json) track the guard, changed pixels, health and ammunition. [Shadow offsets](lights/shadows.json) compare the isolated 6502 routine to a geometric model.
* [Film checks](lights/films.json) count frames, check audio and measure luma errors against the original callbacks. The [reference comparison](lights/reference.json) additionally checks both video windows. The external reference has 1,042 encoded frames. Its underlying game timing is unknown.
* [Reproduce the demonstrations](../../docs/FLIGHT.md) for the input sequence, cartridge settings and interpretation of each measurement.
