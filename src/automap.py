"""Fit the connected map on one paused screen without cropping corridors."""


def collapse(lines, limit):
    """Drop outside margins and merge equal adjacent cross-sections."""
    groups = [[i] for i, row in enumerate(lines) if any(row)]
    # Spread the removals over the level. Merge only identical cross-sections,
    # so a strip with a unique turn or door always retains its own cell.
    count = len(groups) - limit
    for n in range(count):
        pairs = [
            k for k in range(len(groups) - 1) if lines[groups[k][0]] == lines[groups[k + 1][0]]
        ]
        assert pairs, "cannot fit the map without losing detail"
        target = (n + 0.5) * len(lines) / count
        k = min(
            pairs,
            key=lambda i: (len(groups[i]) + len(groups[i + 1]), abs(groups[i][-1] + 0.5 - target)),
        )
        groups[k : k + 2] = [groups[k] + groups[k + 1]]
    return groups


def overview(world, w, h):
    def cell(x, y):
        tile = world[x * 64 + y]
        return tile if tile >= 192 else int(tile < 128)

    columns = collapse([[cell(x, y) for y in range(h)] for x in range(w)], 60)
    rows = collapse([[cell(x, y) for x in range(w)] for y in range(h)], 40)
    assert len(columns) == 60 and len(rows) == 40
    # Point to pixel centers for the marker sprites.
    map_x = [0] * w
    map_y = [0] * h
    for i, group in enumerate(columns):
        for x in group:
            map_x[x] = 10 + i * 4
    for j, group in enumerate(rows):
        for y in group:
            map_y[y] = 26 + j * 4
    door = {}
    masks = [0] * 704
    for j, ys in enumerate(rows):
        for i, xs in enumerate(columns):
            kind = cell(xs[0], ys[0])
            if kind:
                masks[32 * (1 + j // 2) + 1 + i // 2] |= 1 << ((j % 2) * 2 + i % 2)
            if kind >= 192:
                door.setdefault(kind, []).append((map_x[xs[0]], map_y[ys[0]]))
    assert sorted(door) == list(range(192, 192 + len(door)))

    def centers(axis):
        return [sum(p[axis] for p in door[k]) // len(door[k]) for k in sorted(door)]

    return masks, {
        "mapX": map_x,
        "mapY": map_y,
        "doorX": centers(0),
        "doorY": centers(1),
    }
