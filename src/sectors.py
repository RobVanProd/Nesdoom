"""Preserve the sector under each open cell and the characteristic wall finishes."""


def finish(name):
    # Door switches are encoded independently from one-sided surfaces.
    if name.startswith("STARG"):
        return 4
    if name.startswith("STAR"):
        return 0
    if name.startswith("BROWNGRN"):
        return 5
    if name.startswith(("BROWN", "STONE", "BRICK")):
        return 1
    if name.startswith(("COMP", "TEK", "METAL")):
        return 2
    if name.startswith(("SW1", "EXIT")):
        return 7
    return 6


def zones(grid, w, h, origin, size, vertices, lines, sides, sectors):
    # Build loops from both sidedefs. A same-sector two-sided line
    # contributes twice, cancelling in the parity test.
    bounds = [[] for _ in sectors]
    for v, u, _, _, _, front, back in lines:
        for side in (front, back):
            if side != 65535:
                bounds[sides[side][5]].append((vertices[v], vertices[u]))

    def inside(x, y, edges):
        return (
            sum(
                (a[1] > y) != (b[1] > y) and x < a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1])
                for a, b in edges
            )
            % 2
        )

    result = grid.copy()
    for j in range(h):
        for i in range(w):
            if grid[j * 128 + i]:
                continue
            x = origin[0] + (i + 0.5) * size
            y = origin[1] - (j + 0.5) * size
            k = next(n for n, edges in enumerate(bounds) if inside(x, y, edges))
            floor, ceiling, light = sectors[k][2:5]
            # Positive values are traversable. Reserve the high bit for DDA.
            result[j * 128 + i] = (
                64 * ceiling.startswith(b"F_SKY")
                + 32 * floor.startswith(b"NUKAGE")
                + 16 * ceiling.startswith(b"TLITE")
                + 8 * (light < 144)
            )
    return result
