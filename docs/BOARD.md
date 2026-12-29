# Cartridge and console test

This page covers Hangar’s 16 KiB graphics hardware and diagnostic cartridge. Use the [current hashes and diagnostic reports](../evidence/flight/) for this branch. For Arc Fault’s 128 KiB graphics hardware see [the Vault checklist](TESTING.md#4-verify-on-a-real-console).

**Hardware target, emulator-verified.** No physical console or board was attached during development. The measurements in the repository are emulator results. Use this page to record a separate bench result.

## Cartridge

Use an NES 2.0 compatible flash cart with full mapper 4 support or a compatible MMC3 board. Match the ROM to the console region. A 60 Hz setting on a PAL clone does not identify its CPU or PPU timing.

| Setting | Value |
| --- | --- |
| Console | NTSC NES with 2A03 and 2C02, or PAL NES with 2A07 and 2C07 |
| Mapper | MMC3, mapper 4, submapper 0 |
| PRG ROM | 512 KiB, 64 banks of 8 KiB |
| CHR ROM | 16 KiB, banked in 1 and 2 KiB units |
| Cartridge work RAM | 8 KiB at $6000–$7FFF, volatile |
| Mirroring | Vertical, two independent horizontal pages in the NES’s 2 KiB CIRAM |
| Peripherals | Normal controller on port 1, no expansion audio |
| Extras | No battery, trainer, four-screen RAM or additional processor |

The 540,688-byte `.nes` image includes a 16-byte header. Load the complete image on a flash cart. For a discrete board, `make chips-lit WAD=...` for Lights or `make chips WAD=...` for standard writes the headerless `Nesdoom.prg` and `Nesdoom.chr` in each playable region directory. `python3 verify/cartridge.py path/to/Nesdoom.nes --split` also works for a diagnostic image. Check the actual board’s memory sizes, pinout, voltage and mapper wiring before programming. The final 8 KiB of program ROM contains the reset stub and vectors.

In an emulator use the correct system region, normal CPU speed, the hardware sprite limit, no cheats or run-ahead, and the full 256 × 240 picture for inspection. Check the single status row at lines 208–215 and the blank border below it. The timing pixel sits at (80, 217). While playing, the picture between scanlines 8 and 207 has eight black pixels on each side. Its brightness uses all three PPU color-emphasis bits. Emulators, RGB mods and capture devices can differ in how they reproduce those colors.

## Run the self-test

With `WAD` exported, choose a row. The ROM is `build/<target>/Nesdoom.nes`. Each diagnostic uses the same graphics and map as its corresponding playable build.

| Edition | Playable | Controller-free diagnostic |
| --- | --- | --- |
| Lights · NTSC | `make sectors-lit` | `make sectors-test-lit` |
| Lights · PAL | `make sectors-lit-pal` | `make sectors-test-lit-pal` |
| Standard · NTSC | `make sectors` | `make sectors-test` |
| Standard · PAL | `make sectors-pal` | `make sectors-test-pal` |

Select the matching **test** image and cold boot. It starts automatically. Leave it running for about 2 minutes 9 seconds on NTSC or 2 minutes 35 seconds on PAL.

The diagnostic calls the usual controller routine and then substitutes a compressed port-1 sequence. It uses the same renderer, map and graphics as the playable ROM. During the run it checks eight conditions on the page selected for display.

1. An enemy on −8 is projected while the player stands on +40.
2. An enemy on +104 is projected while the player stands on +72.
3. The player faces back down the steps from the upper landing with the eye at +144.
4. The player returns to the floor at −8.
5. The first door passes through an intermediate opening.
6. The player is on the lift at −48.
7. The player is on the lift while it rises.
8. The player reaches +104 on the lift.

On the lift, the player must be on the deck with the eye 40 units above it. To finish, the cartridge checks the exit position, heading, mode, 19 shots, 19 hits, 21 rounds left, all four doors and the error counters. It displays a large **green PASS** or **red FAIL** and stays there until reset. A hang, a corrupted picture or a missing result needs investigation even if a different boot passed.

A PASS checks internal state and timing flags. The console has no way to read back what the TV displayed. Inspect the picture and sound as well. The diagnostic hook adds CPU work after the last PPU write, so render timing and remaining health can differ slightly from the playable build.

## Check the interactive build

1. With power off, select the playable cartridge. Cold boot, press Start, then use reset and verify the title returns.
2. Walk forward, turn left into the computer room with the wide stairs and climb the middle. Turn to either side on the third tread to find a guard below. Hold Select and Down to look over the upper landing.
3. Return down the stairs. Try stepping off the side of the third tread. You should land on the low floor and be unable to climb the 48-unit drop directly.
4. Face a striped door. When the center of the status row shows `B //`, release the D-pad and tap B. Push forward while it opens. The opening must reach 56 units before the player fits.
5. Reach the southern passage after the slime pool. Crossing the threshold opens the hidden wall. Return north across the trigger by the pool, then run through the new passage to the lift on the east side. The deck waits at the bottom for about three seconds on NTSC. If it leaves, cross the trigger again. Start pauses both the map action and the lift.
6. Turn in both directions next to a big door. Look for pixels from the other page leaking through the side borders. The sprites in the room should pan with the walls. The sight, pistol and dashboard should stay centered. Check for a flickering line along the dashboard split, torn columns, or persistent damage tint.
7. Check firing, music, sound-mode changes and the exit switch. Repeat after a warm reset. Record continuous footage of a route of your choosing on the playable cartridge as well as the diagnostic screen. Include a clear view of the controller and the cartridge configuration.

For Hangar Lights, release the D-pad and hold Select while tapping B. Check that the floor pool and shadow switch off together. Repeat to restore the light. At a closed door, this combination must leave it closed. Release both buttons and tap B alone to raise it.

## Record a physical result

Keep emulator and console evidence separate. Record the power-on, the board or flash-cart menu and the TV together if possible.

| Field | Bench observation |
| --- | --- |
| Date, region, console revision, CPU/PPU if known | |
| Board or flash cart and firmware | |
| Playable and diagnostic SHA-256 | |
| Cold boots and warm resets attempted | |
| PASS, FAIL, hang, point of failure | |
| Door, lift, stairs, combat, pause and audio observations | |
| TV or capture chain and overscan settings | |
| Link to continuous footage | |
