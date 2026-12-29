"""Project the members of a square lattice, one line at a time.

A line is identified by its normal relative to the camera and its
perpendicular distance divided by eye height. Neither the map nor
any particular view is baked into these tables.
"""

from math import sin, cos, pi, floor

BANKS = list(range(24, 31)) + list(range(39, 55))


def project(angle, distance):
    """Return a column (or row) of addresses for one ground seam."""
    phi = angle * pi / 128
    c, s = cos(phi), sin(phi)
    # Projecting a straight line at constant Z gives another line.
    # (Y - horizon) * distance = height * (20 * cos + X * sin)
    vertical = distance <= 40 * s and s > 0
    if vertical:
        origin, delta = 16 - 20 * c / s, distance / (s * 40)
    elif distance:
        origin, delta = 40 * (20 * c - 16 * s) / distance, 40 * s / distance
    else:
        return [255] * 32
    # Meet the next tile exactly at its top or midpoint. Steep lines
    # use the corner-to-corner pair. Codes 0 and 1 are the parallels.
    scale = 1 if delta > 0.5 else 2
    stops = [floor((origin + x * delta) * scale + 0.5) * (2 // scale) for x in range(33)]
    out = []
    for p, q in zip(stops, stops[1:]):
        if not 0 <= p < (64 if vertical else 46):
            out.append(255)
            continue
        if p == q:
            shape = p & 1
        elif q - p == 1:
            shape = 2 + 2 * (p & 1)
        else:
            assert q == p + 2
            shape = 6
        out.append((p // 2) * 8 + shape)
    return out


def seam_tiles(a, vertical, base, vote):
    codes = []
    for shape in range(8):
        v0, v1 = [(0, 0), (4, 4), (0, 4), (4, 0), (4, 8), (8, 4), (0, 8), (8, 0)][shape]
        data = [[str(base)] * 8 for _ in range(8)]
        data[1][3] = "0" if base == 2 else "2"
        for i in range(8):
            j = min(7, (v0 * (15 - i * 2) + v1 * (i * 2 + 1)) // 16)
            ink = "0" if base == 2 or i % 2 == 0 else "1"
            if vertical:
                data[i][j] = ink
            else:
                data[j][i] = ink
        codes.append(a.tile(data, vote))
    if vertical:
        data = [(str(base) * 7) + ("0" if base == 2 or y % 2 == 0 else "1") for y in range(8)]
        codes.append(a.tile(data, vote))
    return codes


def grid(a, b, carpet):
    assert len(BANKS) == 23
    # Bearings 92..95 used to occupy an additional 8 KiB bank.
    # The renderer rejects every |bearing| >= 92 before mapping.
    first = []
    shapes = (0, 1, 2, 4, 6)
    # Four horizontal samples can be represented by a small set of
    # shapes. Keep the phase of the clipped line by padding each cut
    # end with any matching fragment. No padded sample is displayed.
    groups = set()
    lines = {}
    for angle in range(92):
        for d in range(64):
            run = project(angle, 4 * d)
            if angle and d <= 10 * sin(angle * pi / 128):
                packed = [255 if t == 255 else t // 8 * 5 + shapes.index(t % 8) for t in run]
                nearest = next((i for i, t in enumerate(run[:23]) if t != 255), 255)
                # A post can use only rows 0..22. Save its first valid
                # row in the next byte for the direct walking path.
                packed[23] = nearest
                b.add(BANKS[angle // 4], (angle % 4) * 2048 + d * 32, packed)
            else:
                # Horizontal samples are monotone in row order. Exactly
                # the two shapes ending at the next corner advance by a
                # full tile, so the CPU can track the row from the shape.
                nearest = min(run) // 8
                if nearest < 23:
                    start = next(i for i, t in enumerate(run) if t != 255)
                    row = nearest
                    for value in run[start:]:
                        if row >= 23:
                            assert value == 255
                        else:
                            assert value // 8 == row
                            row += value % 8 in (4, 6)
                    words = [tuple(t % 8 for t in run[i : i + 4]) for i in range(0, 32, 4)]
                    groups.update(t for t in words if 7 not in t)
                    # One entry for each possible near clip. A line that
                    # starts at column zero gives its row with bit 7 set.
                    # Otherwise it enters on exactly the requested row,
                    # so only the first column is needed. 255 is empty.
                    heads = []
                    for minimum in range(23):
                        x = next((i for i, t in enumerate(run) if minimum <= t // 8 < 23), 255)
                        if x not in (0, 255):
                            assert run[x] // 8 == minimum
                        heads.append((128 + nearest) if x == 0 else x)
                    lines[angle, d] = words, heads
                else:
                    # An empty line can still be queried on the direct path.
                    b.add(BANKS[angle // 4], (angle % 4) * 2048 + d * 32, [255] * 32)
            first.append(nearest)

    patterns = sorted(groups, key=lambda t: (t[3] in (4, 6), t))
    assert len(patterns) == 36

    def match(word):
        # Clipped samples are 255, so their three shape bits are all set.
        # A complete pattern has only shapes 0, 1, 2, 4 and 6.
        return next(
            i for i, t in enumerate(patterns) if all(x == 7 or x == y for x, y in zip(word, t))
        )

    codes = {word: match(word) for word in {w for words, _ in lines.values() for w in words}}
    for (angle, d), (words, heads) in lines.items():
        # Byte 31 suppresses floor lines clipped below row 20.
        # Steep posts still use all 23 available rows.
        stream = [codes[t] for t in words] + heads + [255]
        b.add(BANKS[angle // 4], (angle % 4) * 2048 + d * 32, stream)
    # Reject lines not intersecting the screen at this horizon.
    b.add(13, 0x900, first, "firstRow")
    b.add(
        13,
        0x500,
        [min(64, round(d * 5 / max(1, h))) for h in range(16) for d in range(64)],
        "deckDepth",
    )
    # These pointers are needed only during line selection in bank 13.
    for n, name, source, count in ((0, "row", "firstRow", 92), (184, "depth", "deckDepth", 16)):
        addresses = [b.constants[source] + 64 * i for i in range(count)]
        b.add(13, 0x400 + n, addresses, name + "Lo")
        b.add(13, 0x400 + n + count, [a >> 8 for a in addresses], name + "Hi")
    # Expand the signed bearing here, once. gridLines has already
    # culled the unused gap from 92 through 164 before indexing.
    bearings = [min(91, i, 256 - i) for i in range(256)]
    b.grid = {
        "deckBank": [BANKS[i // 4] for i in bearings],
        "deckPages": [160 + 8 * (i % 4) for i in bearings],
        "verticalLimit": [int(10 * sin(i * pi / 128)) + 1 if i else 0 for i in bearings],
    }

    # Put the patterns that step after their fourth sample last.
    # This turns that step into a single CPY in the drawing code.
    split = sum(t[3] not in (4, 6) for t in patterns)
    b.constants["seamSplit"] = split
    b.constants["seamCount"] = len(patterns)
    steps = [int(t[i] in (4, 6)) for i in range(3) for t in patterns]
    b.grid["deckStep"] = steps

    def row_tiles(ids, mapping):
        table = dict(zip(shapes, mapping))
        return [ids[table[t[i]]] for i in range(4) for t in patterns]

    posts = {}
    for vertical in (False, True):
        for name, base, vote in (("Steel", 1, 0), ("Blue", 2, carpet)):
            ids = seam_tiles(a, vertical, base, vote)
            if vertical:
                posts[name] = ids
            else:
                if name == "Steel":
                    wall = ids.copy()
                # Four tile tables share a pattern index. Crossing a
                # column changes the table, so Y remains available.
                b.grid["edgeRow" + name] = row_tiles(ids, shapes)
                b.grid["edgeBack" + name] = row_tiles(ids, (0, 1, 3, 5, 7))
    wall.append(a.tile(["11111111"] * 7 + ["01010101"]))
    post = posts["Steel"]
    b.grid["postGray"] = [post[i] for i in shapes] * 32
    b.grid["postBlue"] = [posts["Blue"][i] for i in shapes] * 32
    for paint, name in (("Steel", "postGrayBack"), ("Blue", "postBlueBack")):
        b.grid[name] = [posts[paint][i] for i in (8, 1, 5, 3, 7)] * 32
    b.roof = {
        "roofBank": b.grid["deckBank"],
        "roofPages": b.grid["deckPages"],
        "roofVertical": b.grid["verticalLimit"],
        "roofStep": steps,
        "roofBeam": row_tiles(wall, (8, 1, 5, 3, 7)),
        "roofBack": row_tiles(wall, (8, 1, 4, 2, 6)),
        "roofRight": [post[i] for i in (0, 1, 3, 5, 7)] * 32,
        "roofLeft": [post[i] for i in (8, 1, 4, 2, 6)] * 32,
    }
    if b.lights:
        # In the lit build the roof joints are painted after the palette
        # vote. They must be interchangeable with a bare ceiling tile.
        for key in ("roofBeam", "roofBack", "roofRight", "roofLeft"):
            assert all(a.classes[tile] == a.classes[0x11] for tile in b.roof[key])
    print("after floor", len(a.slots), "patterns left")
