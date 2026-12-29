"""Three-tile-high control panel for the 23-row playfield.

All four displays use the same ten double-height numerals. The top row of
the bezel can be prefetched while R1 still maps the world. Only use tiles
whose first scanline is black in BOTH banks for that row.
"""

from PIL import Image, ImageDraw
from art import bits

TOP = 218
LOW = TOP + 16
LABELS = {
    "H": (5, 5, 7, 5, 5),
    "P": (6, 5, 6, 4, 4),
    "A": (2, 5, 7, 5, 5),
    "R": (6, 5, 6, 5, 5),
    "C": (3, 4, 4, 4, 3),
    "B": (6, 5, 6, 5, 6),
    "Y": (5, 5, 2, 2, 2),
    "K": (5, 5, 6, 5, 5),
    "O": (2, 5, 5, 5, 2),
}

# Each figure fits between the two dark side bearings of one tile.
FIGURES = (
    (30, 51, 51, 51, 51, 51, 51, 51, 51, 51, 30),
    (12, 28, 60, 12, 12, 12, 12, 12, 12, 12, 63),
    (30, 51, 51, 3, 3, 6, 12, 24, 48, 48, 63),
    (30, 51, 51, 3, 6, 14, 3, 3, 51, 51, 30),
    (6, 14, 14, 30, 22, 54, 54, 63, 6, 6, 6),
    (63, 48, 48, 48, 62, 3, 3, 3, 51, 51, 30),
    (14, 24, 48, 48, 62, 51, 51, 51, 51, 51, 30),
    (63, 51, 3, 3, 6, 6, 12, 12, 12, 12, 12),
    (30, 51, 51, 51, 51, 30, 51, 51, 51, 51, 30),
    (30, 51, 51, 51, 51, 51, 31, 3, 3, 6, 28),
)


def digit(n):
    im = Image.new("L", (8, 16))
    d = ImageDraw.Draw(im)
    for row, mask in enumerate(FIGURES[n]):
        for j in range(6):
            if mask & (32 >> j):
                d.point((1 + j, 2 + row), 3 if row < 6 else 2)
                if row == 10 or not FIGURES[n][row + 1] & (32 >> j):
                    d.point((1 + j, 3 + row), 1)
    return im


def panel(title):
    im = Image.new("L", (64, 24))
    d = ImageDraw.Draw(im)

    def line(x, y, u, v, c):
        d.line((x, y, u, v), c)

    def rect(x, y, u, v, c):
        d.rectangle((x, y, u, v), c)

    # A ribbed edge, a black well for the readout and a recessed icon.
    for x in range(8):
        im.paste(bezel(x), (x * 8, 0))
    x = 40 - 2 * len(title)
    for c in title:
        for y, mask in enumerate(LABELS[c]):
            for j in range(3):
                if mask & (4 >> j):
                    d.point((x + j, 3 + y), 2)
        x += 4
    rect(1, 8, 62, 21, 1)
    rect(7, 8, 24, 21, 0)
    rect(30, 8, 49, 21, 0)
    for x in [2, 26, 51, 59]:
        line(x, 8, x, 21, 0)
        line(x + 1, 8, x + 1, 21, 2)
    for x in [4, 54]:
        for y in [9, 18]:
            rect(x, y, x + 1, y + 1, 0)
            d.point((x, y), 3)
    for y in (11, 14, 17):
        line(55, y, 58, y - 3, 0)
        line(55, y + 1, 58, y - 2, 2)
    line(2, 22, 61, 22, 2)
    line(4, 23, 59, 23, 1)
    line(8, 22, 22, 22, 3)
    line(29, 22, 49, 22, 1)
    if title == "HP":
        # Vented ceramic medallion with a lit cross.
        d.polygon(
            [(9, 10), (13, 8), (18, 8), (22, 10), (21, 17), (16, 21), (10, 17)], 2
        )
        d.polygon([(10, 10), (15, 9), (21, 10), (20, 16), (16, 20), (11, 16)], 1)
        line(9, 10, 10, 16, 3)
        rect(14, 10, 16, 17, 3)
        rect(12, 13, 18, 14, 3)
        line(12, 15, 13, 15, 2)
        line(17, 15, 18, 15, 2)
    elif title == "ARC":
        # Power cell with diagonal rails and a lightning bolt.
        for x in (9, 20):
            rect(x, 10, x + 1, 18, 1)
            line(x, 11, x, 17, 3)
            line(x, 10, x + 1, 10, 2)
            line(x, 19, x + 1, 19, 2)
        d.polygon(
            [(16, 8), (19, 8), (16, 13), (19, 13), (12, 21), (14, 15), (11, 15)], 3
        )
        line(13, 16, 16, 16, 2)
        line(13, 19, 15, 17, 2)
    elif title == "BAY":
        # Hazard-striped airlock with a clear passage in the middle.
        d.polygon([(9, 20), (9, 12), (12, 9), (19, 9), (22, 12), (22, 20)], 2)
        d.polygon([(11, 20), (11, 13), (13, 11), (18, 11), (20, 13), (20, 20)], 1)
        rect(13, 13, 18, 20, 0)
        line(13, 9, 18, 9, 3)
        for x in (9, 21):
            for y in (13, 17):
                line(x, y, x + 1, y - 1, 0)
        line(8, 21, 23, 21, 3)
        line(14, 18, 16, 15, 3)
        line(16, 15, 17, 17, 3)
    else:
        # Broken sentry visor.
        d.polygon(
            [
                (9, 11),
                (12, 8),
                (19, 8),
                (22, 11),
                (22, 16),
                (19, 18),
                (19, 21),
                (12, 21),
                (12, 18),
                (9, 16),
            ],
            2,
        )
        line(12, 8, 19, 8, 3)
        line(10, 11, 12, 9, 3)
        line(9, 12, 9, 15, 3)
        rect(10, 12, 21, 15, 0)
        line(11, 13, 13, 14, 3)
        line(18, 14, 20, 13, 3)
        for x in (13, 15, 17):
            line(x, 18, x, 21, 0)
        line(15, 16, 16, 16, 1)
    return im


def bezel(x):
    im = Image.new("L", (8, 8))
    d = ImageDraw.Draw(im)
    d.line((0, 1, 7, 1), 2)
    if x in (4, 5):
        return im
    d.rectangle((0, 3, 7, 7), 1)
    d.line((0, 3, 7, 3), 3)
    d.line((0, 4, 7, 4), 2)
    if x in (0, 7):
        n = 1 if x == 0 else 6
        d.line((n, 3, n, 7), 0)
        d.line((n + 1, 4, n + 1, 7), 2)
    else:
        d.line((0, 6, 7, 6), 0)
        d.line((2, 7, 5, 7), 2)
    return im


def build(data):
    """Allocate only the upper 2 KiB of the HUD bank. Leave the map font intact."""
    base = 12 * 1024
    used = {}
    index = {}

    def put(n, pattern):
        assert 178 <= n < 254 and n not in used
        used[n] = pattern
        start = base + 16 * (n - 128)
        data[start : start + 16] = pattern

    for n in range(10):
        im = digit(n)
        put(TOP + n, bits(im.crop((0, 0, 8, 8))))
        put(LOW + n, bits(im.crop((0, 8, 8, 16))))
    safe = [
        i
        for i in range(178, 254)
        if i not in used and not (data[16 * i] or data[16 * i + 8])
    ]
    shapes = [panel(s) for s in ("HP", "ARC", "BAY", "KO")]
    dash = bytearray(128)
    for row in range(3):
        for k, im in enumerate(shapes):
            for i in range(8):
                pos = 32 * row + 8 * k + i
                if row and i in (4, 5):
                    dash[pos] = TOP if row == 1 else LOW
                    continue
                b = bits(im.crop((8 * i, 8 * row, 8 * i + 8, 8 * row + 8)))
                if b not in index:
                    n = (
                        safe.pop(0)
                        if row == 0
                        else next(i for i in range(178, 254) if i not in used)
                    )
                    put(n, b)
                    index[b] = n
                dash[pos] = index[b]
                if row == 0:
                    assert not (
                        b[0] or b[8] or data[16 * dash[pos]] or data[16 * dash[pos] + 8]
                    )
    dash[106] = 254  # Sprite-zero witness on line 217.
    return dash
