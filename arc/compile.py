"""Arc Fault cartridge data compiler. No view images, coordinates of a player or scripted paths."""

import sys
from math import cos, sin, tan, atan, log2, hypot, pi
from pathlib import Path
from art import graphics, DASH_DIGITS
import grid
import panels
import height

F = 18.0
D_MIN = 6.0
A = pi / 128
RAYS = [round(atan((i - 15.5) / F) / A) for i in range(32)]
DEPTH = [D_MIN * 2 ** (q / 6) for q in range(32)]
assert len(set(RAYS)) == 32


def emit(f, label, values, align=False):
    if align:
        f.write(" .align 256\n")
    f.write(label + ":\n")
    for i in range(0, len(values), 16):
        f.write(
            " .byte " + ",".join("$%02x" % (x & 255) for x in values[i : i + 16]) + "\n"
        )


def clip(x, low=0, high=255):
    return max(low, min(high, round(x)))


def wall_runs():
    """Reachable strip rows, packed into three pages per horizontal sample.

    Include all pitch, floor-height and lift combinations, even when
    a riser obscures part of the wall. Never cross a 6502 page.
    """
    start = 0
    for q, d in enumerate(DEPTH):
        rows = set()
        for z in (0, 4, 8, 12):
            bias = clip(z * F / d, 0, 21)
            for mid in range(9, 16):
                top = max(0, mid - clip((18 - z) * F / d, 0, 16))
                bottom = min(25, mid + clip((14 + z) * F / d, 1, 16))
                offset = max(0, 32 - mid - bias)
                rows.update(range(offset + top, offset + bottom))
        lo, hi = min(rows), max(rows)
        addr = max(start - lo, start // 256 * 256)
        if addr // 256 != (addr + hi) // 256:
            addr = (addr // 256 + 1) * 256
        start = addr + hi + 1
        assert start <= 1024
        yield addr, lo, hi


def lift_depth(y, v):
    return clip(6 * log2(abs(23.5 - y) * 46 / (v + 0.25) / D_MIN), 0, 31)


def rise_bounds():
    """Choose one covered deck interval per origin. Optimize over all
    ray headings using the same projected stairs and lift as the game.
    Only skip rows covered at every speed in the chosen interval."""
    speeds = height.speed(RAYS)
    weights = [speeds.count(v) for v in range(64)]
    limits = [
        next((q for q, d in enumerate(DEPTH) if clip(18 * F / d) < n), 32)
        for n in range(2, 9)
    ]
    # At depth 13 and beyond a three-level ascent leaves exactly
    # one wall row below the horizon. Skip only inside the deck-only
    # prefix, before the first required roof sample.
    assert all(clip(2 * F / d, 1, 16) == 1 for d in DEPTH[13 : max(limits)])
    for lift in (False, True):
        for y in range(96):
            projected = []
            for v in range(64):
                if lift:
                    d = DEPTH[lift_depth(y, v)]
                    begin = clip(2 * F / d, 1, 16)
                    end = clip(14 * F / d, 1, 16)
                    projected.append(tuple(begin <= j < end for j in range(16)))
                else:
                    projected.append(height.profile(False, height.offsets(y, v)))
            best = (0, 64, 64, 0, 0, 0)
            for end in range(2, 9):
                for start in (1, 2):
                    if end - start < 1:
                        continue
                    low = total = 0
                    for v in range(65):
                        if v < 64 and all(projected[v][start : end + 1]):
                            total += weights[v]
                            continue
                        score = (end - start + 1) * total
                        if score > best[0]:
                            best = (score, low, v, limits[end - 2], end, start - 1)
                        low, total = v + 1, 0
            _, lo, hi, limit, end, extra = best
            assert all(all(projected[v][1 + extra : end + 1]) for v in range(lo, hi))
            yield lo, hi, limit, end, extra


def descent_limits():
    """Minimum normal speed for a descending edge to start below the
    hidden floor rows. Enumerate every stair origin and lift edge, so
    both ramp orientations share the same conservative test."""
    limits = []
    for count in (1, 2, 3):
        first = []
        for v in range(64):
            cells = (
                height.profile(True, height.offsets(y + 96, v)[:count])
                for y in range(32)
                if height.steps(y) >= count
            )
            lips = [j for profile in cells for j, t in enumerate(profile) if t]
            lifts = [clip(14 * F / DEPTH[lift_depth(y, v)], 1, 16) for y in range(24)]
            first.append(min(lips + lifts))
        for d in DEPTH:
            depth = clip((14 + 4 * count) * F / d, 1, 13)
            limits.append(
                1 + max((v for v, y in enumerate(first) if y < depth), default=-1)
            )
    return limits


def build(dest):
    out = bytearray(56 * 8192)

    def chunk(idx, slot, data):
        i = idx * 8192 + slot
        out[i : i + len(data)] = bytes(data)

    runs = list(wall_runs())
    for theme in range(8):
        for u in range(16):
            for d, (base, lo, hi) in zip(DEPTH, runs):
                ray = [
                    panels.sample(theme, u, 18 + (y - 31.5) * d / F, d / F)
                    for y in range(lo, hi + 1)
                ]
                chunk(2 * theme + u // 8, (u % 8) * 1024 + base + lo, ray)
    # Each sample leaves one whole page unused. Pack the boundary
    # between end-wall and side-wall hits into that space. Its value is
    # the first ray angle (0..64) whose rounded tangent exits the bay.
    # This uses the same arithmetic and rounding as the tangent table.
    assert all(base + hi < 768 for base, _, hi in runs)
    for distance in range(241):
        spans = [clip(distance * tan(a * A)) for a in range(64)] + [256]
        assert spans == sorted(spans)
        bounds = [next(a for a, v in enumerate(spans) if v > gap) for gap in range(96)]
        chunk(
            distance // 16,
            1024 * ((distance // 2) % 8) + 768 + 128 * (distance % 2),
            bounds,
        )
    for qa, phase, buf in grid.tables():
        chunk(24 + qa // 2, 4096 * (qa % 2) + 512 * phase, buf)
    # Canonical absolute tangent for a vertical (or transposed horizontal) face.
    for a in range(64):
        chunk(16 + a // 32, (a % 32) * 256, [clip(d * tan(a * A)) for d in range(256)])
    # Q=32 single-plane offsets, used for screen y and sprite positions.
    for z in range(-32, 32):
        chunk(18, (z + 32) * 32, [clip(z * F / d, -100, 100) & 255 for d in DEPTH])
    # Inverse depth bin of a single elevator edge for the selected ray.
    for y in range(96):
        chunk(18, 2048 + 64 * y, [lift_depth(y, v) for v in range(64)])
    for y in range(128):
        # Relative y coordinate and looped 96-unit sheet.
        chunk(
            19, y * 64, [clip(atan(y / max(0.4, x * 2 + 0.5)) / A) for x in range(64)]
        )
    for i, rows in enumerate(height.emit_profiles(dest)):
        chunk(20 + i, 0, rows)
    chunk(23, 0, height.speed(RAYS))
    assert len(out) == 56 * 8192
    import radiance, vault

    radiance.emit_masks(dest, emit)
    vault.tables(dest, emit)
    tex, dash, title, zero = graphics()
    (dest / "tiles.chr").write_bytes(tex)
    (dest / "tables.bin").write_bytes(out)
    with (dest / "map.inc").open("w") as f:
        f.write(f"ZEROCHAR={zero}\n")
    from score import compose

    with (dest / "music.inc").open("w") as f:
        compose(f, emit)
    with (dest / "status.inc").open("w") as f:
        for char, n in zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-:+/", range(128, 168)):
            f.write(f".charmap {ord(char)},{n}\n")
        f.write(".charmap 32,0\n")
    with (dest / "actor.inc").open("w") as f:
        emit(f, "arctanLo", [64 * y for y in range(96)])
        emit(f, "arctanHi", [128 + (y >> 2) for y in range(96)])
        emit(
            f,
            "screenFoot",
            [clip(128 + tan(a * A) * 144, 14, 241) for a in range(-31, 32)],
        )
        emit(
            f,
            "yMove",
            [
                clip(144 * 4 * z / max(28, d * 4), -58, 58)
                for z in range(-3, 4)
                for d in range(36)
            ],
        )
        emit(f, "heightBase", [36 * i for i in range(7)])
        from instruments import TOP

        f.write(".ifdef INSTRUMENTS\n")
        emit(f, "digitA", [TOP + i // 10 for i in range(100)])
        emit(f, "digitB", [TOP + i % 10 for i in range(100)])
        f.write(".else\n")
        emit(f, "digitA", [DASH_DIGITS[i // 10] for i in range(100)])
        emit(f, "digitB", [DASH_DIGITS[i % 10] for i in range(100)])
        f.write(".endif\n")
        emit(f, "bobStep", [round(sin(i * pi / 8) * 3) for i in range(16)])
    with (dest / "fixed.inc").open("w") as f:
        f.write('.ifdef VAULT\n.include "heights.inc"\n.else\n')
        grid.emit_lut(f, emit)
        # A wall covers the roof and floor to different heights. The
        # dispatch emits only the visible side until both are in view.
        # The descent limit below detects any lip that can shorten a wall.
        entries = []
        for z in (0, 4, 8, 12):
            for rear in (12, 8, 4, 0):
                for d in DEPTH:
                    roof = min(12, clip((18 - z) * F / d))
                    floor = max(0, min(12, clip((14 + z - rear) * F / d) - 1))
                    assert 1 <= roof <= 12
                    if roof > floor:
                        entries.append(f"(deck{roof}+deckSize*{floor})")
                    elif roof < floor:
                        # grid.inc omits unused leading samples from
                        # its roof-only prefixes to fit the fixed bank.
                        skip = 1 + (floor >= 6) + (floor >= 10)
                        assert roof >= skip
                        entries.append(f"(lid{floor}+lidSize*{roof-skip})")
                    else:
                        # The indirect jump at pair 9 occupies three bytes.
                        entries.append(f"(pairs+pairLen*{floor}+{3 if floor>9 else 0})")
        f.write(" .align 256\n")
        for label, op in (("firstL", "<"), ("firstH", ">")):
            f.write(label + ":\n")
            for i in range(0, len(entries), 4):
                f.write(" .byte " + ",".join(op + n for n in entries[i : i + 4]) + "\n")
        emit(f, "firstLo", [0, 128, 0, 128])
        f.write("firstHi: .byte >firstL,>firstL,>(firstL+256),>(firstL+256)\n")
        emit(f, "dropLimits", descent_limits())
        emit(
            f,
            "roofSpan",
            [min(12, clip((18 - z) * F / d)) for z in (0, 4, 8, 12) for d in DEPTH],
        )
        f.write(".endif\n")
        emit(
            f,
            "doorEdge",
            [clip((14 + z * 4) * F / d, -60, 60) for z in range(-8, 4) for d in DEPTH],
            True,
        )
        emit(f, "edgeL", [(i + 8) * 32 for i in range(-8, 4)])
        emit(f, "edgeH", [i // 8 for i in range(12)])
        gate_start = [max(0, min(12, clip(14 * F / d) - 1)) for d in DEPTH]
        assert all(k <= clip(18 * F / d) for k, d in zip(gate_start, DEPTH))
        assert clip(2 * F / min(DEPTH)) <= 6
        emit(f, "gateStart", gate_start)
        emit(f, "screenLo", [128 * (i % 2) + 32 * (i // 16) for i in range(32)])
        emit(f, "screenHi", [112 + (i % 16) // 2 for i in range(32)])

        # Select three 32-byte rows per view, then project each strip
        # using only depth and the height difference to the rear wall.
        # Fold the vertical texture bias into the atlas offset. As in
        # wall_runs(), the final sampled row stays on the same page.
        rows = [
            (m, z, q, d)
            for m in range(9, 16)
            for z in range(0, 16, 4)
            for q, d in enumerate(DEPTH)
        ]
        top = [max(0, m - clip((18 - z) * F / d, 0, 16)) for m, z, q, d in rows]
        uv = [
            (runs[q][0] & 255) + max(0, 32 - m - clip(z * F / d, 0, 21))
            for m, z, q, d in rows
        ]
        assert max(uv) <= 255
        bottom = [
            min(25, m + clip((14 + z) * F / d, 1, 16))
            for m in range(9, 16)
            for z in range(-12, 16, 4)
            for d in DEPTH
        ]
        emit(f, "wallTop", top, True)
        emit(f, "wallUV", uv)
        emit(f, "wallBottom", bottom)
    # R7 is set to the game bank at reset. Keep boot-time tables here
    # so the fixed slots have room for depth and grid dispatch data.
    with (dest / "boot.inc").open("w") as f:
        f.write(".ifdef VAULT\n")
        emit(
            f,
            "palettes",
            [
                15,
                12,
                16,
                32,
                15,
                7,
                23,
                55,
                15,
                1,
                17,
                49,
                15,
                10,
                27,
                42,
                15,
                15,
                42,
                48,
                15,
                15,
                0,
                32,
                15,
                15,
                22,
                55,
                15,
                15,
                28,
                49,
            ],
        )
        f.write(".elseif .defined(LIGHTING)\n")
        emit(
            f,
            "palettes",
            [
                15,
                12,
                16,
                48,
                15,
                7,
                23,
                39,
                15,
                1,
                17,
                49,
                15,
                10,
                27,
                42,
                15,
                15,
                42,
                48,
                15,
                15,
                0,
                32,
                15,
                15,
                22,
                55,
                15,
                15,
                28,
                49,
            ],
        )
        f.write(".else\n")
        emit(
            f,
            "palettes",
            [
                15,
                0,
                16,
                48,
                15,
                7,
                23,
                39,
                15,
                1,
                17,
                49,
                15,
                10,
                27,
                42,
                15,
                15,
                42,
                48,
                15,
                15,
                0,
                32,
                15,
                15,
                22,
                39,
                15,
                15,
                18,
                44,
            ],
        )
        f.write(".endif\n")
        emit(
            f,
            "titlePalette",
            [15, 1, 17, 49, 15, 7, 23, 39, 15, 12, 28, 44, 15, 0, 16, 48],
        )
        emit(f, "titleRuns", title)
        f.write(
            ' .ifdef VAULT\ndashboard: .incbin "vault.bin"\n.elseif .defined(INSTRUMENTS)\ndashboard: .incbin "meter.bin"\n.else\n'
        )
        emit(f, "dashboard", dash)
        f.write(".endif\n")
        emit(f, "panelColors", [0] * 8)
        emit(f, "sinMove", [round(sin(i * A) * 104) for i in range(256)], True)
    with (dest / "trig.inc").open("w") as f:
        emit(f, "angleAbs", [min(i % 128, 128 - i % 128) for i in range(256)], True)
        emit(f, "rayDelta", RAYS)
        emit(f, "limitBank", [i // 16 for i in range(241)])
        emit(f, "limitLo", [128 * (i % 2) for i in range(241)])
        emit(f, "limitHi", [131 + 4 * ((i // 2) % 8) for i in range(241)])
        emit(f, "rayAdjust", [round(24 * log2(cos(d * A))) for d in RAYS])
        emit(
            f,
            "logDist",
            [clip(24 * log2(max(1, d) / D_MIN) + 70) for d in range(256)],
            True,
        )
        emit(f, "qClamp", [clip((n - 70) / 4, 0, 31) for n in range(256)])
        emit(f, "sideBlock", [(x + 12) // 24 for x in range(160)])
        emit(f, "wing", [i * 16 for i in range(14)])
        sides = []
        facings = [0, 0, 1, 1, 0, 1, 0, 0, 1, 0, 1, 1, 0, 0]
        relayX = [48, 48, 48, 72, 24, 24, 96, 72, 24, 48, 48, 48, 96, 48]
        motifs = [
            (1, 0, 0, 1, 0, 0),
            (7, 1, 3, 3, 1, 7),
            (7, 3, 2, 7, 1, 2),
            (1, 0, 0, 3, 7, 1),
            (2, 7, 7, 1, 2, 2),
            (1, 3, 3, 1, 0, 7),
        ]
        for bay in range(14):
            for side in (0, 1):
                stock = motifs[0 if bay == 1 else (3 * bay + side + (bay // 3)) % 6]
                sides.extend(
                    (
                        6
                        if side == facings[bay] and block == relayX[bay] // 24
                        else stock[block % 6]
                    )
                    for block in range(8)
                )
        emit(f, "sides", sides, True)
        emit(f, "quadrant", [(0, 1, 3, 2)[i // 64] for i in range(256)], True)
        for axis, rotation in (("X", 0), ("Y", 64)):
            angles = [
                min(i % 128, 128 - i % 128) for i in range(rotation, 256 + rotation)
            ]
            emit(f, "bank" + axis, [16 + min(i, 63) // 32 for i in angles])
            emit(f, "page" + axis + "Dir", [128 + i % 32 for i in angles])
            emit(
                f,
                "inv" + axis,
                [clip(-24 * log2(max(0.017, cos(i * A)))) for i in angles],
            )
        sequence = [2, 2, 2, 2, 7, 3, 3, 7, 2, 2, 2, 2, 0, 0, 0, 0]
        motifs = []
        for theme in range(6):
            motifs.extend(
                (
                    4
                    if 36 <= y < 60
                    else 5 if 33 <= y < 63 else sequence[(y // 8 + theme) % 16]
                )
                for y in range(96)
            )
        emit(f, "endTexture", motifs, True)
        emit(f, "endLo", [96 * i for i in range(6)])
        emit(f, "endHi", [i * 96 // 256 for i in range(6)])
        f.write(f"maxRay={max(RAYS)}\n")
        names = ["bandStart", "bandEnd", "bandLimit", "bandRows", "bandFirst"]
        for name, values in zip(names, zip(*rise_bounds())):
            if name == "bandRows":
                f.write("bandRows:\n")
                for i in range(0, len(values), 8):
                    f.write(
                        " .byte "
                        + ",".join(f"{v}*deckSize" for v in values[i : i + 8])
                        + "\n"
                    )
            else:
                emit(f, name, values)

    with (dest / "surface.inc").open("w") as f:
        for name, stride in (("wallTop", 4), ("wallUV", 4), ("wallBottom", 7)):
            for label, op in (("Lo", "<"), ("Hi", ">")):
                f.write(name + label + ":\n")
                for pitch in range(7):
                    f.write(
                        " .byte "
                        + ",".join(
                            f"{op}({name}+{(stride*pitch+z)*32})" for z in range(4)
                        )
                        + "\n"
                    )
        emit(
            f,
            "gateStop",
            [
                sum(clip((18 - z) * F / d, 0, 16) >= m for d in DEPTH)
                for z in (0, 4, 8, 12)
                for m in range(32)
            ],
        )
        emit(f, "riserLo", [64 * i for i in range(128)])
        emit(f, "riserHi", [128 + i // 4 for i in range(128)])
        steps = [
            max(1, clip((14 + z) * F / d, 0, 16))
            for z in range(-12, 16, 4)
            for d in DEPTH
        ]
        emit(f, "stepLen", steps, True)
        # Top of the rising edge and visible shaft at four lift heights.
        edge = [steps[96 - z + q] for z in (0, 32, 64, 96) for q in range(32)]
        stroke = [max(0, steps[96 + i % 32] - v - 1) for i, v in enumerate(edge)]
        assert max(stroke) <= 15
        emit(f, "liftTop", edge, True)
        emit(f, "liftStroke", [3 * (15 - v) for v in stroke])
        emit(f, "offsetHigh", [128 + base // 256 for base, _, _ in runs])
        emit(f, "tileU", [(x * 2 // 3 % 8) * 4 for x in range(256)], True)
        emit(f, "tileBank", [(x // 12) % 2 for x in range(256)])
    with (dest / "tint.inc").open("w") as f:

        def color(mask):
            # Let each plane absorb the edge of a wall, so a copper panel
            # never bleeds a solid orange block onto the ceiling or deck.
            if mask & panels.CEILING:
                return 0
            if mask & panels.RELAY:
                return 3
            if mask & panels.FLOOR:
                return 2 if mask & 32 else 0
            if mask & panels.SCOPE:
                return 2
            if mask & panels.COPPER:
                return 1
            return 0

        votes = panels.atlas()[1]
        f.write(".ifdef VAULT\n")
        ceiling = votes.copy()
        for n in vault.EAVES:
            ceiling[n] = panels.CEILING
        ceiling[237] = panels.CEILING
        for tag, tint in (
            ("tileVote", 0),
            ("ceilingVote", 0),
            ("tileBlue", 32),
            ("ceilingBlue", 32),
        ):
            emit(f, tag, [v | tint for v in ceiling], True)
        for j in range(4):
            emit(
                f,
                "color" + str(j),
                [(1 if v & panels.CEILING else color(v)) << (2 * j) for v in range(64)],
            )
        f.write(".else\n")
        emit(f, "tileVote", votes, True)
        upper = votes.copy()
        for i in range(panels.PLANE, 237):
            upper[i] = panels.CEILING
        emit(f, "ceilingVote", upper, True)
        emit(f, "tileBlue", [v | 32 for v in votes], True)
        emit(f, "ceilingBlue", [v | 32 for v in upper], True)
        for j in range(4):
            emit(f, "color" + str(j), [color(v) << (2 * j) for v in range(64)])

        f.write(".endif\n")


if __name__ == "__main__":
    build(Path(sys.argv[1]))
