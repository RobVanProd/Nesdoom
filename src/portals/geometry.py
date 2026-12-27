"""Split E1M1 along internal portals, keeping the coordinates of each linedef.

This is an offline converter. The cartridge selects edges and projects them
from the player's current position at run time.
"""

from collections import Counter
from dataclasses import dataclass

import shapely
from shapely.geometry import LineString
from shapely.ops import polygonize

from wad import Wad

UNIT = 8


def area(vs):
    return sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(vs, vs[1:] + vs[:1]))


def edges(vertices):
    return zip(vertices, vertices[1:] + vertices[:1])


def turn(a, b, c):
    return (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])


def convex(vertices):
    return all(
        turn(a, b, c) >= 0
        for a, b, c in zip(vertices[-1:] + vertices[:-1], vertices, vertices[1:] + vertices[:1])
    )


def merge(a, b):
    """Remove internal triangulation edges. Keep T junctions as portals."""
    outline = set(edges(a)) | set(edges(b))
    links = {p: q for p, q in outline if (q, p) not in outline}
    if not links:
        return None
    v = min(links)
    result = [v]
    while links[result[-1]] != v:
        result.append(links[result[-1]])
        if len(result) > len(links):
            return None
    if len(result) != len(links) or not convex(result):
        return None
    return result


def subdivide(poly):
    triangles = shapely.constrained_delaunay_triangles(poly)
    pieces = []
    for triangle in triangles.geoms:
        points = [(int(x), int(y)) for x, y in list(triangle.exterior.coords)[:-1]]
        if area(points) < 0:
            points.reverse()
        pieces.append(points)
    while True:
        # Long internal diagonals first. The final polygons have a single
        # clockwise cycle in screen coordinates (positive Y points south).
        byedge = {edge: i for i, p in enumerate(pieces) for edge in edges(p)}
        candidates = sorted(
            (-((a[0] - b[0]) ** 2) - (a[1] - b[1]) ** 2, a, b, i, byedge[b, a])
            for (a, b), i in byedge.items()
            if a < b and (b, a) in byedge
        )
        for _, a, b, i, j in candidates:
            combined = merge(pieces[i], pieces[j])
            if combined is not None:
                pieces[i] = combined
                pieces.pop(j)
                break
        else:
            break
    assert sum(area(p) for p in pieces) == 2 * poly.area
    return sorted(pieces)


@dataclass
class Cell:
    sector: int
    vertices: list


class Geometry:
    def __init__(self, wad):
        self.wad = wad
        coords = wad.records("VERTEXES", "<hh")
        self.lines = wad.records("LINEDEFS", "<7H")
        self.sides = wad.records("SIDEDEFS", "<hh8s8s8sH")
        self.sectors = wad.records("SECTORS", "<hh8s8shhh")
        self.things = wad.records("THINGS", "<5h")
        self.left = min(x for x, y in coords)
        self.top = max(y for x, y in coords)

        def point(n):
            x, y = coords[n]
            assert (x - self.left) % UNIT == (self.top - y) % UNIT == 0
            return (x - self.left) // UNIT, (self.top - y) // UNIT

        boundaries = [{} for _ in self.sectors]
        self.source = {}
        for i, (v, u, flags, special, tag, r, l) in enumerate(self.lines):
            a, b = point(v), point(u)
            right = self.sides[r][5]
            left = self.sides[l][5] if l != 65535 else None
            if left == right:
                continue
            self.source[a, b] = i, r
            boundaries[right][a, b] = i
            if left is not None:
                self.source[b, a] = i, l
                boundaries[left][b, a] = i
        self.cells = []
        for sid, segments in enumerate(boundaries):
            loops = list(polygonize([LineString(edge) for edge in segments]))
            pieces = []
            for shape in loops:
                # Holes in a sector can belong to another. Only keep
                # cycles which lie on the original sidedef's inside.
                x, y = shape.representative_point().coords[0]
                if (
                    not sum(
                        (a[1] > y) != (b[1] > y)
                        and x < a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1])
                        for a, b in segments
                    )
                    % 2
                ):
                    continue
                pieces.extend(subdivide(shape))
            assert pieces, sid
            self.cells.extend(Cell(sid, p) for p in sorted(pieces))
        self.halfedges = {}
        for i, c in enumerate(self.cells):
            for j, e in enumerate(edges(c.vertices)):
                assert e not in self.halfedges
                self.halfedges[e] = i, j
        assert set(self.source).issubset(self.halfedges)
        for a, b in self.halfedges:
            assert (b, a) in self.halfedges or (a, b) in self.source
        self.points = sorted(set(a for a, b in self.halfedges))
        self.index = {v: i for i, v in enumerate(self.points)}
        self.spawn = next(t for t in self.things if t[3] == 1)

    def at(self, x, y):
        for i, c in enumerate(self.cells):
            if all(turn(a, b, (x, y)) >= 0 for a, b in edges(c.vertices)):
                return i
        return None

    def pos(self, x, y):
        return (x - self.left) / UNIT, (self.top - y) / UNIT

    def info(self):
        print(
            "cells",
            len(self.cells),
            "vertices",
            len(self.points),
            "edges",
            len(self.halfedges),
            "edge counts",
            Counter(len(c.vertices) for c in self.cells),
        )
        position = self.pos(*self.spawn[:2])
        start = self.at(*position)
        print("spawn", position, "cell", start, self.cells[start])
        print(
            len(self.source),
            "directed physical edges",
            len(self.halfedges) - len(self.source),
            "directed internal edges",
        )


if __name__ == "__main__":
    import sys
    from pathlib import Path

    Geometry(Wad(Path(sys.argv[1]))).info()
