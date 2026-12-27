"""Construct the swappable 8 KiB PRG banks for the sector renderer."""

from collections import Counter
from math import atan, atan2, cos, sin, pi, hypot, log2

from portals.geometry import Geometry, edges
from wad import Wad, EXPECTED_SHA256

F = 20
RAYS = [round(atan((i - 15.5) / F) * 128 / pi) for i in range(32)]
DOORS = [4, 68, 76, 81]
DYNAMIC = set(DOORS + [59, 70])
W, H = 576, 352


def tile_material(name):
    from portals.graphics import TEXTURES

    if name in TEXTURES:
        return TEXTURES.index(name)
    if name.startswith(("BROWN", "STONE", "BRICK", "BRN")):
        return 1
    if name.startswith(("COMP", "TEK", "METAL")):
        return 2
    if name.startswith(("DOOR", "BIGDOOR")):
        return 3
    if name.startswith(("STEP", "SUPPORT")):
        return 4
    if name.startswith(("SW", "EX")):
        return 5
    return 6


class Banks:
    def __init__(self):
        self.banks = [bytearray([255]) * 8192 for _ in range(62)]
        self.pos = [0] * 62
        self.constants = {}
        self.used = [set() for _ in self.pos]

    def add(self, bank, off, data, key=None):
        data = bytes(v & 255 for v in data)
        assert off >= 0 and off + len(data) <= 8192, (bank, key, off, len(data))
        locations = range(off, off + len(data))
        assert self.used[bank].isdisjoint(locations), (bank, key, off, len(data))
        self.used[bank].update(locations)
        self.banks[bank][off : off + len(data)] = data
        if key:
            self.constants[key] = off + 0x8000 + (bank % 2) * 8192
        self.pos[bank] = max(self.pos[bank], off + len(data))

    def put(self, bank, label, data, align=1):
        offset = (self.pos[bank] + align - 1) // align * align
        self.add(bank, offset, data, label)

    def finish(self, out):
        (out / "banks.bin").write_bytes(b"".join(self.banks))
        with (out / "constants.inc").open("w") as f:
            for k, v in self.constants.items():
                f.write(f"{k}=${int(v)&65535:04x}\n")


def camera_cells(g):
    # Scan-convert each convex piece into an index for the player's
    # containing polygon. This lookup is only used to start a traversal.
    data = bytearray([255]) * (W * H)
    for i, cell in enumerate(g.cells):
        vs = cell.vertices
        ys = [p[1] for p in vs]
        for y in range(min(ys), max(ys)):
            xs = sorted(
                a[0] + (b[0] - a[0]) * (y + 0.5 - a[1]) / (b[1] - a[1])
                for a, b in edges(vs)
                if (a[1] > y + 0.5) != (b[1] > y + 0.5)
            )
            assert len(xs) == 2
            for x in range(int(xs[0] + 0.5), int(xs[1] + 0.5)):
                assert data[y * W + x] == 255
                data[y * W + x] = i
    return data


def layout(g):
    assert len(g.cells) < 255 and len(g.points) <= 512
    pos = [0] * len(g.cells)
    free = [32] * 32
    for i in sorted(range(len(g.cells)), key=lambda i: -len(g.cells[i].vertices)):
        count = len(g.cells[i].vertices)
        page = next(p for p, n in enumerate(free) if n >= count)
        pos[i] = 0x8000 + page * 256 + (32 - free[page]) * 8
        free[page] -= count
    return pos


def flags(i, s):
    return (
        int(s[2].startswith(b"NUKAGE")) * 32
        + int(s[3].startswith(b"F_SKY")) * 64
        + int(s[3].startswith(b"TLITE")) * 16
        + int(s[4] < 144) * 8
        + int(i in (25, 26, 27, 36, 42, 43)) * 4
    )


def portals(b, g):
    cellptr = layout(g)
    diagonal = {}
    normal_count = Counter()
    for i, c in enumerate(g.cells):
        sid = c.sector
        for j, (a, p) in enumerate(edges(c.vertices)):
            nxt = cellptr[i] + 8 * ((j + 1) % len(c.vertices))
            vid = g.index[p]
            pointer = cellptr[i] + 8 * j
            index = (pointer - 0x8000) // 8
            child = 0
            dest = 255
            material = 0
            if (p, a) in g.halfedges:
                h, back = g.halfedges[p, a]
                child = cellptr[h] + 8 * ((back + 1) % len(g.cells[h].vertices))
                dest = g.cells[h].sector
                if dest == sid or (
                    sid not in DYNAMIC
                    and dest not in DYNAMIC
                    and g.sectors[dest][:2] == g.sectors[sid][:2]
                    and flags(dest, g.sectors[dest]) & 0x74 == flags(sid, g.sectors[sid]) & 0x74
                ):
                    dest |= 128
            if (a, p) in g.source:
                line, side = g.source[a, p]
                s = g.sides[side]
                name = next(
                    (t.rstrip(b"\0").decode() for t in (s[4], s[3], s[2]) if t[:1] != b"-"), ""
                )
                material = tile_material(name)
                if dest in DOORS or sid in DOORS:
                    material = 3
                if g.lines[line][3] == 11:
                    material = 5
            dx, dy = p[0] - a[0], p[1] - a[1]
            angle = round(atan2(-dx, dy) * 128 / pi) & 255
            lo = hi = 0
            if dest == 255 or dest < 128:
                if dx == 0 or dy == 0:
                    z = a[int(dy == 0)]
                    lo, hi = z & 255, z >> 8
                else:
                    # Exact distance to the original infinite line is
                    # dot(camera - anchor, normal). Split the two terms
                    # across X and Y tables, shared by opposite faces.
                    u, v = sorted([a, p])
                    pair = (u, v)
                    if pair not in diagonal:
                        idx = len(diagonal)
                        diagonal[pair] = idx
                        assert idx < 108
                        bank = 32 + idx // 4
                        base = 2048 * (idx % 4)
                        vx, vy = v[0] - u[0], v[1] - u[1]
                        length = hypot(vx, vy)
                        proj = [round((u[0] * 2 - 2 * k - 1) * vy * 16 / length) for k in range(W)]
                        proj += [0] * (640 - W)
                        proj += [round((2 * k + 1 - u[1] * 2) * vx * 16 / length) for k in range(H)]
                        assert max(map(abs, proj)) < 32768
                        b.add(bank, base, proj)
                        b.add(bank, base + 1024, [d >> 8 for d in proj])
                    idx = diagonal[pair]
                    lo, hi = 0x80 + 8 * (idx % 4), 32 + idx // 4
                normal_count[angle] += 1
            b.add(
                0, pointer - 0x8000, [vid, vid >> 8, child, child >> 8, dest, angle, material, nxt]
            )
            b.add(1, 0x1000 + index, [lo])
            b.add(1, 0x1400 + index, [hi])
    for axis in (0, 1):
        for hi in (0, 1):
            b.add(
                1,
                axis * 1024 + hi * 512,
                [p[axis] >> (8 * hi) for p in g.points],
                ("vertexX", "vertexY")[axis] + ("L", "H")[hi],
            )
    b.add(1, 0x800, [round(24 * log2(abs(d * 2 + 1))) for d in range(-768, 768)])
    b.add(1, 0xE00, [round(atan(2 ** (v / 24)) * 128 / pi) for v in range(-256, 256)])
    b.add(
        1,
        0x1800,
        [sum(a < (i if i < 128 else i - 256) for a in RAYS) for i in range(256)],
        "angleColumn",
    )
    b.add(1, 0x1900, [v for v in cellptr], "cellLo")
    b.add(1, 0x1A00, [v >> 8 for v in cellptr], "cellHi")
    b.add(1, 0x1B00, [s.sector for s in g.cells], "cellSector")
    b.add(1, 0x1C00, [round(10 * log2(k * 2 + 1)) for k in range(W)], "axisDepth")
    b.add(1, 0x1F00, RAYS, "bearings")
    print("diagonal lines", len(diagonal), "orientations", len(normal_count))


def projection(b):
    # The reciprocal distance to a planar edge is affine in screen X.
    # Quantize its logarithm, so combining with the distance costs an ADC.
    table = []
    for angle in range(256):
        a = angle * pi / 128
        for col in range(32):
            dot = cos(a) + sin(a) * (col - 15.5) / F
            table.append(min(84, round(10 * log2(1.28 / max(0.005, dot)))))
    b.add(2, 0, table)
    b.add(
        3,
        0,
        [
            min(88, max(0, round(44 - h * 4 * F * 1.28 * 2 ** (-k / 10))))
            for h in range(-32, 32)
            for k in range(128)
        ],
    )
    b.add(5, 0, [round(10 * log2(max(1, d))) for d in range(1536)], "distanceTable")


def environment(b, g):
    assert all(s[0] % 8 == 0 and s[1] % 8 == 0 for s in g.sectors)
    # 8 units per tick, stored with a 256-unit bias.
    b.constants["NS"] = len(g.sectors)
    b.constants["CELL_COUNT"] = len(g.cells)
    b.put(5, "sectorFloor", [(s[0] // 8) + 32 for s in g.sectors])
    b.put(5, "sectorCeil", [(s[1] // 8) + 32 for s in g.sectors])
    b.put(5, "sectorFlags", [flags(i, s) for i, s in enumerate(g.sectors)])
    b.put(5, "sectorCell", [c.sector for c in g.cells])
    b.constants["INIT_YAW"] = round(-g.spawn[2] * 128 / 180) % 256
    x, y = g.pos(*g.spawn[:2])
    b.constants.update(INIT_X=round(x * 64), INIT_Y=round(y * 64))
    b.put(5, "stepX", [round(32 * cos(i * pi / 128)) for i in range(256)], 256)
    b.put(5, "stepY", [round(32 * sin(i * pi / 128)) for i in range(256)], 256)
    atlas = camera_cells(g)
    g.walk = collision(g, atlas)
    for n, k in enumerate(range(0, len(atlas), 8192)):
        b.add(6 + n, 0, g.walk[k : k + 8192])
    return atlas


def build(out, file):
    from portals.graphics import graphics, sheets

    out.mkdir(exist_ok=True, parents=True)
    wad = Wad(file)
    if wad.sha256 != EXPECTED_SHA256:
        raise ValueError(
            "This build targets the E1M1 geometry and triggers of shareware DOOM1.WAD v1.9"
        )
    g = Geometry(wad)
    g.info()
    b = Banks()
    portals(b, g)
    projection(b)
    atlas = environment(b, g)
    (out / "cells.bin").write_bytes(atlas)
    (out / "walk.bin").write_bytes(g.walk)
    map_display(b, g, atlas)
    things(b, g, atlas)
    graphics(out, b, g)
    sheets(b, g)
    with (out / "object-tables.inc").open("w") as f:
        from math import tan

        for label, values in [
            ("heightPhase", b.phase),
            ("actorLog", [round(24 * log2(max(1, k * 2))) for k in range(96)]),
            ("actorRange", [round(10 * log2(2.56 * max(1, k))) for k in range(96)]),
            (
                "radialAdjust",
                [
                    round(-10 * log2(max(abs(sin(i * pi / 128)), abs(cos(i * pi / 128)))))
                    for i in range(64)
                ],
            ),
            ("clipRadial", [round(-10 * log2(cos(i * pi / 128))) for i in range(28)]),
            (
                "spriteX",
                [min(240, max(16, 128 + round(160 * tan(i * pi / 128)))) for i in range(-27, 28)],
            ),
        ]:
            f.write(label + ": .byte " + ",".join(map(str, values)) + "\n")
    from portals.music import compile_score

    compile_score(g.wad, out, b)
    b.finish(out)
    print(
        "used bytes", [(i, max(b.used[i], default=-1) + 1) for i in (0, 1, 2, 3, 4, 5, 59, 60, 61)]
    )


def things(b, g, atlas):
    types = (9, 3004, 3001, 2018, 2019, 2007, 2012, 2011, 2035)
    actors = []
    for kind, t in enumerate(types):
        for x, y, _, n, flags in g.things:
            if n != t or flags & 16 or not flags & 4:
                continue
            px, py = map(int, g.pos(x, y))
            cell = atlas[py * W + px]
            assert cell != 255
            sec = g.cells[cell].sector
            actors.append([px, px >> 8, py, py >> 8, sec, kind])
    b.constants["ACTOR_COUNT"] = len(actors)
    b.constants["ENCOUNT"] = sum(a[-1] < 3 for a in actors)
    assert len(actors) <= 48
    data = []
    for field in zip(*actors):
        data.extend(field)
        data += [0] * (48 - len(field))
    b.put(5, "actorData", data)
    b.put(5, "slotKinds", [a[-1] for a in actors])
    print(len(actors), "actors,", b.constants["ENCOUNT"], "hostile")


def collision(g, atlas):
    """Keep the camera back from one-sided and explicitly impassable lines."""
    from convert import distance_sq

    result = atlas.copy()
    coords = g.wad.records("VERTEXES", "<hh")
    for v, u, flags, _, _, _, back in g.lines:
        if back != 65535 and not flags & 1:
            continue
        a, c = g.pos(*coords[v]), g.pos(*coords[u])
        x0, x1 = sorted((int(a[0]), int(c[0])))
        y0, y1 = sorted((int(a[1]), int(c[1])))
        for y in range(max(0, y0 - 2), min(H, y1 + 2)):
            for x in range(max(0, x0 - 2), min(W, x1 + 2)):
                if distance_sq(x + 0.5, y + 0.5, a, c) < 1.5**2:
                    result[y * W + x] = 255
    return result


def map_display(b, g, raw):
    def column(x):
        return min(59, int(x * 60 / W))

    def row(y):
        return min(39, int(y * 40 / H))

    density = Counter((column(i % W), row(i // W)) for i, k in enumerate(raw) if k != 255)
    masks = [0] * 704
    for (x, y), v in density.items():
        if v > 10:
            masks[(1 + y // 2) * 32 + 1 + x // 2] |= 1 << ((y % 2) * 2 + x % 2)

    def sx(x):
        return 10 + 4 * column(x)

    def sy(y):
        return 26 + 4 * row(y)

    g.masks = masks
    b.put(5, "mapX", [sx(i * 4 + 2) for i in range(144)])
    b.put(5, "mapY", [sy(i * 4 + 2) for i in range(88)])
    doors = [(289, 56), (462, 224), (472, 247), (472, 324)]
    b.put(5, "doorX", [sx(x) for x, y in doors])
    b.put(5, "doorY", [sy(y) for x, y in doors])
    b.constants.update(DOOR_COUNT=4, EXITX=115, EXITY=85)
