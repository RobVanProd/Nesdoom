"""Arc Fault sprite banks.

A single 1 KiB MMC3 window contains every size of one combat pose. R4
and R5 serve the two active sentries independently. In 8x16 sprite mode
we have exactly 32 pairs (2 at long range, 6 at medium and 24 up close).
"""

import sys
from pathlib import Path
from math import pi, cos, sin
from PIL import Image, ImageDraw

from art import bits


def chassis(w, h, model, pose):
    """Draw a front elevation at the target resolution. The two small
    interceptors and two heavy types have distinct silhouettes."""
    im = Image.new("L", (w, h))
    d = ImageDraw.Draw(im)
    heavy = model & 1
    wind = max(0, pose - 3) if pose != 7 else 0
    beat = pose % 4
    dy = (1, 0, -1, 0)[beat] if pose < 4 else 0
    quiver = (0, 2, 0, -2)[beat] if pose < 4 else -wind * 2

    def pt(x, y):
        return (round((w - 1) * x / 47), round((h - 1) * (y + dy) / 53))

    def mirror(nodes):
        return nodes + [(47 - x, y) for x, y in reversed(nodes)]

    def polygon(nodes, c):
        d.polygon([pt(x, y) for x, y in nodes], fill=c)

    def poly(c, *nodes):
        polygon(mirror(list(nodes)), c)

    def sides(c, *nodes):
        polygon(nodes, c)
        polygon([(47 - x, y) for x, y in nodes], c)

    def lines(c, *nodes):
        d.line([pt(x, y) for x, y in nodes], fill=c)
        d.line([pt(47 - x, y) for x, y in nodes], fill=c)

    def box(c, x, y, u, v):
        d.rectangle((pt(x, y), pt(u, v)), c)

    def eye(c, rx, ry, y):
        d.ellipse((pt(23 - rx, y - ry), pt(24 + rx, y + ry)), fill=c)

    def jet(x, y, length):
        sides(
            1, (x - 3, y), (x + 3, y), (x + 2, y + 4), (x, y + length), (x - 2, y + 5)
        )
        sides(2, (x - 2, y + 1), (x + 2, y + 1), (x, y + length - 2))
        lines(3, (x, y + 1), (x, y + length - 4))

    if model == 0:
        # Two nacelles pivot out as the amber lens charges.
        jet(7, 31, 10 + quiver)
        q = quiver
        sides(
            1,
            (2, 5 + q),
            (9, 12 + q),
            (13, 17),
            (18, 17),
            (16, 30),
            (6, 35),
            (1, 32),
            (0, 19),
            (4, 16),
        )
        sides(2, (3, 9 + q), (10, 16), (12, 23), (7, 27), (3, 22), (1, 19), (5, 17))
        lines(3, (4, 12 + q), (5, 17), (10, 19))
        sides(1, (2, 23), (10, 21), (13, 24), (10, 31), (3, 32))
        sides(2, (3, 25), (10, 24), (9, 29), (3, 30))
        lines(3, (4, 26), (9, 25))
        poly(
            1,
            (22, 7),
            (15, 6),
            (11, 3),
            (11, 12),
            (7, 17),
            (10, 28),
            (17, 35),
            (20, 42),
        )
        poly(2, (21, 9), (14, 8), (14, 13), (10, 18), (14, 28), (18, 31), (21, 39))
        poly(3, (21, 10), (15, 9), (12, 18), (19, 14))
        poly(1, (22, 13), (14, 15), (11, 20), (13, 26), (20, 31), (22, 36))
        lines(2, (14, 19), (17, 16), (21, 16))
        lines(3, (18, 33), (20, 35), (21, 38))
        jet(23, 39, 10 - quiver)
    elif model == 1:
        # A suspended winch with hydraulic claws and a broad visor.
        q = quiver
        jet(18, 37, 12 - q)
        poly(
            1,
            (21, 4),
            (14, 6),
            (11, 10),
            (5, 10),
            (1, 14),
            (1, 30),
            (7, 35),
            (12, 32),
            (14, 35),
            (17, 42),
        )
        poly(
            2,
            (19, 6),
            (15, 8),
            (13, 12),
            (7, 12),
            (3, 15),
            (10, 29),
            (15, 29),
            (18, 39),
            (21, 40),
        )
        poly(3, (18, 7), (14, 10), (15, 11), (23, 9))
        sides(
            1,
            (4, 22),
            (12, 22),
            (14, 31),
            (12, 37 + q),
            (9, 41 + q),
            (7, 37 + q),
            (4, 37 + q),
            (1, 31),
        )
        sides(2, (3, 24), (10, 24), (12, 32), (10, 37 + q), (8, 32), (4, 33))
        lines(3, (3, 25), (4, 29), (8, 29))
        sides(1, (3, 12), (11, 11), (14, 16), (13, 24), (2, 25), (0, 20))
        sides(2, (5, 13), (10, 13), (12, 16), (11, 22), (2, 22), (2, 16))
        lines(3, (3, 16), (5, 14), (10, 14))
        for y in (18, 20):
            lines(1, (4, y), (9, y))
        poly(1, (21, 11), (16, 12), (13, 17), (12, 28), (16, 32), (18, 36), (21, 37))
        poly(2, (22, 14), (18, 14), (15, 18), (15, 27), (19, 30), (20, 34))
        poly(1, (23, 16), (17, 16), (14, 20), (16, 26), (20, 28))
        lines(3, (17, 30), (20, 32), (22, 32))
        lines(1, (22, 33), (22, 36))
    elif model == 2:
        # The vanes fold like a fan when the target lock comes on.
        q = 2 * quiver + 8
        sides(1, (0, q + 2), (16, 15), (19, 25), (8, 36), (0, 26))
        sides(2, (2, q + 5), (14, 16), (15, 26), (9, 33), (2, 24))
        lines(3, (3, q + 7), (11, 16), (13, 19))
        for n in (0, 4, 8):
            lines(1, (3, 16 + n), (10, 20 + n))
        sides(1, (2, 39 - q // 3), (6, 24), (15, 26), (9, 34))
        lines(3, (3, 37 - q // 3), (7, 29), (12, 28))
        jet(19, 36, 13 - quiver)
        poly(1, (22, 8), (13, 4), (15, 11), (10, 19), (13, 24), (17, 35), (21, 43))
        poly(2, (22, 10), (16, 8), (17, 12), (13, 18), (14, 24), (19, 34), (22, 39))
        poly(3, (21, 11), (17, 12), (14, 18), (19, 15))
        poly(1, (23, 15), (16, 15), (13, 21), (17, 26), (20, 32))
        lines(3, (19, 31), (21, 34))
        lines(1, (22, 33), (22, 38))
    else:
        # Axial reactor coil inside a segmented guard ring.
        for j in range(8):
            a = (j * 2 + beat / 2) * pi / 8
            x, y = cos(a), sin(a)
            vane = lambda r, l: (23.5 + x * r - y * l, 23.5 + y * r + x * l)
            polygon(
                [
                    vane(12, -4),
                    vane(19, -7),
                    vane(23, -2),
                    vane(21, 7),
                    vane(16, 6),
                    vane(12, 1),
                ],
                1,
            )
            polygon(
                [vane(15, -4), vane(19, -5), vane(21, -2), vane(19, 5), vane(15, 3)], 2
            )
            d.line([pt(*vane(18, -4)), pt(*vane(20, -2)), pt(*vane(19, 1))], fill=3)
        eye(1, 16, 17, 23)
        eye(2, 13, 14, 23)
        eye(3, 11, 11, 22)
        eye(1, 10, 10, 23)
        lines(2, (16, 17), (19, 15), (23, 15))
        jet(23, 37, 10 + quiver)
    # Independent firing animation. The last state is the hit response.
    y = 22
    eye(1, 8, 6, y)
    sweep = (0, -1, 0, 1)[beat] if not wind else 0
    if heavy:
        box(2, 16, 19, 31, 23)
        box(3, 17, 20, 30, 21)
        box(1, 22 + sweep, 19, 25 + sweep, 23)
        box(3, 23 + sweep, 20, 24 + sweep, 22)
    else:
        eye(2, 6, 5, y)
        eye(1, 4, 4, y)
        eye(3, 2, 2, y)
        if w > 16:
            box(1, 23, 21, 24, 22)
            box(3, 20, 19, 21, 20)
    if wind:
        eye(2, 4 + 2 * wind, 3 + 2 * wind, y)
        eye(3, 3 + wind * 2, 2 + wind * 2, y)
        if wind <= 2:
            eye(1, 3 - wind, 3 - wind, y)
        lines(3, (9, 14 - wind), (14, 18))
        lines(3, (14, 27), (10, 31 + wind))
        lines(3, (2, 22), (10, 22))
    if pose == 7:
        lines(3, (3, 8), (18, 21), (8, 18), (21, 26))
        lines(3, (21, 31), (11, 39), (15, 31), (4, 36))
        eye(3, 5, 4, 22)
    if w == 16:
        # Keep the single-pixel rim readable at long range.
        d.line((6, 5, 9, 5), fill=1)
        d.rectangle((6, 6, 9, 8), fill=1)
        d.rectangle(
            (6 if wind else 7, 6, 9 if wind else 8, 7 if wind or not heavy else 6),
            fill=3,
        )
    return im


def burst(phase, style):
    im = Image.new("L", (24, 32))
    d = ImageDraw.Draw(im)
    cx, cy = 11.5, 16

    def star(r, dots, color):
        p = []
        for i in range(24):
            angle = pi * i / 12 + 0.12 * style
            radius = r * (0.82 + 0.1 * ((i + 3 * style) % 5)) * (0.55 if i % 2 else 1)
            p.append(
                (
                    round(cx + cos(angle) * radius),
                    round(cy + sin(angle) * radius * 1.25),
                )
            )
        if dots:
            for x, y in p[::4]:
                d.rectangle((x, y, x + 1, y + 1), color)
        else:
            d.polygon(p, fill=color)

    k = min(4, max(0, phase))
    if k < 4:
        r = [6, 10, 11, 6][k]
        for s, c in [(0, 1), (-2, 2), (-4, 3)]:
            star(r + s, False, c)
        if k > 1:
            star(3, False, 0)
    star([6, 8, 10, 11, 12][k], True, 3 if k < 4 else 2)
    return im


def pack(im):
    return b"".join(
        bits(im.crop((x, y + i, x + 8, y + i + 8)))
        for y in range(0, im.height, 16)
        for x in range(0, im.width, 8)
        for i in (0, 8)
    )


def bake(root):
    base = (root / "tiles.chr").read_bytes()
    assert len(base) == 16384 and not any(base[14 * 1024 :])
    data = bytearray(base[: 14 * 1024])
    for style in range(2):
        page = b"".join(pack(burst(p, style)) for p in range(5))
        data.extend(page.ljust(1024, b"\0"))
    for model in range(4):
        for pose in range(8):
            page = b"".join(
                pack(chassis(w, h, model, pose))
                for w, h in ((16, 16), (24, 32), (48, 64))
            )
            assert len(page) == 1024
            data.extend(page)
    assert len(data) == 48 * 1024
    from skins import variants

    data.extend(variants(base))
    assert len(data) == 64 * 1024
    (root / "extended.chr").write_bytes(data)
    from materials import animate

    live = animate(base)
    assert live[:16384] == data[48 * 1024 :] and len(live) == 64 * 1024
    (root / "live.chr").write_bytes(data + live)
    import radiance

    radiance.chr_file(root)


if __name__ == "__main__":
    bake(Path(sys.argv[1]))
