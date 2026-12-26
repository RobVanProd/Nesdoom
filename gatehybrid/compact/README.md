# Exact V21 storage prerequisite — V27-R

Not a visual upgrade, but a verified same-world storage milestone. Original
35,699 four-ray records occupied 35 physical 8KiB banks. Encode a 3-bit
boundary mask in the 16-bit reference, store only runs of equal 16-bit ray
states, and bin-pack each 256-record chunk without crossing a mapper bank.
All 180,864 actual compressed references decode their original four
words exactly. 178,736 logical record bytes / 182,784 packed, 23 banks
instead of 35: **12 real freed banks, 98,304 bytes**. Other data banks and
the original 256KiB CHR are preserved.

The first raw-file recovery omitted per-bank padding; reject it. Corrected
decoder alone dropped worst cycle margin 245→217; reject that too. Exact
render-state load/store hoisting recovers minimum 644 cycles on the five
hard measured routes. The full 23-stream two-stock-core panel has
140,872 non-title callbacks with identical world/actor/item/combat states,
OAM, scenery and wall hashes. FCEumm full RGB exact. Nestopia sees small
timing-sensitive sprite-raster differences (maximum 217 pixels in the
hard combat route, identical source OAM, no scene/HUD changes).
No missed native publications. Strict standard MMC5, 1MiB PRG,
256KiB CHR, 1KiB ExRAM; no physical cartridge test.

Fresh independent recompaction and assembly reproduce ROM SHA256
`9189396a551af4c4fe9f69b38660927f117114b7bbcc9c3906067456d2cb06bf`.
No WAD, generated ROM, images, or soundtrack supplied in this source tree.

From the repository root, with the exact original V21 generated data and
cc65 on PATH, run:

    python3 gatehybrid/compact/compact_runs.py V21_GENERATED_DIRECTORY work
    src="$(realpath gatehybrid/compact/game.s)"
    cfg="$(realpath gatehybrid/compact/cart.cfg)"
    (cd work && ca65 -I . "$src" -o game.o && ld65 -C "$cfg" game.o -o compact-base.nes)
    python3 gatehybrid/compact/patch_palette.py work/compact-base.nes work/compact.nes

The final three original V21 local-palette immediate constants are the
same as the prior verified ROM; this does not add new art or sound.
