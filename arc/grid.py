"""Projection of two world-space seam families on the deck and roof.

Each PRG sample represents one axis only. The two perpendicular samples
add to a byte on the 6502. One family is locally more horizontal than
the other, so it needs only half as many seam slopes. The key ranges
0..15, 16..79 and 80..191 encode paired lamp edges, horizontal seams,
and general seams. The remaining range catches seam intersections.
"""

from math import pi, sin, cos
from functools import lru_cache
from art import bits, tile
from panels import PLANE

DY = 16
PERIOD = 24
SHAPES = [(k / 4, k / 4) for k in (0, 1, 2, 3)] + [
    (k / 2, l / 2)
    for k, l in (
        (0, 1),
        (1, 0),
        (1, 2),
        (2, 1),
        (0, 2),
        (2, 0),
        (-1, 1),
        (1, -1),
        (1, 3),
        (3, 1),
    )
]
# The low two bits of each grouped code roughly encode the intercept.
# A 4x4 family of crossings then preserves both coordinates on the deck.
LEVEL = [None, None, 12, 13, 10, 4, 8, 6, 11, 5, 9, 7, 0, 1, 2, 3]
GENERAL = [
    18,
    19,
    20,
    21,
    24,
    25,
    26,
    27,
    22,
    8,
    9,
    23,
    0,
    1,
    2,
    3,
    4,
    5,
    6,
    7,
    10,
    11,
    12,
    13,
    14,
    15,
    16,
    17,
]
assert sorted(GENERAL) == list(range(28))


def stroke(k, x, y):
    s, e = (1, 1) if k == 28 else SHAPES[k % 14]
    u, w = (y, x) if 14 <= k < 28 else (x, y)
    line = round(7 * (s + (u + 0.5) * (e - s) / 8))
    if w == line:
        return 0
    if w == line + 1 and (u & 1) == 0:
        return 2
    return 1


@lru_cache(None)
def inlays():
    table = {}

    def lookup(key, roof):
        if key < 16:
            if not key % 4 or not key // 4:
                return 240 if roof else 239
            if not roof:
                return 237 if key == 5 else 238
            return 240 + key
        if key < 32 and key % 4 < 2:
            if not roof:
                return 239
            return (240, 241, 242, 243, 240, 244, 248, 252)[
                (key - 16) // 4 + 4 * (key % 4)
            ]
        if key < 80:
            a = LEVEL[4 * (key // 16 - 1) + key % 4] or 0
            b = None
        elif key < 192:
            a = GENERAL[(key - 80) // 4]
            b = None
        else:
            a = key % 4
            b = GENERAL[(key - 144) // 4] if key >= 208 else None

        def mirror(k):
            if k is None:
                return None
            if k == 0:
                return 28
            s, e = SHAPES[k % 14]
            if k >= 14:
                return 14 + SHAPES.index((e, s))
            return SHAPES.index((1 - s, 1 - e))

        if roof:
            a, b = mirror(a), mirror(b)

        def ink(x, y):
            v = stroke(a, x, y)
            if b is None:
                return v
            w = stroke(b, x, y)
            return 0 if not v or not w else max(v, w)

        item = bits(tile(ink))
        return table.setdefault(item, PLANE + len(table))

    floor_codes = [lookup(i, False) for i in range(256)]
    roof_codes = [lookup(i, True) for i in range(256)]
    assert PLANE + len(table) <= 237
    return list(table), floor_codes, roof_codes


def patterns(bank):
    seams, _, _ = inlays()
    bank[PLANE : PLANE + len(seams)] = seams
    # Matte enamel picks up a few highlights beneath the fittings.
    glints = (
        (1, 2),
        (6, 5),
        (7, 1),
        (4, 3),
        (3, 6),
        (0, 7),
        (2, 0),
        (5, 4),
        (4, 7),
        (0, 4),
    )
    for i, density in enumerate((10, 5, 2)):
        bank[237 + i] = bits(tile(lambda x, y: 2 if (x, y) in glints[:density] else 1))
    # Recessed work lights with a dark bezel and illuminated diffuser.
    for i in range(16):

        def light(x, y):
            a = i % 4
            b = i // 4
            u = 7 - y if a == 3 else y
            v = 7 - x if b == 3 else x
            if i == 0:
                return 1
            if a == 0 or b == 0:
                # The most distant visible row may contain an entire
                # diffuser and both lips inside a single 8-pixel tile.
                k = (1, 2, 3, 4, 8, 12).index(i)
                edge = 7 - x if k % 3 == 2 else x
                if k % 3 and edge < 3:
                    return 1
                center = 2 if k >= 3 else 5
                return (
                    3
                    if y == center
                    else 2 if y == center - 1 else 0 if y == center + 1 else 1
                )
            if a == 1 and b == 1:
                return 3
            if a == 1:
                return int("11023333"[v])
            if b == 1:
                return int("11023333"[u])
            return int("11023333"[min(u, v, (u + v) // 2 - 1 if u + v >= 2 else 0)])

        bank[240 + i] = bits(tile(light))


def code(u, v, c, s, offset, level):
    t = DY * (18 * c - u * s) / v + offset
    d = round(t / PERIOD) * PERIOD - offset

    def lamp():
        if v < 2:
            return 0
        pos = t % PERIOD - PERIOD * 0.5
        dx = -DY * s / v
        dy = (t - offset) / v
        spread = max(abs(dx), abs(dy), 0.001)
        depth = (4.4 - abs(pos)) / spread
        if depth < 0:
            return 0
        if level and v < 4:
            return 16 + int(dy * pos > 0)
        if depth > 0.58:
            return 1 if level else 4
        if level:
            return 2 + int(dy * pos > 0)
        return 8 + 4 * int(dx * pos > 0)

    if v < 4:
        return lamp()
    if abs(s * DY) > abs(d):
        axis = 1

        def row(y):
            return (18 * c * DY - d * y) / (DY * s) - u + 0.5

        a, b = row(v - 0.5), row(v + 0.5)
    else:
        if not d:
            return lamp()
        axis = 0

        def row(x):
            return (18 * c - x * s) * DY / d - v + 0.5

        a, b = row(u - 0.5), row(u + 0.5)
    if min(a, b) >= 1 or max(a, b) < 0:
        return lamp()
    k = min(range(14), key=lambda i: (SHAPES[i][0] - a) ** 2 + (SHAPES[i][1] - b) ** 2)
    if level:
        assert axis == 0
        j = LEVEL.index(k)
        return 16 + 16 * (j // 4) + j % 4
    return 80 + 4 * GENERAL.index(14 * axis + k)


def tables():
    for a in range(64):
        c = cos(a * pi / 64)
        s = sin(a * pi / 64)
        # Select complementary roles using only the angle modulo 90°.
        # The greater |dy/dx| of the two plane coordinates is >=18/v,
        # so this seam always crosses the screen tile horizontally.
        p = cos((a % 32) * pi / 64)
        q = sin((a % 32) * pi / 64)
        offsets = [i - 15.5 for i in range(32)]
        roles = [
            (abs((18 * p - u * q) * p) >= abs((18 * q + u * p) * q)) == (a < 32)
            for u in offsets
        ]
        for phase in range(8):
            buf = bytes(
                code(u, j + 1, c, s, phase * 3, level)
                for u, level in zip(offsets, roles)
                for j in range(16)
            )
            # Rows in the pitch overlap use unique plane colors. Only
            # the shared seam tiles can depend on row-specific votes.
            assert all(
                (buf[16 * i + j] < 16 or (roles[i] and buf[16 * i + j] in (16, 17)))
                for i in range(32)
                for j in range(3)
            )
            yield a, phase, buf


def emit_lut(f, emit):
    _, floor_codes, roof_codes = inlays()
    import radiance

    _, _, lit_floor, lit_roof = radiance.compile_masks()
    f.write(".ifdef LIGHTING\n")
    emit(f, "floorCodes", lit_floor, True)
    emit(f, "roofCodes", lit_roof)
    f.write(".else\n")
    emit(f, "floorCodes", floor_codes, True)
    emit(f, "roofCodes", roof_codes)
    f.write(".endif\n")
    emit(f, "xAxisBank", [24 + ((i + 1) % 128) // 4 for i in range(256)], True)
    emit(f, "xAxisPage", [(i + 1) & 2 and 16 or 0 for i in range(256)])
    emit(
        f,
        "xAxisPhase",
        [2 * (round((i if i < 128 else -(i - 128)) / 3) % 8) for i in range(256)],
    )
    emit(f, "reverseRow", [15 - i for i in range(16)])
    emit(f, "axisLo", [i * 16 for i in range(32)])
