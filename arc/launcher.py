"""A screen-anchored arc welder made of fifteen 8 by 16 sprite pairs.

This replaces only the welder slots. One central column is blue glass.
Copper spring catches sit beside the sight. Silver ribs on the outer
panels curve around a heavy black rim.
"""

from PIL import Image, ImageDraw


def emitter():
    out = Image.new("L", (40, 48))
    pen = ImageDraw.Draw(out)

    def pair(x, y, u, v, c):
        pen.line((x, y, u, v), c)
        pen.line((39 - x, y, 39 - u, v), c)

    def block(x, y, u, v, c):
        pen.rectangle((x, y, u, v), c)
        pen.rectangle((39 - u, y, 39 - x, v), c)

    def plate(pts, c):
        pen.polygon(pts + [(39 - x, y) for x, y in reversed(pts)], c)

    # Front collar and broad barrel. Preserve a one-pixel dark edge
    # even over the brightest part of the floor.
    plate(
        [
            (14, 1),
            (10, 4),
            (10, 9),
            (9, 11),
            (6, 17),
            (6, 23),
            (3, 26),
            (3, 33),
            (0, 37),
            (0, 47),
        ],
        1,
    )
    plate(
        [
            (15, 3),
            (12, 5),
            (12, 10),
            (8, 18),
            (8, 23),
            (5, 27),
            (5, 37),
            (1, 39),
            (1, 47),
        ],
        2,
    )
    block(14, 3, 19, 3, 3)
    pair(12, 5, 14, 4, 3)
    pair(12, 6, 12, 10, 3)
    block(14, 5, 19, 6, 1)
    block(17, 4, 19, 4, 2)
    # Barrel sight and hollow channel.
    block(17, 0, 19, 7, 1)
    block(18, 1, 19, 4, 3)
    block(18, 5, 19, 5, 2)
    block(16, 7, 19, 7, 3)
    block(15, 8, 19, 8, 1)
    pair(14, 7, 11, 15, 1)
    pair(14, 10, 13, 16, 3)
    pair(11, 12, 8, 18, 3)
    block(15, 9, 19, 14, 1)
    block(17, 9, 19, 12, 2)
    block(18, 9, 19, 10, 3)
    pair(17, 13, 19, 15, 3)
    block(15, 15, 16, 17, 1)
    # Long dark channels on either side of the energized rail.
    plate([(13, 17), (10, 18), (8, 26), (8, 36), (11, 40)], 1)
    block(14, 17, 15, 30, 2)
    pair(13, 17, 11, 26, 2)
    pair(14, 17, 14, 24, 3)
    for i in range(4):
        y = 17 + 4 * i
        pair(16, y, 19, y + 2, 2)
        pair(16, y + 1, 19, y + 3, 3)
        if i < 3:
            pair(7 - i, y + 2, 10 - i, y, 1)
            pair(7 - i, y + 3, 10 - i, y + 1, 3)
    # Small inspection window and fasteners.
    for y in (17, 21, 25):
        pair(18, y + 1, 19, y + 1, 3)
    block(5, 29, 6, 34, 3)
    block(7, 26, 7, 32, 1)
    pair(3, 34, 6, 31, 1)
    # Ribbed rear housing, with highlights bent around the corners.
    plate([(15, 28), (10, 31), (3, 37), (2, 44), (0, 46), (0, 47)], 1)
    for y in (30, 34, 38):
        block(16, y, 19, y + 1, 3)
        pair(15, y, 6, y + 6, 2)
        pair(15, y + 1, 6, y + 7, 3)
        pair(5, y + 7, 3, y + 10, 2)
    pair(13, 39, 9, 42, 1)
    pair(11, 42, 8, 44, 3)
    block(9, 45, 15, 47, 1)
    block(17, 42, 19, 46, 2)
    block(18, 43, 19, 45, 3)
    pair(15, 43, 11, 46, 2)
    pair(1, 44, 1, 47, 3)
    pair(4, 46, 6, 44, 2)
    # Off-axis specular flecks prevent perfectly mirrored noise.
    for x, y in [(15, 5), (14, 5), (10, 16), (7, 30), (27, 12), (29, 34), (6, 41)]:
        pen.point((x, y), 3)
    return out


def discharge():
    # The lower edge aligns with the next row even as the gun bobs.
    im = emitter().crop((0, 0, 40, 16))
    d = ImageDraw.Draw(im)
    for v in (0, 1):

        def ray(p, c):
            d.polygon([(39 - x if v else x, y) for x, y in p], c)

        ray(
            [
                (19, 0),
                (15, 2),
                (14, 1),
                (14, 7),
                (9, 4),
                (11, 9),
                (0, 7),
                (8, 11),
                (5, 14),
                (14, 12),
                (19, 15),
            ],
            2,
        )
        ray(
            [(19, 1), (16, 5), (16, 9), (9, 7), (12, 10), (6, 10), (17, 13), (19, 14)],
            3,
        )
        ray([(3, 1), (6, 3), (6, 4), (4, 3)], 3)
    return im
