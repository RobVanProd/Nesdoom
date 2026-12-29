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
    """Keep every circular boundary within one 8-page group.

    Y selects the edge in eight parallel pages. Most cells draw every
    endpoint from one vertex page, so the assembly skips the page test
    there. A fourth group accepts mixed cells and any overflow.
    """
    assert len(g.cells) < 255 and len(g.points) <= 512
    pos = [0] * len(g.cells)
    used = [0] * 4
    for i in sorted(range(len(g.cells)), key=lambda i: -len(g.cells[i].vertices)):
        vertices = g.cells[i].vertices
        pages = {g.index[p] // 256 for p in vertices}
        choices = (0, 1, 3) if pages == {0} else (2, 3) if pages == {1} else (3,)
        group = next(k for k in choices if used[k] + len(vertices) <= 256)
        pos[i] = 0x8000 + 0x800 * group + used[group]
        used[group] += len(vertices)
    print("edge slots", *used)
    return pos


def flags(i, s):
    return (
        int(s[2].startswith(b"NUKAGE")) * 32
        + int(s[3].startswith(b"F_SKY")) * 64
        + int(s[3].startswith(b"TLITE")) * 16
        + int(s[4] < 144) * 8
        + int(s[2].startswith(b"FLAT14") or i == 38) * 2
        + int(i in (25, 26, 27, 36, 42, 43)) * 4
    )


def pack_diagonal(b, bank, base, proj, tangent):
    """Represent rounded affine sequences exactly in blocks of eight.

    The same within-block increment varies by at most one from one
    block to the next. Use the minimum and a one-bit rounding mask.
    Both coordinates share the page, with Y starting at block 72.
    """
    bases, masks, offsets = [], [], []
    for axis in (proj[:W], proj[W:]):
        rows = [axis[i : i + 8] for i in range(0, len(axis), 8)]
        minima = [min(row) for row in rows]
        delta = [min(v - m for v, m in zip(col, minima)) for col in zip(*rows)]
        offsets.extend(delta)
        bases.extend(minima)
        for row, low in zip(rows, minima):
            carry = [value - low - d for value, d in zip(row, delta)]
            assert set(carry) <= {0, 1} and all(0 <= d < 255 for d in delta)
            masks.append(sum(c << k for k, c in enumerate(carry)))
    assert len(masks) == len(bases) == 116
    b.add(bank, base, bases)
    b.add(bank, base + 128, [d >> 8 for d in bases])
    b.add(bank, base + 256, masks)
    # The high byte of each depth base starts 128 bytes after its
    # low byte. Reuse the very same four indices in the other page to
    # locate the camera along this edge. Endpoint orientation supplies
    # the sign. Tangent coordinates wrap at the 64-unit panel width.
    block_u = []
    for axis, (scale, extent) in enumerate(zip(tangent, (W, H))):
        at = 116 + 128 * axis
        b.add(bank, base + 256 + at, offsets[8 * axis : 8 * axis + 8])
        b.add(bank, base + at, [round((2 * i + 1) * scale * 16) for i in range(8)])
        block_u.extend(round(2 * i * scale * 16) for i in range(0, extent, 8))
    assert len(block_u) == 116
    b.add(bank, base + 384, block_u)


def portal_kind(g, sid, dest):
    """Select the portal class from invariant sidedef properties.

    A floor can be continuous, lower, a short step, a tall riser, or a
    change of color. A ceiling can be continuous, receding, or lower.
    Moving sectors keep the fully dynamic path, including their neighbors.
    """
    if dest >= 128:
        return 0
    if dest in DYNAMIC or sid in DYNAMIC:
        return 15
    before, after = g.sectors[sid], g.sectors[dest]
    if after[0] >= after[1]:
        return 0
    surface = flags(dest,after) ^ flags(sid,before)
    dz = (after[0] - before[0]) // 8
    floor = 1 if dz<0 else 2 if 0<dz<4 else 3 if dz>=4 else 4 if surface & 38 else 0
    ceiling = 2 if after[1]<before[1] else int(after[1]!=before[1] or bool(surface & 80))
    kind = floor + 5*ceiling
    # The short path for simple drops uses a constant deck tile.
    assert kind != 1 or not (flags(sid, before) & 32)
    assert 1 <= kind < 15
    return kind


def portals(b, g):
    cellptr = layout(g)
    diagonal = {}
    normal_count = Counter()
    # One-sided wall and two-plane classes come first. The last four
    # select only a floor or only a ceiling. Geometry and all heights
    # are unchanged, including the dynamic class for moving neighbors.
    order = (0, 6, 12, 13, 15, 3, 4, 7, 8, 9, 11, 14, 1, 2, 5, 10)
    for i, c in enumerate(g.cells):
        sid = c.sector
        for j, (a, p) in enumerate(edges(c.vertices)):
            nxt = cellptr[i] + ((j + 1) % len(c.vertices))
            vid = g.index[p]
            pointer = cellptr[i] + j
            child = 0
            dest = 255
            material = 0
            if (p, a) in g.halfedges:
                h, back = g.halfedges[p, a]
                child = cellptr[h] + ((back + 1) % len(g.cells[h].vertices))
                dest = g.cells[h].sector
                if dest == sid or (
                    sid not in DYNAMIC
                    and dest not in DYNAMIC
                    and g.sectors[dest][:2] == g.sectors[sid][:2]
                    and flags(dest, g.sectors[dest]) & 0x76 == flags(sid, g.sectors[sid]) & 0x76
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
            assert 0 <= material < 16
            dx, dy = p[0] - a[0], p[1] - a[1]
            angle = round(atan2(-dx, dy) * 128 / pi) & 255
            # Assign the repeating wall families by side and orientation.
            # Moving sectors still select their height class at draw time.
            if material in (0, 1, 6, 7, 13, 14):
                axis = (angle + 32) // 64 % 2
                if sid in DYNAMIC:
                    material = 13 + axis
                else:
                    floor, ceiling = g.sectors[sid][:2]
                    material = (6 if ceiling - floor >= 13 * 8 else 0) + axis
            material |= 16 * order.index(portal_kind(g, sid, dest))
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
                        bank = 32 + idx // 16
                        base = 512 * (idx % 16)
                        vx, vy = v[0] - u[0], v[1] - u[1]
                        length = hypot(vx, vy)
                        proj = [round((u[0] * 2 - 2 * k - 1) * vy * 16 / length) for k in range(W)]
                        proj += [round((2 * k + 1 - u[1] * 2) * vx * 16 / length) for k in range(H)]
                        assert max(map(abs, proj)) < 32768
                        pack_diagonal(b, bank, base, proj, (vx / length, vy / length))
                    idx = diagonal[pair]
                    # All 102 diagonals fit a 7-bit key. The remaining bit
                    # records which orientation the wall is viewed from.
                    lo, hi = 2 * idx + int(a != u), 32 + idx // 16
                normal_count[angle] += 1
            # The flag byte carries the vertex page, the Y axis bit,
            # the diagonal flag, the child group and three high bits.
            # Both opposite sides point at the edge after the shared one.
            assert not hi & ~0x27
            assert (pointer & 0x700) == 0 and (child & 0x700) == 0
            group = (pointer >> 11) & 3
            assert group == 3 or vid // 256 == int(group == 2)
            flags_byte = ((vid >> 8) << 7) | (angle & 64) | ((child >> 8) & 24) | hi
            fields = (vid, nxt, flags_byte, dest, child, angle, material, lo)
            for page, value in enumerate(fields):
                b.add(0, pointer - 0x8000 + page * 256, [value])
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
    # The sign of the displacement selects a page, including the
    # half-sample correction when a wall lies ahead of the camera.
    b.add(1, 0x1200, [round(10 * log2(abs(k * 2 + 1))) for k in range(-768, 768)], "axisDepth")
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
    # For angles facing away from the view, every ray gets the
    # same saturated value. Let these rows share their predecessor
    # and keep the intervening 2 KiB for the other strip tables.
    first, end = 96 * 32, 160 * 32
    assert table[first:end] == table[first - 32:first] * 64
    b.add(2, 0, table[:first])
    b.add(2, end, table[end:])
    rows = [32 * (i if not 96 <= i < 160 else 95) for i in range(256)]
    b.add(2, first, rows, "scaleByte")
    b.add(2, first + 256, [0x80 + (i >> 8) for i in rows], "scalePage")
    # Both the height and texture tables use 128-byte rows. Clamp
    # planes at height deltas -32..31 and texture phases at log
    # distances 16..79, with their respective slot addresses.
    bases = [128 * max(0, min(63, i - 32)) for i in range(128)]
    b.add(2, first + 512, [0xA0 + (i >> 8) for i in bases], "planeHigh")
    b.add(2, first + 640, bases, "planeLow")
    b.add(2, 0x1300, [0x80 + (i >> 8) for i in bases[16:]], "phasePage")
    b.add(2, 0x1380, [i << 4 for i in range(128)], "texturePhase")
    b.add(
        3,
        0,
        [
            min(90, max(0, round(44 - h * 4 * F * 1.28 * 2 ** (-k / 10))))
            for h in range(-32, 32)
            for k in range(128)
        ],
    )
    b.add(5, 0, [round(10 * log2(max(1, d))) for d in range(1536)], "distanceTable")


def pack_atlas(b, walk):
    """Deduplicate 8x4 blocks. Keep every one of the 576x352 collision samples."""
    blocks = {}
    for y in range(0, H, 4):
        for x in range(0, W, 8):
            base = y * W + x
            block = b"".join(walk[k : k + 8] for k in range(base, base + 4 * W, W))
            if block not in blocks:
                index = len(blocks)
                assert index < 1024
                b.add(8 + index // 256, 32 * (index % 256), block)
                blocks[block] = index
            address = 32 * blocks[block]
            bank = 6 + y // 176
            slot = 72 * ((y // 4) % 44) + x // 8
            b.add(bank, slot, [address])
            b.add(bank, 4096 + slot, [address >> 8])
    print(len(blocks), "distinct collision blocks")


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
    pack_atlas(b, g.walk)
    return atlas


def build(out, file, *, lights=False):
    from portals.graphics import graphics
    from portals.surfaces import profiles

    out.mkdir(exist_ok=True, parents=True)
    wad = Wad(file)
    if wad.sha256 != EXPECTED_SHA256:
        raise ValueError(
            "This build targets the E1M1 geometry and triggers of shareware DOOM1.WAD v1.9"
        )
    g = Geometry(wad)
    g.info()
    b = Banks()
    b.lights = lights
    portals(b, g)
    projection(b)
    atlas = environment(b, g)
    (out / "cells.bin").write_bytes(atlas)
    (out / "walk.bin").write_bytes(g.walk)
    map_display(b, g, atlas)
    things(b, g, atlas)
    graphics(out, b, g)
    profiles(b, g)
    # A height plus the 197-step texture bias minus eye height
    # always indexes the upper half-page. Both lifts and all four
    # moving ceilings remain inside the range of static heights.
    assert all(15 <= z // 8 + 32 <= 65 for sec in g.sectors for z in sec[:2])
    surfaces = [flags(i, s) for i, s in enumerate(g.sectors)]
    # A zero requests the animated nukage tile.
    floors = [0 if s & 32 else 0x55 if s & 2 else 0xCC if s & 4 else 0x99 for s in surfaces]
    roofs = [0 if s & 64 else 0xAA if s & 16 else 0x11 for s in surfaces]
    b.add(2, 0xF00, floors, "sectorDeck")
    b.add(2, 0xF80, roofs, "sectorRoof")
    # ROL packs row parity and the silhouette comparison into bits
    # 1:0. Keep the raw height above them for a simultaneous row
    # lookup, using bit 7 for the direction of the strip.
    for key, offset in (("bottomRim", 0x1000), ("topRim", 0x1100)):
        b.add(2, offset, [b.rims[key][(i & 3) | ((i >> 5) & 4)] for i in range(256)], key)
    b.add(2, 0x1200, [max(0, ((i & 127) - 2) // 4) for i in range(256)], "rimRow")
    with (out / "object-tables.inc").open("w") as f:
        from math import tan

        for label, values in [
            ("rayTangents", [a + 64 for a in RAYS]),
            # Project a sprite center onto the closest ray. The edge
            # lookup instead gives the *first* ray clockwise of a vertex.
            ("actorColumn", [round(15.5 + F * tan(i * pi / 128)) for i in range(-27, 28)]),
            ("heightPhase", b.phase),
            ("heightPhaseHi", b.phase_hi),
            ("actorLog", [round(24 * log2(max(1, k * 2))) for k in range(96)]),
            ("actorRange", [round(10 * log2(2.56 * max(1, k))) for k in range(96)]),
            (
                "radialAdjust",
                [
                    round(-10 * log2(max(abs(sin(i * pi / 128)), abs(cos(i * pi / 128)))))
                    for i in range(64)
                ],
            ),
            ("clipRadial", [round(-10 * log2(cos(i * pi / 128))) for i in range(-27, 28)]),
            ("actorDeflection", [abs(i) for i in range(-27, 28)]),
            (
                "spriteX",
                [min(240, max(16, 128 + round(160 * tan(i * pi / 128)))) for i in range(-27, 28)],
            ),
        ]:
            where = "CODE" if label in ("rayTangents","heightPhase","heightPhaseHi") else "OAMCODE"
            f.write(f'.segment "{where}"\n')
            f.write(label + ": .byte " + ",".join(map(str, values)) + "\n")
    with (out / "roof-tables.inc").open("w") as f:
        for key, values in b.roof.items():
            f.write(key + ": .byte " + ",".join(map(str, values)) + "\n")
    with (out / "deck.inc").open("w") as f:
        for key, values in b.grid.items():
            f.write(key + ": .byte " + ",".join(map(str, values)) + "\n")
    with (out / "ceiling.inc").open("w") as f:
        for key, values in b.lamps.items():
            f.write(key + ": .byte " + ",".join(map(str, values)) + "\n")
    from portals.music import compile_score

    compile_score(g.wad, out, b)
    # These slots are populated by the assembler, including the transfer IRQ.
    assert not any(b.used[i] for i in (4, 12, 55, 60, 61))
    b.finish(out)
    print(
        "used bytes", [(i, max(b.used[i], default=-1) + 1) for i in (0, 1, 2, 3, 4, 5, 59, 60, 61)]
    )


def actor_mask():
    assert W == 18 * 32 and H == 11 * 32
    masks = [0] * 512
    # The actor projector rejects |dx| or |dy| >= 96. Adjacent bins
    # overlap by 31 in the difference of their local coordinates.
    for y in range(-95, 96):
        for x in range(-95, 96):
            if max(abs(x), abs(y)) < 4:
                bits = 255
            else:
                # 27 bearing units at the screen edge plus 16 in
                # either direction within an octant. Allow another
                # three for the 6502's log and angle quantization.
                angle = round(atan2(y, x) * 128 / pi)
                bits = sum(
                    1 << i for i in range(8) if abs((angle - i * 32 + 128) % 256 - 128) <= 46
                )
            for row in {y // 32, (y + 31) // 32}:
                for col in {x // 32, (x + 31) // 32}:
                    masks[256 + 18 * row + col] |= bits
    return masks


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
    # A bin is 32 map samples square. Build a conservative eight-bit
    # visibility mask over every possible displacement of two samples
    # in two such bins. A pick-up in reach survives any heading.
    # joinCuts starts at vertexCached + 384. The end of vertexDir
    # shares its 512 bytes with the candidate list and polar coordinates.
    assert len(g.points) <= min(384, 512 - 3 * len(actors) - 1)
    b.add(1, 0x1000, actor_mask(), "nearBin")
    b.put(5, "binStart", [x // 32 + 18 * (y // 32) for x, _, y, *_ in actors])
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
