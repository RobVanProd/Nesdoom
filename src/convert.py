"""Reduce the Hangar footprint to cells, then build tables and CHR for ca65."""

import argparse
import json
from math import ceil, hypot
from pathlib import Path
import struct
import sys
from zipfile import BadZipFile

from font import glyph
from sectors import finish, zones
from wad import Wad, EXPECTED_SHA256

CELL = 64  # WAD units
PITCH = 128  # intermediate row stride, also used by the classic cartridge


def distance_sq(x, y, a, b):
    """Squared distance from a cell center to the nearest point of a linedef."""
    u, v = b[0] - a[0], b[1] - a[1]
    dx, dy = x - a[0], y - a[1]
    t = max(0, min(1, (dx * u + dy * v) / max(1, u * u + v * v)))
    return (dx - t * u) ** 2 + (dy - t * v) ** 2


def inside(x, y, walls):
    """Even-odd test against the one-sided boundaries of the level."""
    hit = False
    for a, b, _ in walls:
        if (a[1] > y) != (b[1] > y):
            crossing = a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1])
            if x < crossing:
                hit = not hit
    return hit


def classic_finish(name):
    families = (
        ("STARTAN", "STARG", "STARB"),
        ("BROWN", "STONE", "BRICK"),
        ("COMP", "TEK", "METAL"),
    )
    return next((i for i, group in enumerate(families) if name.startswith(group)), 3)


def reachable(grid, w, h, start, end):
    """Flood the map with all doors open. The exit switch itself can be in a wall."""
    queue = [start]
    seen = set(queue)
    for x, y in queue:
        for i, j in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if (i, j) in seen or not (0 <= i < w and 0 <= j < h):
                continue
            if 128 <= grid[j * PITCH + i] < 192:
                continue
            seen.add((i, j))
            queue.append((i, j))
    nearest = min(abs(i - end[0]) + abs(j - end[1]) for i, j in seen)
    if nearest > 2:
        raise ValueError("No route from player start to the exit switch")
    return len(seen), nearest


def hangar(wad, detail):
    vertices = wad.records("VERTEXES", "<hh")
    lines = wad.records("LINEDEFS", "<7H")
    things = wad.records("THINGS", "<5h")
    sides = wad.records("SIDEDEFS", "<hh8s8s8sH")
    sectors = wad.records("SECTORS", "<hh8s8shhh")

    # Doom Y increases northward. Leave a closed border around the playable grid.
    left = (min(x for x, _ in vertices) // CELL - 1) * CELL
    top = (ceil(max(y for _, y in vertices) / CELL) + 1) * CELL
    w = ceil((max(x for x, _ in vertices) - left) / CELL) + 2
    h = ceil((top - min(y for _, y in vertices)) / CELL) + 2
    if w > PITCH or h > 64:
        raise ValueError("Level does not fit the Hangar map layout")

    def cell(x, y):
        return int((x - left) // CELL), int((top - y) // CELL)

    def pos(x, y):
        u, v = (x - left) / CELL, (top - y) / CELL
        return int(u), int(u * 256) % 256, int(v), int(v * 256) % 256

    walls, doors = [], []
    end = None
    for v, u, _, special, _, front, back in lines:
        a, b = vertices[v], vertices[u]
        if back == 65535:
            texture = sides[front][4].rstrip(b"\0").decode("ascii")
            walls.append((a, b, texture))
        if special == 1:
            doors.append((a, b))
        if special == 11:
            end = cell((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    if end is None:
        raise ValueError("E1M1 has no type-11 exit")

    material = finish if detail else classic_finish
    grid = bytearray([128]) * (PITCH * h)
    for j in range(h):
        for i in range(w):
            x, y = left + (i + 0.5) * CELL, top - (j + 0.5) * CELL
            if inside(x, y, walls):
                grid[j * PITCH + i] = 0
            else:
                _, _, texture = min(walls, key=lambda wall: distance_sq(x, y, *wall[:2]))
                grid[j * PITCH + i] = 128 + material(texture)

    # Two opposite faces of a thin door operate as one switch. Interior
    # samples span its width without turning the adjacent wall into a door.
    centers = []
    for a, b in doors:
        cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        if any(hypot(cx - x, cy - y) < 48 for x, y in centers):
            continue
        if len(centers) == 8:
            raise ValueError("Too many door groups for the door mask")
        group = len(centers)
        centers.append((cx, cy))
        for s in range(1, 10):
            i, j = cell(a[0] + s * (b[0] - a[0]) / 10, a[1] + s * (b[1] - a[1]) / 10)
            if grid[j * PITCH + i] == 0:
                grid[j * PITCH + i] = 192 + group

    player = next(t for t in things if t[3] == 1)
    yaw = round((-player[2]) % 360 / 360 * 256) % 256
    spawn = (*pos(*player[:2]), yaw)
    # Select up to 12 hard-skill placements nearest to the player start.
    enemies = sorted(
        (t for t in things if t[3] in (9, 3004, 3001) and t[4] & 4),
        key=lambda t: (t[0] - player[0]) ** 2 + (t[1] - player[1]) ** 2,
    )
    actors = [(pos(*t[:2]), t[3]) for t in enemies[:12]]
    count, nearest = reachable(grid, w, h, (spawn[0], spawn[2]), end)
    print(
        json.dumps(
            dict(
                stage="E1M1",
                map_records=dict(
                    vertices=len(vertices),
                    lines=len(lines),
                    things=len(things),
                    sectors=len(sectors),
                ),
                gx=w,
                gy=h,
                open=count,
                exit_nearest=nearest,
                monsters=len(actors),
                doors=len(centers),
                spawn=spawn,
                exit=end,
                wad_sha256=wad.sha256,
            )
        )
    )
    if detail:
        grid = zones(grid, w, h, (left, top), CELL, vertices, lines, sides, sectors)
    return w, h, grid, spawn, end, actors


def diagnostic_map(out, w, h, grid, spawn, end, actors):
    markers = {(p[0], p[2]): "M" for p, _ in actors}
    markers[end] = "X"
    markers[(spawn[0], spawn[2])] = "S"

    def symbol(i, j):
        c = grid[j * PITCH + i]
        return markers.get((i, j), "." if c < 128 else "+" if c >= 192 else "#")

    rows = ["".join(symbol(i, j) for i in range(w)) for j in range(h)]
    (out / "map.txt").write_text("\n".join(rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", nargs="?", type=Path, help="DOOM1.WAD or a ZIP containing it")
    parser.add_argument("output", type=Path, help="directory for assembler inputs")
    parser.add_argument("--lab", action="store_true", help="use the standalone test range")
    parser.add_argument("--detail", action="store_true", help="build for the 32-ray renderer")
    args = parser.parse_args()
    if args.lab == (args.source is not None):
        parser.error("provide either a WAD path or --lab")
    out = args.output
    out.mkdir(exist_ok=True, parents=True)
    if args.lab:
        from range_assets import arena

        w, h, grid, positions = arena()
        spawn, end = (5, 128, 23, 128, 0), (39, 23)
        actors = [(p, 9) for p in positions]
        wad = None
    else:
        wad = Wad(args.source)
        if wad.sha256 != EXPECTED_SHA256:
            print("Warning: only shareware v1.9 DOOM1.WAD has been tested.", file=sys.stderr)
        w, h, grid, spawn, end, actors = hangar(wad, args.detail)
    diagnostic_map(out, w, h, grid, spawn, end, actors)
    if args.detail or args.lab:
        import native

        native.build(
            out,
            grid,
            w,
            h,
            spawn,
            end,
            actors,
            glyph,
            wad.patch if wad else None,
            wad.texture if wad else None,
        )
    else:
        import classic

        (out / "map.bin").write_bytes(grid)
        classic.build(out, wad, h, spawn, end, actors)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, BadZipFile, struct.error, IndexError, StopIteration) as error:
        sys.exit(f"Conversion failed: {error or 'missing map data'}")
