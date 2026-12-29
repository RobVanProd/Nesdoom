"""Hand-authored two-bit tiles. All art for Arc Fault builds without a WAD."""

from pathlib import Path
import sys
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from font import glyph


def bits(im):
    """Convert an eight-pixel square to the two CHR bitplanes."""
    a = list(im.get_flattened_data())
    assert len(a) == 64 and max(a) < 4
    return bytes(
        sum(((a[8 * y + x] >> b) & 1) << (7 - x) for x in range(8))
        for b in range(2)
        for y in range(8)
    )


def tile(f):
    im = Image.new("L", (8, 8))
    im.putdata([f(x, y) for y in range(8) for x in range(8)])
    return im


def draw_text(im, x, y, t, c=3, s=1, sep=None, slant=0):
    d = ImageDraw.Draw(im)
    for ch in t.upper():
        for j, row in enumerate(glyph.get(ch, ())):
            for i, flag in enumerate(row):
                if flag == "1":
                    x0 = x + i * s + round(slant * (6 - j))
                    y0 = y + j * s
                    d.rectangle((x0, y0, x0 + s - 1, y0 + s - 1), c)
        x += sep or 6 * s


def patterns():
    import panels

    return panels.atlas()[0].copy()


def small_font(bank, start):
    chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-:+/"
    codes = {" ": 0}
    for i, c in enumerate(chars):
        im = Image.new("L", (8, 8))
        draw_text(im, 1, 1, c, 3)
        bank[start + i] = bits(im)
        codes[c] = start + i
    return codes


def xy_tiles(im):
    return [
        bits(im.crop((x, y, x + 8, y + 8)))
        for y in range(0, im.height, 8)
        for x in range(0, im.width, 8)
    ]


# The first scanline of the status bar can be fetched on either side
# of the MMC3 R1 split. These playfield tiles have a blank row zero.
# Duplicate the digits at the same IDs on the HUD page. The map retains
# its contiguous numeral range for arithmetic in the text renderer.
DASH_DIGITS = tuple(range(179, 216, 4))
DASH_ALIASES = {"R": 232, "Y": 233}


def graphics():
    # Two four-kilobyte pattern tables, title page and HUD bank.
    all_tiles = [bytes(16)] * 1024
    import grid

    base = patterns()
    grid.patterns(base)
    all_tiles[:256] = base
    all_tiles[257] = bits(tile(lambda x, y: int(x == 0 and y == 7)))
    all_tiles[258:260] = [bits(tile(lambda x, y: 1))] * 2
    from sprites import assets

    assets(all_tiles)
    hud = [bytes(16)] * 256
    codes = small_font(hud, 128)
    global zero
    zero = codes["0"]
    for n in range(168, 178):

        def symbol(x, y):
            if n == 168:
                return 2 if y == 4 else 0
            if n == 169:
                return 1 if (x + y) % 4 == 1 else 0
            if n == 170:
                return 3 if 1 <= x <= 6 and 1 <= y <= 6 else 1
            if n == 171:
                return 3 if (x - 3) ** 2 + (y - 3) ** 2 <= 6 else 0
            if n == 172:
                return 3 if abs(2 * x - 7) == abs(2 * y - 7) else 0
            if n == 173:
                return 2 if x in (2, 5) else 0
            if n == 174:
                return 3 if y == 4 or x == 4 else 1
            if n == 175:
                return 2 if x == 0 or y == 0 else 0
            if n == 176:
                return 1 if y == 1 or y == 6 else 0
            return 2 if (x + y) % 4 < 2 else 1

        hud[n] = bits(tile(symbol))
    hud[254] = bits(tile(lambda x, y: 1 if y == 1 and x == 0 else 0))
    for i, n in enumerate(DASH_DIGITS):
        hud[n] = hud[codes[str(i)]]
    for c, n in DASH_ALIASES.items():
        hud[n] = hud[codes[c]]
    codes.update(DASH_ALIASES)
    all_tiles[768:896] = hud[128:]
    dash = bytearray(128)
    for i, t in [(1, "HP"), (8, "ARC"), (16, "BAY"), (25, "KO")]:
        dash[64 + i : 64 + i + len(t)] = bytes(codes[c] for c in t)
    dash[106] = 254
    for idx in (*dash[64:96], *DASH_DIGITS):
        for source in (base, hud):
            assert source[idx][0] == source[idx][8] == 0, (
                idx,
                "non-blank first HUD row",
            )
    from title import screen

    title, stream = screen()
    all_tiles[512:768] = title
    return b"".join(all_tiles), dash, bytes(stream), zero
