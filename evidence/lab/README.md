# Measurements for the renderer branch

These reports describe emulators and CPU models. A physical NES result would be a separate measurement. [How to run the tests](../../docs/TESTING.md) · [Build the cartridges](../../README.md#start-playing)

## Arc Fault

Start with [Vault's cartridge hash](vault/board.json) and [the controller input](../../check/inputs/arc/lit30.pad). Use these files to answer separate questions.

| Question | Evidence |
| --- | --- |
| How long did the route last, and what happened in each bay? | [Active play](vault/tour.json) |
| Did the camera move and the pixels change? | [Motion and shot counts](vault/motion.json) |
| Does a register trace confirm the published page count? | [PPU writes](vault/ppu.json) |
| What were the CPU costs and tightest transfer margins? | [Drawing and video timing](vault/tour-cycles.json) |
| Do Nestopia, Mesen and FCEUmm agree on the game? | [Cross-core results](vault/compare.json) |
| Does switching the lamp affect gameplay? | [State comparisons](vault/lamps.json) · [Pixels at refresh 180](vault/pair.json) · [Shadow displacement](vault/shadow.json) |
| Do the displayed counters match the cartridge patterns? | [Instrument pixels](vault/gauges.json) |
| What happens when looking up or down in a difficult spot? | [Held view](vault/hold.json) · [Repeated turns](vault/wag.json) |
| Which additional tests ran? | [Controller cases](vault/controls.txt) · [Synthetic drawing cases](vault/poses.txt) |

The active interval starts on the first displayed page and ends on the last page in play. The total in the PPU report includes the victory screen. A page can contain unchanged pixels. Counting a scrolling TV refresh as another projection would inflate the rendering rate.

| Edition | Active pages | Views/s | Spacing in NTSC refreshes |
| --- | ---: | ---: | --- |
| [Vault](vault/) | 10,015 | 30.04941 | 2 |
| [Meter](meter/) | 10,015 | 30.04941 | 2 |
| [Lit 30](lit30/) | 10,015 | 30.04941 | 2 |
| [Lit 25](lit25/) | 8,336 | 25.04117 | 3, 2, 3, 2, 2 |
| [Lit 20](lit20/) | 6,693 | 20.03294 | 3 |

The 25 Hz [comparison report](lit25/compare.json) records 37 Mesen and 39 FCEUmm differences in a progress marker for the picture under construction. It checks the other 83 fields and requires exact page timing. Review the [comparison code](../../check/circuit.py) for the accepted adjacent markers. The capture also tracks the fixed one-tick NMI offset for FCEUmm.

## Hangar

[Matched NTSC routes](hangar/routes.json) include timing, the input hashes, the earlier cartridge and the steps, eye, elevated guard, door and lift checkpoints. The [cold](hangar/cold.txt) and [turning](hangar/reverse.txt) drawing comparisons run the two versions through the same synthetic poses. [Map coverage](hangar/coverage.txt) is a host computation.

[NTSC](hangar/ntsc/) and [PAL](hangar/pal/) each include normal-controller replays, the diagnostic boot, a negative test, one-button comparisons, the single-byte stair experiment and cycle observations. The diagnostic image has its own digest. It injects controller input automatically.

## Independent replay and reference checks

The [standalone FCEUX results](fceux/) cover the 14 packaged movies plus two new movies saved after [turning and shooting](../../replays/ArcFault-Vault-My-run.fm2) or [changing lamps](../../replays/ArcFault-Vault-Lamp-takeover.fm2). Hangar's endpoint and geometry checks allow differences in the total number of displayed pages across cores.

The [WebAssembly checks](web/replays.json) use the compiled Nestopia core separately from the native run and compare game values on each refresh from index 92. See the [browser test](../../web/check.cjs) for controls and file export. The takeover length [reported here](web/browser.json) depends on when keyboard events arrive.

The [MMC5 measurements](mmc5/) come from two public Halls of Karmak releases. They are independent of the two games built by this project. Use the [measurement scripts](../../study/mmc5/) with the corresponding versions.
