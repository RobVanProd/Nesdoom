"""Two-bit patterns for the sector renderer. Coordinates are NES pixels."""

from math import sin, cos, tan, pi
from PIL import Image

import art

# Each non-neutral tile votes for a palette in its 16 x 16 attribute cell.
# Indices 0 and 1 are shared. Edges can use those inks in any cell.
METAL, COPPER, DISPLAY, CARPET, ACID, LAMP, SKY = (1 << i for i in range(7))


def block(lines):
    return art.planar(Image.frombytes("L", (8, 8), bytes(int(c) for line in lines for c in line)))


def stripe(rows):
    return [c * 8 for c in rows]


class Atlas:
    def __init__(self, *, lights=False):
        # Low three bits choose a boundary pattern. A whole tile
        # can instead use a second design via bit 3 of both halves.
        bands = [
            stripe("1111"),  # ceiling or deck
            ["22222222", "22222222", "11111111", "00000000"],  # lip
            ["23333222", "32222332", "22233323", "33222222"],  # waste
            ["00111011", "00111011", "00111011", "00111011"],  # riser
            stripe("2222"),  # blue
        ]
        if lights:
            bands[1] = ["33333333", "22222222", "11111111", "00000000"]
            bands[3] = ["01111111", "02011111", "01011111", "01111111"]
        votes = [0, METAL, ACID, METAL, CARPET]
        self.bg = [bytes(16)] * 256
        self.classes = [0] * 256
        reserved = {0}
        for i, top in enumerate(bands, 1):
            for j, bottom in enumerate(bands, 1):
                code = 16 * i + j
                reserved.add(code)
                self.bg[code] = block(top + bottom)
                self.classes[code] = votes[i - 1] | votes[j - 1]
        for code, rows, vote in [
            # The high bit of either half selects a ripple phase.
            # All four variants share the same boundary code, 0x33.
            (
                0xB3,
                [
                    "22333322",
                    "23222233",
                    "22223332",
                    "23322222",
                    "22222232",
                    "33223322",
                    "22232222",
                    "33222222",
                ],
                ACID,
            ),
            (
                0xBB,
                [
                    "22233222",
                    "22322333",
                    "22222233",
                    "23332222",
                    "33222222",
                    "23322332",
                    "22223222",
                    "32222222",
                ],
                ACID,
            ),
            (
                0x3B,
                [
                    "22223322",
                    "33222232",
                    "22232222",
                    "33222222",
                    "22333322",
                    "23222233",
                    "22223332",
                    "23322222",
                ],
                ACID,
            ),
            (
                0x99,
                [
                    "11111111",
                    "11121111",
                    "11111111",
                    "11111111",
                    "11111111",
                    "11111111",
                    "11111111",
                    "11111111",
                ],
                0,
            ),
            (0xAA, ["01111110", "12222221"] + ["12333321"] * 4 + ["12222221", "00000000"], LAMP),
            (
                0xCC,
                [
                    "11111111",
                    "11111111",
                    "01110111",
                    "11111111",
                    "11111111",
                    "11111111",
                    "11011101",
                    "11111111",
                ],
                METAL,
            ),
        ]:
            self.bg[code] = block(rows)
            self.classes[code] = vote
            reserved.add(code)
        if lights:
            self.bg[0x44] = block([
                "11111111", "10111111", "12111111", "11111111",
                "11111111", "11111111", "11111111", "00000000",
            ])
            self.bg[0xCC] = block([
                "11111111", "11111111", "01110111", "00000000",
                "11111111", "11111111", "01110111", "00000000",
            ])
        self.slots = [i for i in range(256) if i not in reserved]
        self.used = {}

    def tile(self, lines, vote=0):
        shape = lines if isinstance(lines, bytes) else block(lines)
        if not any(shape[8:]):
            vote = 0
        key = shape, vote
        if key not in self.used:
            if not self.slots:
                raise ValueError("World patterns exceed the background pattern table")
            # A blank first scanline lets an upper-bank tile share
            # its index with a HUD glyph across the MMC3 split.
            idx = -1
            if shape[0] or shape[8]:
                idx = next(
                    (i for i in range(len(self.slots) - 1, -1, -1) if self.slots[i] < 144), -1
                )
            slot = self.slots.pop(idx)
            self.bg[slot] = shape
            self.classes[slot] = vote
            self.used[key] = slot
        return self.used[key]

    def palettes(self, b):
        # A nibble is enough to collect every priority level. OR the
        # left and right votes together, then resolve two cells per load.
        def packed(votes):
            return (
                int(bool(votes & COPPER))
                | 2 * bool(votes & (DISPLAY | CARPET | SKY))
                | 4 * bool(votes & ACID)
                | 8 * bool(votes & LAMP)
            )

        def choose(votes):
            if votes & 8:
                return 0
            if votes & 4:
                return 3
            if votes & 2:
                return 2
            return votes & 1

        masks = [packed(v) for v in self.classes]
        colors = [choose(v) | (choose(v >> 4) << 2) for v in range(256)]
        b.add(13, 0x000, masks, "voteLeft")
        b.add(13, 0x100, [v << 4 for v in masks], "voteRight")
        b.add(13, 0x200, colors, "pairTop")
        b.add(13, 0x300, [v << 4 for v in colors], "pairBottom")


def patterns(a):
    """Reusable wall parts. Eight positions across a repeating panel."""

    def tile(rows, color=COPPER):
        return a.tile(rows, color)

    def rail(rows, color=COPPER):
        return tile(stripe(rows), color)

    def ends(west, body, east):
        return [west] + [body] * 6 + [east]

    def flat(t):
        return [t] * 8

    def bevel(rows, color=COPPER, l="03", r="20"):
        return ends(
            tile([l + z[2:] for z in rows], color),
            tile(rows, color),
            tile([z[:6] + r for z in rows], color),
        )

    # STAR panels. Keep the deep louvers between two brighter ribs.
    # In the lower half the upper and side edges catch light.
    amber = ["22222222"] * 8
    solid = bevel(amber, l="03")
    vent = flat(
        tile(
            [
                "00000000",
                "22222222",
                "22232222",
                "00000000",
                "22222222",
                "22222223",
                "00000000",
                "00000000",
            ]
        )
    )
    vent[0] = tile(["03222000"] * 8)
    vent[7] = tile(["00022230"] * 8)
    vent[1] = tile(
        [
            "00000000",
            "02222222",
            "02232222",
            "00000000",
            "02222222",
            "02222223",
            "00000000",
            "00000000",
        ]
    )
    vent[6] = tile(
        [
            "00000000",
            "22222220",
            "22232220",
            "00000000",
            "22222220",
            "22222220",
            "00000000",
            "00000000",
        ]
    )
    lintel = bevel(
        [
            "00000000",
            "22322222",
            "22222222",
            "22222222",
            "22222222",
            "22222222",
            "22222222",
            "22222222",
        ],
        l="02",
    )
    rail_joint = flat(
        tile(
            [
                "00000000",
                "20202020",
                "02020202",
                "20232020",
                "02020202",
                "00000000",
                "00000000",
                "22222222",
            ]
        )
    )
    rail_joint[0] = tile(
        [
            "00000000",
            "22222222",
            "20000002",
            "20233202",
            "20222202",
            "20000002",
            "22222222",
            "00000000",
        ]
    )
    riveted = tile(
        [
            "02222222",
            "02222222",
            "02222202",
            "02222232",
            "02222222",
            "02222222",
            "02222222",
            "02222222",
        ]
    )
    plate = solid.copy()
    plate[0] = riveted
    plate[1] = tile(["22203222"] * 8)
    plate[6] = tile(["22202222"] * 8)
    groove = bevel(amber[:2] + ["00000000", "33333333"] + amber[4:], l="02")
    groove[1] = tile(["22222222", "22222222", "22200000", "22233333"] + ["22203222"] * 4)
    groove[6] = tile(["22222222", "22222222", "00002222", "33322222"] + ["22202222"] * 4)
    recess = bevel(
        [
            "22222222",
            "22222222",
            "22222222",
            "22222222",
            "22222222",
            "00000000",
            "22222222",
            "22222222",
        ],
        l="02",
    )
    foot = flat(
        tile(
            [
                "22222222",
                "00000000",
                "22222222",
                "02020202",
                "20202020",
                "02020202",
                "20002000",
                "00000000",
            ]
        )
    )
    foot[0] = tile(
        [
            "02222222",
            "02222222",
            "02202222",
            "02232222",
            "02222222",
            "02222222",
            "02222222",
            "00000000",
        ]
    )
    shade = bevel(
        [
            "02222222",
            "22222222",
            "22220222",
            "22222222",
            "22022222",
            "22222222",
            "22222202",
            "22222222",
        ],
        l="02",
    )
    rib = flat(rail("00022223"))
    brace = bevel(stripe("33000000"))
    slat = flat(
        tile(
            [
                "22222222",
                "22222222",
                "22222222",
                "22022022",
                "02002002",
                "00000000",
                "00000000",
                "22222222",
            ]
        )
    )
    slat[0] = vent[0]
    slat[-1] = vent[-1]
    wall = [lintel, vent, solid, rail_joint, groove, foot, plate, solid, recess, shade, slat]

    # Fixed directional shading on the metal cladding. Holes affect
    # only pigment 2, keeping the highlights legible on both faces.
    def shadow(i):
        t = a.bg[i]
        shape = t[:8] + bytes(
            hi & (lo | mask) for lo, hi, mask in zip(t, t[8:], [0x77, 0xFF, 0xDD, 0xFF] * 2)
        )
        return a.tile(shape, COPPER)

    bulkhead = [
        [shadow(i) for i in row] if j in (0, 2, 4, 6, 8, 10) else row for j, row in enumerate(wall)
    ]
    # At a distance, preserve the rib above the recessed panel.
    # Repeating the full grille on every strip makes a dense moire.
    far = bevel(
        [
            "00000000",
            "22222222",
            "22222222",
            "00000000",
            "22222222",
            "22222222",
            "00000000",
            "22222222",
        ],
        l="02",
        r="20",
    )
    inset = bevel(
        [
            "00000000",
            "22222222",
            "23333333",
            "22222222",
            "22222222",
            "22222222",
            "22222222",
            "00000000",
        ],
        l="02",
        r="20",
    )
    dusk = ends(
        tile(["02222222"] * 6 + ["00000000", "02020202"]),
        tile(
            [
                "00000000",
                "22222222",
                "20000000",
                "22222222",
                "22222222",
                "22022202",
                "00000000",
                "20202020",
            ]
        ),
        tile(["22222220"] * 6 + ["00000000", "02020202"]),
    )
    wall.extend([far, inset, dusk])
    bulkhead.extend([far, inset, dusk])
    joint = rail_joint

    # CRT modules. Traces meet on scanlines 3 and 4 of every tile:
    # a shrunk, repeated or skipped strip cannot break the waveform.
    casing = ends(tile(["02111111"] * 8, METAL), tile(["11111111"] * 8), tile(["11111100"] * 8))
    glass = ends(
        tile(["01002222"] * 8, DISPLAY),
        tile(
            [
                "22222222",
                "22222222",
                "22022222",
                "22222222",
                "22222222",
                "22222222",
                "22222202",
                "22222222",
            ],
            DISPLAY,
        ),
        tile(["22220010"] * 8, DISPLAY),
    )

    def screen(*body):
        assert len(body) == 6
        return [glass[0], *body, glass[-1]]

    baseline = rail("22233222", DISPLAY)

    def pulse(rows):
        return tile(
            ["".join("3" if v <= y <= v + 1 else "2" for v in rows) for y in range(8)], DISPLAY
        )

    peak = pulse((3, 3, 2, 1, 0, 1, 2, 3))
    dip = pulse((3, 4, 5, 6, 5, 4, 3, 3))
    trace = screen(baseline, dip, baseline, peak, dip, baseline)
    tick = tile(
        [
            "00000000",
            "22222222",
            "22332332",
            "22332332",
            "22332332",
            "22222222",
            "22222222",
            "22222222",
        ],
        DISPLAY,
    )
    scope = screen(*[tick] * 6)
    meter = tile(
        [
            "22222222",
            "23322222",
            "23322222",
            "23322332",
            "23322332",
            "23322332",
            "23322332",
            "22222222",
        ],
        DISPLAY,
    )
    low = tile(
        [
            "22222222",
            "22222222",
            "22222332",
            "22222332",
            "23322332",
            "23322332",
            "23322332",
            "22222222",
        ],
        DISPLAY,
    )
    bars = screen(meter, low, low, meter, low, meter)
    rack = bevel(
        [
            "00000000",
            "00111100",
            "03201101",
            "03201101",
            "03201101",
            "03201101",
            "00000000",
            "11111111",
        ],
        METAL,
        "01",
        "10",
    )
    trim = flat(rail("11112000", METAL))
    glow = bevel(
        [
            "22222222",
            "00000000",
            "00000000",
            "00000000",
            "11111111",
            "11011011",
            "11111111",
            "11111111",
        ],
        METAL,
        "01",
        "10",
    )
    # Near the displays, two stacked rows provide a taller signal.
    crest = pulse((6, 5, 4, 3, 2, 1, 0, 0))
    trail = pulse((0, 0, 1, 2, 3, 4, 5, 6))
    trough = pulse((0, 0, 0, 1, 2, 3, 4, 5))
    returning = pulse((5, 4, 3, 2, 1, 0, 0, 0))
    blank = glass[1]
    high = screen(blank, blank, crest, trail, blank, blank)
    low_signal = screen(trough, returning, blank, blank, trough, returning)
    monitor = [trim, scope, glass, trace, bars, rack, casing, glow, high, low_signal]
    # Sliding steel door. The bottom stripe is tied to its moving edge.
    hazard = flat(
        tile(["".join("3" if (x + y) % 8 < 4 else "0" for x in range(8)) for y in range(8)])
    )
    metal = bevel(["22222222"] * 8, METAL, "01", "10")
    metal[1] = tile(["22322222"] * 8, METAL)
    metal[6] = tile(["22222212"] * 8, METAL)
    seam = flat(rail("01120000", METAL))
    panels = bevel(stripe("00022211"), METAL, "01", "10")
    plate = bevel(
        [
            "00000000",
            "11111111",
            "11111111",
            "00333300",
            "00333300",
            "11111111",
            "11111111",
            "00000000",
        ],
        METAL,
        "01",
        "10",
    )
    door = [panels, metal, metal, plate, metal, hazard, metal, seam]
    column = ends(
        tile(["01222222"] * 8, METAL), tile(["22222222"] * 8, METAL), tile(["22222110"] * 8, METAL)
    )
    column[2] = tile(["22222323", "22222232"] * 4, METAL)
    column[3] = tile(["33333333"] * 8, METAL)
    column[4] = tile(["32322222", "23232222"] * 4, METAL)
    column[6] = tile(["21221222", "12212212"] * 4, METAL)
    belt = flat(rail("22200132", METAL))
    pillar = [trim, column, column, belt, column, seam, column, column]
    button = flat(
        tile(
            [
                "00000000",
                "01111110",
                "01222210",
                "01333310",
                "01333310",
                "01222210",
                "01111110",
                "00000000",
            ]
        )
    )
    switch = [rib, solid, joint, button, brace, foot, solid, groove]
    tube = flat(tile(["01233210"] * 8, LAMP))
    lights = [trim, tube, tube, tube, tube, seam, tube, tube]
    tracks = flat(tile(["01121000"] * 8, METAL))
    return [wall, bulkhead, monitor, door, pillar, switch, lights, [tracks] * 8]


def install(a, g, b):
    g.panels = patterns(a)
    b.constants["HAZARD"] = g.panels[3][5][0]
    b.constants["SILL"] = a.tile(stripe("01111110"))
    print("wall patterns", len(a.used), "remaining", len(a.slots))
    # A compact panorama only needs entries for exposed sky, never
    # the border tiles shared with the edges of walls.
    src, lut = [bytes(16)] * (206 - 18), {}
    art.sky(src, lut, g.wad.texture)
    sky = [a.tile(t, SKY) for t in src[-18:]]
    assert 0x11 not in sky  # Only ceiling and half-tile fills can expose CEILING.
    b.add(
        31,
        0x1C00,
        [
            sky[lut["sky" + str(min(7, max(0, row - 14)))][x] - 188]
            for x in range(32)
            for row in range(32)
        ],
    )
    from portals.grid import grid

    ceiling(a, b)
    grid(a, b, CARPET)
    b.rims = {"topRim": rim(a, True), "bottomRim": rim(a, False)}
    print("after rims", len(a.slots), "patterns left")
    if b.lights:
        from portals.worklights import gradients

        gradients(a, b)
    a.palettes(b)


def profiles(b, g):
    # For a wall at perpendicular distance D and a ray separated
    # from its normal by beta, U = dot(eye, tangent) + D*tan(beta).
    # A full 64-unit repeat is 256 here. Round the grazing endpoint
    # inward by half a bearing step to avoid an infinite sample.
    phase = [
        round(16 * 2 ** (q / 10) * tan(max(i, -63.5) * pi / 128))
        for q in range(16, 80)
        for i in range(-64, 64)
    ]
    b.add(58, 0, phase)
    periods = [min(86, round(128 * 5 * 1.28 / 2 ** ((32 + scale * 4) / 10))) for scale in range(16)]
    # Profile storage need only cover one complete repeat plus the
    # 25-row viewport plus 20 positions of tilt. The two scales with
    # a two-tile period share exactly the same data. Keep all 16 indices.
    offsets = {}
    used = 0
    for n in dict.fromkeys(periods):
        offsets[n] = used
        used += n + 44
    assert used == 1018
    base = [offsets[n] for n in periods]
    phases = [k + round(dz * n / 16) % n for dz in range(16) for k, n in zip(base, periods)]
    b.phase = [i & 255 for i in phases]
    b.phase_hi = [0x80 + i // 256 for i in phases]

    def sample(family, height, row):
        if family in (0, 1, 8, 9):
            if row > 28:
                return 13
            if row > 19:
                return 11 if height % 64 >= 32 else 12
            if family >= 8:
                height /= 2
                row /= 2
            h = height % 64
            if h < row:
                return 5
            if abs(h - 32) < row / 2:
                return 3
            if abs(h - 59) < row / 2:
                return 0
            if abs(h - 22) < row / 2:
                return 4
            if abs(h - 8) < row / 2:
                return 8
            if 38 - min(6, row / 2) < h < 56 + min(5, row / 2):
                return 10 if row <= 4 else 1
            if 8 < h < 22:
                return 6
            return 2
        if family in (2, 10) and row <= (15 if family == 2 else 7.5):
            center = 64 if family == 2 else 32
            if 0 <= height - center < row:
                return 8
            if 0 < center - height <= row:
                return 9
        if family == 10:
            # COMPUTE2 in Hangar is exactly 56 units high. Never sample
            # features outside the room. Keep the signal in the middle.
            if height > 60:
                return 6
            for anchor, band in [(32, 3), (16, 4), (47, 1), (5, 5), (54, 0)]:
                if abs(height - anchor) <= row / 2:
                    return band
            return 2 if 10 < height < 52 else 6
        if family == 2:
            for anchor, band in [(64, 3), (36, 4), (88, 1), (16, 5), (100, 0), (26, 7)]:
                if abs(height - anchor) <= row / 2:
                    return band
            return 2 if 26 < height < 100 else 6
        if family in (3, 5):
            if height < row or height <= 0:
                return 4 if family == 3 else 5
            if height > 72 - row:
                return 0
            if abs(height - 40) <= row / 2:
                return 3
            return 1 if height > 40 else 4
        for anchor, band in [(0, 5), (72, 3), (112, 0), (32, 4)]:
            if abs((height - anchor + 64) % 128 - 64) < row / 2:
                return band
        if 72 < height < 112:
            return 1
        if 32 < height < 72:
            return 2
        if height > 112:
            return 7
        return 6

    for family, panels in enumerate(g.panels + g.panels[:3]):
        for u in range(8):
            dest = []
            for n in offsets:
                row = 128 / n
                for i in range(n + 44):
                    h = 40 - (i - 21.5) * row
                    band = sample(family, h % 128, row)
                    dest.append(panels[band][u])
            assert len(dest) == used
            assert 0x11 not in dest
            bank = (14, 15, 16, 17, 18, 19, 20, 21, 56, 57, 59)[family]
            b.add(bank, 1024 * u, dest)


def ceiling(a, b):
    # Rotate the offsets to the nearest light and the lattice basis
    # independently. One table per heading within a quarter turn. 32
    # units represent a lighting bay. We only visit potential centers.
    center_rows = []
    for j in range(64):
        ang = (j - 32) * pi / 128
        c, s = cos(ang), sin(ang)
        offsets = [round(t * u) for t in (c, s) for u in range(-16, 16)]
        centers = []
        for x in range(6):
            for y in range(-5, 6):
                z, u = round(32 * (c * x + s * y)), round(32 * (c * y - s * x))
                if -15 <= z <= 110 and abs(u) <= min(106, z + 34):
                    centers.append((z, u))
        assert len(centers) <= 22
        # The bias keeps the rotated near and far limits unsigned
        # even at the largest possible camera offset (23).
        centers.sort()
        b.add(22, j * 64, offsets)
        center_rows.append(centers)
    # Transpose the candidates. All 64 headings for light N occupy
    # one pair of arrays, addressed by the same X as the next light.
    packed_centers = []
    for k in range(22):
        packed_centers.extend(row[k][0] + 32 if k < len(row) else 255 for row in center_rows)
        packed_centers.extend(row[k][1] if k < len(row) else 0 for row in center_rows)
    b.add(23, 0, packed_centers, "lampCenters")
    # A lamp of height p half-tiles has top row horizon-(p+h)//2.
    # Test the bottom edge once per light grid. The projected height
    # falls monotonically with depth, so no nearer lamp can be visible.
    # Pattern width, height and lit scanlines, in order of projected size.
    sizes = [(1, 1, 2), (2, 1, 3), (3, 1, 6), (4, 2, 10), (5, 2, 14), (6, 3, 19), (8, 4, 26)]

    def lamp_size(p):
        return sizes[sum(p >= k for k in (5, 8, 12, 15, 19, 25))]

    clearances = [
        1,
        3,
        5,
        8,
        11,
        13,
        15,
        9,
        11,
        12,
        13,
        15,
        8,
        9,
        9,
        10,
        11,
        11,
        12,
        13,
        13,
        14,
        15,
        15,
    ]
    heights = sorted(set(clearances[1:]))
    assert len(heights) == 10
    elevation = [[min(63, round(40 * h / max(z, 1))) for z in range(88)] for h in heights]
    near, far = [], []
    for row in elevation:
        for horizon in range(2, 23):
            near.append(
                next((d for d in range(5, 88) if row[d] < 2 * horizon + lamp_size(row[d])[1]), 88)
            )

        for delta in range(22):
            far.append(
                next(
                    (
                        d
                        for d in range(5, 88)
                        if row[d] < 2 or row[d] + lamp_size(row[d])[1] < 2 * (delta + 1)
                    ),
                    88,
                )
            )

    # Unsigned side distance by depth, then ceiling clearance by depth.
    # Outputs are half tiles, projected at the renderer's 160-pixel focus.
    side = []
    width = [min(78, d) for d in range(88)]
    pointers = []
    for d in range(88):
        pointers.append(0xA000 + len(packed_centers) + len(side))
        if d >= 5:
            side.extend(round(40 * u / d) for u in range(width[d]))
    assert max(side) < 40
    b.put(23, "projectedSide", side)
    b.put(23, "projectedHeight", [p for row in elevation for p in row])
    b.put(23, "sideWidth", width)
    b.put(23, "sideLo", pointers)
    b.put(23, "sideHi", [x >> 8 for x in pointers])

    def lamp(w, h, bright):
        if b.lights:
            from portals.worklights import diffuser

            return diffuser(a, LAMP, w, h)
        # A black metal rim and a one-pixel cool band at the diffuser edge.
        im = art.raster(w * 8, h * 8, 1)
        for y in range(bright + 2):
            row = (8 * h - bright - 2) // 2 + y
            margin = 1 + round(y * (h - 1) * 2.5 / (bright + 1))
            for x in range(margin, w * 8 - margin):
                v = min(y, bright + 1 - y, x - margin, w * 8 - margin - 1 - x)
                color = 0 if v == 0 else 2 if v == 1 and bright >= 4 else 3
                im.putpixel((x, row), color)
        return [
            a.tile(art.planar(im.crop((x, y, x + 8, y + 8))), LAMP)
            for x in range(0, 8 * w, 8)
            for y in range(0, 8 * h, 8)
        ]

    data = []
    start = []
    for width, height, lit in sizes:
        start.append(len(data))
        data += lamp(width, height, lit)
    assert len(data) <= 256
    # The projection bank also holds strip addresses and patterns.
    # Keep it mapped while iterating the depth-sorted candidates.
    b.put(23, "fixtureTop", [(p + lamp_size(p)[1]) // 2 for p in range(64)])
    b.put(23, "fixtureWidth", [lamp_size(p)[0] for p in range(64)])
    b.put(23, "lampStart", [start[sizes.index(lamp_size(p))] for p in range(64)])
    b.put(23, "lampStrips", data)

    # The 64-byte rotation records use the lower half of bank 22.
    # Map this even-numbered bank at $A000 with the other lamp data.
    def rotation_data(label, values, align=1):
        b.put(22, label, values, align)
        b.constants[label] += 0x2000

    for octave, offsets in enumerate(((0, 19), (16, 5), (24, 3))):
        n = str(octave)
        rotation_data("bayHigh" + n, [(v * (8 >> octave)) % 24 for v in range(256)], 256)
        rotation_data("bayLow" + n, [v >> (5 + octave) for v in range(256)], 256)
        for axis, origin in zip("XY", offsets):
            rotation_data(
                "bay" + axis + n, [(origin - (4 * v + 1) // 3 + 16) & 31 for v in range(24)]
            )
    rotation_data("nearLight", near)
    rotation_data("farLight", far)
    rotation_data("lightHeight", [0] + [heights.index(h) for h in clearances[1:]])
    rotation_data("offsetPage", [0xA0 + j // 4 for j in range(64)])
    rotation_data("offsetByte", [j * 64 for j in range(64)])
    rotation_data("negOffset", [(-j) & 31 for j in range(32)])
    if b.lights:
        # 32 light units span 96, 192 or 384 map units. Use the
        # normal 40-unit walking eye to bound the candidate search.
        # The final height calculation uses the live eye and floor.
        rotation_data("poolPitch", [21 * ((h >= 7) + (h >= 12)) for h in range(24)])
        rotation_data(
            "lightDistance",
            [
                max(5, min(88, round(20 * 40 / (3 * scale * (26 - horizon)))))
                for scale in (1, 2, 4)
                for horizon in range(2, 23)
            ],
        )
    # The caller keeps these address tables in its own code bank.
    elevation_rows = [b.constants["projectedHeight"] + 88 * i for i in range(len(heights))]
    b.lamps = {
        "farRow": [22 * i for i in range(len(heights))],
        "nearRow": [21 * i for i in range(len(heights))],
        "elevLo": [v & 255 for v in elevation_rows],
        "elevHi": [v >> 8 for v in elevation_rows],
    }
    print("after ceiling", len(a.slots), "patterns left")


def rim(atlas, upper):
    """A four-pixel change in a contour can use all eight columns of a tile."""
    output = []
    for reverse in range(2):
        for odd in range(2):
            for flat in range(2):
                edge = 4 if odd else 0 if upper else 8
                rows = []
                for y in range(8):
                    row = ""
                    for x in range(8):
                        k = x if reverse else 7 - x
                        extra = 0 if flat else (k + 1) // 2
                        offset = (y - edge if upper else edge - 1 - y) - extra
                        if offset < 0:
                            color = 1
                        elif offset == 0:
                            color = 0
                        elif offset < 3:
                            color = 2 if (x + y) % 2 == 0 else 0
                        else:
                            color = 2
                        row += str(color)
                    rows.append(row)
                output.append(atlas.tile(rows, COPPER))
    return output
