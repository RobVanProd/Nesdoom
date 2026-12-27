"""Build the tables consumed by the two-refresh NROM renderer."""

from math import atan, atan2, cos, hypot, pi, sin, tan

from art import graphics
from automap import overview


def emit(f, label, values):
    f.write(label + ":\n")
    a = list(values)
    for i in range(0, len(a), 16):
        f.write(" .byte " + ",".join(str(n & 255) for n in a[i : i + 16]) + "\n")


def build(out, grid, w, h, spawn, end, enemies, glyph, patch, texture):
    # A 64-byte pitch keeps each vertical run inside a single CPU page.
    # The sign bit marks a solid tile, and bits 0..2 are the switch ID
    # on doors. Verify all paths to the edge are blocked, even with doors open.
    assert h <= 64 and w <= 128 and len(enemies) <= 16
    world = bytearray([128]) * (w * 64)
    for x in range(w):
        for y in range(h):
            c = grid[y * 128 + x]
            if x in (0, w - 1) or y in (0, h - 1):
                assert 128 <= c < 192
            world[x * 64 + y] = c
    (out / "map.bin").write_bytes(world)
    # More height codes close to the horizon, where quantization is visible.
    sizes = list(range(4, 52, 2)) + [52, 56, 60, 64, 68, 74, 80, 88]
    assert len(sizes) == 32

    def height(v):
        return min(range(32), key=lambda i: abs(v - sizes[i]))

    masks, markers = overview(world, w, h)
    data, const = graphics(out, glyph, patch, texture, sizes, masks)
    data.update(markers)
    const["DOOR_COUNT"] = len(markers["doorX"])
    angles = [i * pi / 128 for i in range(256)]
    offsets = [atan((i - 15.5) / 24) for i in range(32)]
    with (out / "tables.inc").open("w") as f:
        for k, v in zip(("SPAWNX", "SPAWNFX", "SPAWNY", "SPAWNFY", "SPAWNYAW"), spawn):
            f.write(f"{k}={v}\n")
        f.write(f"EXITX={end[0]}\nEXITY={end[1]}\nENCOUNT={len(enemies)}\n")
        for k, v in const.items():
            f.write(f"{k}={v}\n")
        f.write('.align 256\nworld: .incbin "map.bin"\n')
        f.write(
            f"coll: .repeat {w},I\n .byte <(world+I*64)\n.endrepeat\n"
            f"colh: .repeat {w},I\n .byte >(world+I*64)\n.endrepeat\n"
        )
        for k, fn in [("x", cos), ("y", sin)]:
            emit(f, "mv" + k, (round(17 * fn(a)) for a in angles))
            emit(f, "sg" + k, (-int(round(17 * fn(a)) < 0) for a in angles))
            emit(f, "abs" + k, (round(16 * abs(fn(a))) for a in angles))
        f.write(".align 256\n")
        slope = [min(255, round(256 * abs(sin(a)) / (abs(sin(a)) + abs(cos(a))))) for a in angles]
        emit(f, "slope", slope)
        f.write("phases:\n")
        for i in range(8):
            v = (i + 0.5) / 8
            emit(
                f,
                "phase" + str(i),
                (int(s * ((1 - v) if cos(a) >= 0 else v)) for a, s in zip(angles, slope)),
            )
        f.write("height:\n")
        # With at most 20 crossings the largest lookup is 20*8.
        # Pack the end of each page with other read-only tables.
        tails = [[f"sky{i}"] for i in range(8)] + [
            ["winText", "deadText"],
            ["restartText", "palettes"],
            ["titlePalette", "panelColors", "icons", "medMob", "bigMob"],
        ]
        for factor in range(17):
            emit(
                f,
                "h" + str(factor),
                (height(176 * factor / 16 * 8 / max(1, d)) for d in range(192)),
            )
            used = 0
            if factor < len(tails):
                for k in tails[factor]:
                    values = data.pop(k)
                    emit(f, k, values)
                    used += len(values)
            assert used <= 64
            if used < 64:
                f.write(f" .res {64-used},0\n")
        for i, row in enumerate((19, 20, 21)):
            depth = 116 / ((row + 0.5) * 8 - 88)
            # The paired sinusoids are one quarter-turn apart. Overlap
            # 192 bytes of each pair so the automap fits in NROM.
            for first, second, fn in [
                ("V", "U", lambda a: sin(a) - (15.5 / 24) * cos(a)),
                ("E", "D", lambda a: cos(a) / 24),
            ]:
                samples = [round(256 * depth * fn(a)) for a in angles]
                emit(f, "floor" + str(i) + first, samples[:64])
                emit(f, "floor" + str(i) + second, samples[64:] + samples[:64])
        f.write(".align 256\n")
        emit(f, "shiftr4", (v >> 4 for v in range(256)))
        # Half-height based on depth perpendicular to the view plane.
        emit(
            f,
            "correctedHeight",
            (height(v * hypot(1, (15 - 2 * b) / 24)) for b in range(8) for v in sizes),
        )
        f.write("polar:\n")
        for y in range(32):
            emit(f, "oct" + str(y), (round(atan2(y, x) * 128 / pi) for x in range(32)))
        f.write('profiles: .incbin "profiles.bin"\n')
        emit(f, "correctionRow", (32 * (min(i, 31 - i) // 2) for i in range(32)))
        emit(f, "rayoff", (round(a * 128 / pi) for a in offsets))
        emit(
            f,
            "projX",
            (min(240, max(16, 128 + round(192 * tan(i * pi / 128)))) for i in range(-23, 24)),
        )
        for k, j in [("X", 0), ("Y", 2)]:
            emit(f, "en" + k, (p[j] for p, t in enemies))
            emit(f, "enQ" + k, (p[j] * 4 + p[j + 1] // 64 for p, t in enemies))
        emit(f, "enType", (int(t == 3004) for p, t in enemies))
        for k, v in data.items():
            emit(f, k, v)
