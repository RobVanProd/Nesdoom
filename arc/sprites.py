"""Two-bit original sprite art, arranged in vertical NES 8x16 pairs.

Palette index zero is transparent. Mirrored highlights and silhouettes
are authored at each useful scale, with no scaling work on the console.
"""

from PIL import Image, ImageDraw
from art import bits, draw_text


def cannon():
    im = Image.new("L", (40, 48))
    d = ImageDraw.Draw(im)

    def half(points, ink):
        d.polygon(points + [(39 - x, y) for x, y in reversed(points)], fill=ink)

    half(
        [
            (17, 1),
            (12, 4),
            (12, 14),
            (9, 18),
            (9, 26),
            (6, 30),
            (6, 41),
            (1, 44),
            (0, 47),
        ],
        1,
    )
    half([(17, 3), (14, 5), (14, 19), (11, 23), (11, 40), (13, 44)], 2)
    half([(17, 3), (16, 4), (15, 5), (15, 7), (17, 6)], 3)
    half([(18, 4), (16, 5), (16, 10), (17, 11)], 1)
    half([(19, 6), (18, 7), (18, 13), (14, 20), (14, 24)], 3)
    half([(18, 12), (14, 18), (13, 24), (16, 26), (16, 31)], 1)
    half([(19, 15), (15, 20), (15, 22), (17, 19), (19, 19)], 2)
    half([(16, 20), (13, 23), (14, 32), (16, 32)], 1)
    half([(18, 21), (15, 23), (15, 33), (14, 40), (10, 42), (10, 46)], 2)
    half([(18, 21), (15, 23), (15, 24), (19, 22)], 3)
    half([(17, 25), (16, 26), (16, 32), (18, 34)], 1)
    half([(18, 27), (18, 29), (19, 29)], 3)
    # Cooling vanes and the gloved support hand.
    for side in (0, 1):

        def line(x, y, u, v, c):
            d.line((39 - x if side else x, y, 39 - u if side else u, v), fill=c)

        line(12, 17, 10, 23, 2)
        line(11, 21, 9, 26, 3)
        line(9, 30, 8, 39, 2)
        line(8, 30, 9, 29, 3)
        line(10, 31, 10, 40, 2)
        line(11, 35, 11, 39, 1)
        for j in range(3):
            line(12, 30 + 3 * j, 8, 33 + 3 * j, 1)
            line(11, 30 + 3 * j, 9, 31 + 3 * j, 3)
            line(14, 35 + 3 * j, 18, 37 + 3 * j, 1)
        line(3, 44, 8, 42, 2)
        line(4, 45, 7, 44, 3)
        line(1, 47, 8, 45, 2)
        line(10, 45, 12, 46, 1)
    d.rectangle((17, 9, 22, 12), 1)
    d.rectangle((19, 8, 20, 11), 3)
    d.rectangle((14, 43, 25, 47), 1)
    d.line((16, 44, 23, 44), 2)
    return im


def blast():
    im = Image.new("L", (40, 16))
    d = ImageDraw.Draw(im)
    for side in (0, 1):
        for path, c in [
            (
                [
                    (20, 0),
                    (16, 7),
                    (10, 4),
                    (12, 10),
                    (1, 8),
                    (10, 14),
                    (7, 15),
                    (20, 15),
                ],
                2,
            ),
            ([(20, 4), (18, 10), (14, 8), (16, 13), (10, 11), (14, 15), (20, 15)], 3),
            ([(4, 2), (7, 5), (7, 6), (4, 4)], 3),
            ([(0, 11), (4, 14), (2, 14)], 2),
        ]:
            d.polygon([(39 - x if side else x, y) for x, y in path], fill=c)
    return im


def sentinel(w, h, kind):
    if w == 16:
        pix = [
            ".#............#.",
            ".++#..####..#++.",
            "..#+##++++##+#..",
            ".#@+++@@@@+++@#.",
            "##+++######+++##",
            "#+#+##+@@+##+#+#",
            "#@#+##+@@+##+#@#",
            "#++#++####++#++#",
            ".##.#++++++#.##.",
            ".+#.##++++##.#+.",
            ".##..######..##.",
            "..@...#++#...@..",
            "..+...#@@#...+..",
            ".......++.......",
            ".......@........",
            "................",
        ]
        im = Image.new("L", (16, 16))
        im.putdata([".#+@".index(c) for row in pix for c in row])
        return im
    im = Image.new("L", (w, h))
    d = ImageDraw.Draw(im)

    def mx(x):
        return round((w - 1) * x / 47)

    def my(y):
        return round((h - 1) * y / 47)

    def half(points, ink):
        d.polygon(
            [
                (mx(x), my(y))
                for x, y in points + [(47 - x, y) for x, y in reversed(points)]
            ],
            fill=ink,
        )

    if kind:
        half(
            [
                (22, 5),
                (15, 6),
                (12, 9),
                (5, 9),
                (1, 16),
                (2, 30),
                (7, 34),
                (13, 30),
                (16, 40),
                (20, 43),
            ],
            1,
        )
        half(
            [
                (23, 6),
                (17, 7),
                (14, 10),
                (15, 13),
                (9, 24),
                (11, 28),
                (17, 26),
                (18, 38),
                (21, 39),
            ],
            2,
        )
        half([(20, 7), (16, 9), (17, 10), (23, 9)], 3)
        half([(20, 10), (13, 13), (9, 20), (12, 25), (17, 28), (20, 34)], 1)
        half([(15, 14), (12, 17), (13, 22), (16, 23), (20, 22)], 2)
        half([(19, 14), (15, 16), (14, 18), (20, 17)], 3)
        half([(17, 19), (15, 20), (17, 22), (20, 21)], 1)
        half([(17, 25), (18, 30), (21, 31), (22, 30)], 2)
    else:
        half(
            [
                (15, 3),
                (11, 1),
                (12, 11),
                (3, 12),
                (0, 16),
                (3, 28),
                (6, 31),
                (11, 27),
                (14, 33),
                (19, 34),
                (20, 39),
            ],
            1,
        )
        half(
            [
                (15, 5),
                (13, 4),
                (15, 12),
                (6, 14),
                (3, 17),
                (6, 25),
                (9, 22),
                (14, 27),
                (17, 30),
                (20, 31),
            ],
            2,
        )
        half([(22, 9), (13, 10), (11, 14), (11, 22), (15, 27), (19, 31)], 1)
        half([(18, 11), (14, 13), (13, 21), (16, 25), (20, 26)], 2)
        half([(17, 11), (13, 15), (15, 15), (21, 13)], 3)
        half([(18, 14), (15, 17), (16, 23), (20, 25), (22, 29)], 1)
        half([(20, 16), (18, 18), (19, 21), (22, 23)], 2)
        half([(22, 17), (21, 18), (21, 21), (23, 22)], 3)
        half([(20, 31), (22, 33), (21, 37), (22, 40)], 2)
        half([(23, 34), (22, 35), (23, 44)], 3)
    for i in (0, 1):

        def line(x, y, u, v, c):
            d.line(
                (mx(47 - x if i else x), my(y), mx(47 - u if i else u), my(v)), fill=c
            )

        def box(x, y, x1, y1, c):
            a, b = (47 - x1, 47 - x) if i else (x, x1)
            d.rectangle((mx(a), my(y), mx(b), my(y1)), c)

        if kind:
            box(4, 12, 10, 23, 2)
            line(5, 13, 9, 13, 3)
            for j in range(3):
                line(6, 16 + j * 2, 9, 16 + j * 2, 1)
            box(3, 24, 10, 32, 1)
            box(4, 25, 8, 29, 2)
            box(5, 26, 7, 28, 1)
            line(18, 35, 18, 37, 3)
            line(19, 39, 21, 39, 2)
            line(22, 42, 22, 44, 3)
        else:
            box(3, 16, 9, 24, 1)
            line(4, 16, 8, 16, 3)
            box(4, 19, 8, 22, 2)
            box(5, 20, 7, 21, 1)
            line(6, 26, 6, 31, 3)
            line(4, 25, 8, 25, 2)
            line(14, 6, 14, 8, 3)
        for j in range(2):
            line(18, 28 + j * 3, 20, 29 + j * 3, 1)
    return im


def icon(symbol):
    im = Image.new("L", (8, 16))
    d = ImageDraw.Draw(im)
    if symbol in ("+", "*"):
        for x, y in [(0, 7), (1, 7), (6, 7), (7, 7), (3, 3), (3, 4), (3, 10), (3, 11)]:
            d.point((x, y + 1), 1)
            d.point((x, y), 3)
        if symbol == "*":
            d.rectangle((2, 6, 4, 8), 2)
    elif symbol == "zap":
        d.polygon([(4, 1), (0, 8), (3, 8), (1, 14), (7, 6), (4, 6), (7, 1)], 1)
        d.line([(5, 3), (2, 7), (5, 7), (3, 11)], 3)
    elif symbol == "door":
        d.rectangle((0, 3, 7, 12), 1)
        d.rectangle((1, 4, 6, 11), 2)
        d.rectangle((2, 6, 5, 11), 1)
        d.line((4, 7, 4, 10), 3)
    elif symbol == "seek":
        d.polygon([(3, 2), (0, 12), (3, 10), (7, 12)], 1)
        d.polygon([(3, 4), (1, 10), (3, 8), (5, 10)], 3)
    elif symbol == "sentry":
        d.polygon([(0, 3), (3, 5), (7, 3), (7, 10), (3, 12), (0, 10)], 1)
        d.rectangle((1, 6, 6, 9), 2)
        d.rectangle((3, 7, 4, 8), 3)
    elif symbol == "arrow":
        d.polygon([(0, 6), (3, 6), (3, 3), (7, 7), (3, 11), (3, 9), (0, 9)], 1)
        d.line((1, 7, 5, 7), 3)
        d.line((4, 6, 4, 8), 3)
    elif symbol == "danger":
        d.polygon([(3, 1), (0, 12), (7, 12)], 1)
        d.rectangle((3, 5, 4, 8), 2)
        d.point((3, 10), 3)
    elif symbol == "detonate":
        d.polygon(
            [
                (3, 0),
                (2, 5),
                (0, 4),
                (2, 8),
                (0, 14),
                (4, 10),
                (7, 14),
                (5, 8),
                (7, 4),
                (4, 6),
            ],
            2,
        )
        d.rectangle((2, 6, 5, 9), 3)
    else:
        d.rectangle((0, 3, 7, 12), 1)
        draw_text(im, 1, 4, symbol, 3)
    return im


def assets(tiles):
    def place(index, im):
        assert im.width % 8 == im.height % 16 == 0
        for y in range(0, im.height, 16):
            for x in range(0, im.width, 8):
                p = 256 + index * 2
                tiles[p : p + 2] = [
                    bits(im.crop((x, dy, x + 8, dy + 8))) for dy in (y, y + 8)
                ]
                index += 1

    place(2, cannon())
    place(17, blast())
    for i, c in enumerate(
        [
            "+",
            "*",
            "zap",
            "door",
            "seek",
            "sentry",
            "arrow",
            "danger",
            "B",
            "detonate",
            "A",
            "P",
        ]
    ):
        place(22 + i, icon(c))
    for k in range(2):
        index = 36 + k * 26
        place(index, sentinel(16, 16, k))
        place(index + 2, sentinel(24, 32, k))
        place(index + 8, sentinel(48, 48, k))
    # A collapsing core uses the same footprint as a normal drone.
    explosion = Image.new("L", (24, 32))
    for x, y in [(0, 0), (8, 0), (16, 0), (0, 16), (8, 16), (16, 16)]:
        explosion.paste(icon("detonate"), (x, y))
    place(88, explosion)
