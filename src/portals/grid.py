"""Project the members of a square lattice, one line at a time.

A line is identified by its normal relative to the camera and its
perpendicular distance divided by eye height. Neither the map nor
any particular view is baked into these tables.
"""

from math import sin, cos, pi, floor

BANKS = list(range(24, 31)) + list(range(39, 56))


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
    assert len(BANKS) == 24
    first = []
    for angle in range(96):
        for d in range(64):
            run = project(angle, 4 * d)
            b.add(BANKS[angle // 4], (angle % 4) * 2048 + d * 32, run)
            if angle >= 92:
                continue
            if angle and d <= 10 * sin(angle * pi / 128):
                nearest = next((i for i, t in enumerate(run[:23]) if t != 255), 255)
            else:
                nearest = min(run) // 8
            first.append(nearest)
    # Reject lines not intersecting the screen at this horizon.
    b.add(13, 0x900, first, "firstRow")
    b.add(
        13,
        0x500,
        [min(64, round(d * 5 / max(1, h))) for h in range(16) for d in range(64)],
        "deckDepth",
    )
    b.grid = {
        "deckBank": [BANKS[i // 4] for i in range(96)],
        "verticalLimit": [int(10 * sin(i * pi / 128)) + 1 if i else 0 for i in range(96)],
    }
    posts = {}
    for axis, vertical in (("Row", False), ("Column", True)):
        for name, base, vote in (("Steel", 1, 0), ("Blue", 2, carpet)):
            ids = seam_tiles(a, vertical, base, vote)
            if vertical:
                posts[name] = ids
            else:
                # Upper bits select a row. Include them in the lookup
                # to avoid unpacking the three low bits at every column.
                b.grid["edgeRow" + name] = ids * 23
                b.grid["edgeBack" + name] = [ids[k] for k in (0, 1, 3, 2, 5, 4, 7, 6)] * 23
    wall = b.grid["edgeRowSteel"][:8]
    wall.append(a.tile(["11111111"] * 7 + ["01010101"]))
    post = posts["Steel"]
    b.grid["postGray"] = post[:8] * 32
    b.grid["postBlue"] = posts["Blue"][:8] * 32
    for paint, name in (("Steel", "postGrayBack"), ("Blue", "postBlueBack")):
        b.grid[name] = [posts[paint][i] for i in (8, 1, 5, 4, 3, 2, 7, 6)] * 32
    b.roof = {
        "roofBank": b.grid["deckBank"],
        "roofVertical": b.grid["verticalLimit"],
        "roofBeam": [wall[i] for i in (8, 1, 5, 4, 3, 2, 7, 6)] * 23,
        "roofBack": [wall[i] for i in (8, 1, 4, 5, 2, 3, 6, 7)] * 23,
        "roofRight": [post[i] for i in (0, 1, 3, 2, 5, 4, 7, 6)] * 32,
        "roofLeft": [post[i] for i in (8, 1, 4, 5, 2, 3, 6, 7)] * 32,
    }
    print("after floor", len(a.slots), "patterns left")
