"""The boot picture is a single pattern table and a nametable, no sprites."""

from PIL import Image, ImageDraw, ImageFilter
from art import bits, draw_text


def screen(debug=None):
    im = Image.new("L", (256, 240))
    d = ImageDraw.Draw(im)
    attr = bytearray(64)

    def tint(bx, by, w, h, v):
        for x in range(bx, bx + w):
            for y in range(by, by + h):
                i = x // 2 + y // 2 * 8
                shift = (x % 2 + 2 * (y % 2)) * 2
                attr[i] = (attr[i] & ~(3 << shift)) | (v << shift)

    def centered(y, text, ink=3):
        draw_text(im, (32 - len(text)) // 2 * 8 + 1, y, text, ink, sep=8)

    # Stencilled, bevelled logotype over a power station.
    tint(0, 1, 7, 3, 1)
    tint(7, 1, 9, 3, 3)
    mask = Image.new("L", im.size)
    draw_text(mask, 24, 21, "ARC", 3, 4, sep=24, slant=1.5)
    draw_text(mask, 108, 21, "FAULT", 3, 4, sep=24, slant=1.5)
    mask = mask.filter(ImageFilter.MaxFilter(3))
    for i in range(4, 0, -1):
        im.paste(1, (-i, i, 256 - i, 240 + i), mask)
    for y in range(21, 49):
        c = 3 if y < 32 else 2 if y != 36 else 1
        for x in range(256):
            if mask.getpixel((x, y)):
                if not mask.getpixel((x, y - 1)):
                    v = 3
                elif y in (34, 38, 44, 47) and not x % 2:
                    v = 1
                else:
                    v = c
                im.putpixel((x, y), v)
    d.polygon(
        [(104, 16), (94, 34), (101, 34), (90, 55), (107, 30), (100, 30), (110, 16)], 3
    )
    d.line((17, 59, 238, 59), 2)
    for x in range(18, 239, 8):
        d.line((x, 61, x + 3, 61), 1)
    # Repeating silhouettes and rows of windows compress to a small
    # dictionary of hardware tiles. Bright pylons break up the roofline.
    tint(0, 4, 16, 5, 0)
    for x, h in enumerate(
        (
            3,
            5,
            3,
            4,
            2,
            4,
            4,
            2,
            3,
            2,
            1,
            3,
            4,
            4,
            2,
            2,
            1,
            1,
            2,
            4,
            1,
            3,
            4,
            3,
            3,
            4,
            2,
            3,
            4,
            5,
        )
    ):
        x = 8 * x + 8
        y = 136 - 8 * h
        d.rectangle((x, y, x + 7, 135), 1)
        for v in range(y + 2, 134, 8):
            d.line((x + 1, v, x + 3, v), 2)
    for i in range(20):
        x, y = 9 + (i * 17 % 232), 66 + (i * i * 3 % 31)
        d.point((x, y), 1 + i % 2)
    for a, b in ((32, 64), (64, 118), (138, 192), (192, 224)):
        for i in range(a, b):
            s = (i - a) / (b - a)
            y = (
                round(80 + 9 * s + 56 * s * (1 - s))
                if a < 100
                else round(89 - 9 * s + 56 * s * (1 - s))
            )
            d.point((i, y), 1)
            d.point((i, y - 4), 2)
    d.line([(142, 66), (133, 73), (138, 74), (126, 81), (131, 81), (129, 88)], 3)
    d.line([(115, 68), (120, 76), (116, 76), (123, 86)], 2)
    for x, y in [(24, 80), (56, 96), (176, 96), (208, 80)]:
        d.rectangle((x, y, x + 15, 135), 0)
        d.rectangle((x + 2, y, x + 13, 135), 1)
        d.line((x + 11, y + 2, x + 11, 135), 2)
        for k in range(y + 6, 136, 16):
            d.line((x, k, x + 15, k), 2)
            d.line((x, k + 1, x + 15, k + 1), 0)
        d.rectangle((x, y, x + 15, y + 3), 2)
        d.line((x + 2, y + 1, x + 13, y + 1), 3)
        d.line((x + 7, y - 8, x + 7, y - 1), 1)
        d.point((x + 7, y - 8), 3)
    for x in (40, 72, 168, 200):
        d.line((x, 120, x + 15, 120), 2)
        d.line((x, 121, x + 15, 121), 0)
        d.rectangle((x + 4, 123, x + 11, 131), 0)
        d.rectangle((x + 5, 124, x + 10, 128), 2)
    # A switchyard enclosure and its high-voltage crest.
    tint(6, 5, 4, 4, 1)
    d.rectangle((101, 87, 154, 135), 0)
    d.rectangle((106, 89, 149, 135), 1)
    d.rectangle((110, 92, 145, 128), 0)
    d.line((106, 89, 149, 89), 2)
    d.ellipse((112, 94, 143, 125), outline=2, width=2)
    d.polygon(
        [
            (128, 96),
            (121, 111),
            (128, 110),
            (123, 123),
            (136, 106),
            (129, 107),
            (135, 96),
        ],
        3,
    )
    d.line((8, 136, 247, 136), 2)
    d.line((8, 138, 247, 138), 1)
    tint(0, 9, 16, 2, 2)
    d.polygon([(48, 151), (58, 156), (48, 161)], 2)
    d.polygon([(208, 151), (198, 156), (208, 161)], 2)
    d.line((14, 156, 43, 156), 1)
    d.line((213, 156, 241, 156), 1)
    centered(153, "PRESS START ")
    tint(0, 11, 16, 1, 1)
    centered(177, "B + START   ENDURANCE", 3)
    tint(0, 12, 16, 2, 3)
    centered(201, "A FIRE   B USE   B + LR STEP", 2)
    centered(217, "SELECT + UD LOOK   START MAP", 2)
    # Allocate unique CHR tiles, with a named limit to catch art regressions.
    table = {}
    buf = bytearray()
    for y in range(0, 240, 8):
        for x in range(0, 256, 8):
            p = bits(im.crop((x, y, x + 8, y + 8)))
            k = table.setdefault(p, len(table))
            buf.append(k & 255)
        if debug:
            print(y, len(table))
    if debug:
        im.point(lambda a: min(255, 85 * a)).save(debug)
    assert len(table) <= 256, len(table)
    buf += attr
    stream = bytearray()
    for a in range(0, 1024, 32):
        row = buf[a : a + 32]
        if not any(row):
            continue
        j = 0
        while not row[j]:
            j += 1
        row = row[j:].rstrip(b"\x00")
        address = 0x2000 + a + j
        stream += bytes((address >> 8, address & 255, len(row))) + row
    stream.append(0)
    return list(table) + [bytes(16)] * (256 - len(table)), stream


if __name__ == "__main__":
    screen("build/t.png")
