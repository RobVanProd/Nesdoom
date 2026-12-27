"""The original 16-ray cartridge's tables and art pipeline."""

import math

from PIL import Image
from font import glyph


def pixels(image):
    return image.get_flattened_data() if hasattr(image, "get_flattened_data") else image.getdata()


def build(out, wad, H, spawn, end, actors):
    px, fx, py, fy, yaw = spawn
    ex, ey = end
    enemypos = [p for p, _ in actors]
    bg = [[[0] * 8 for _ in range(8)] for i in range(256)]
    for c, rows in glyph.items():
        tid = ord(c) - 32
        for y, line in enumerate(rows):
            for x, pix in enumerate(line):
                bg[tid][y][x + 1] = int(pix) * 3
    # use 8 patterned walls (4 materials x face lighting), 5 inside positions + 6 partial edges.
    for i in range(8):
        for y in range(8):
            for x in range(8):
                bg[152 + i][y][x] = 1 if (x * 9 + y * 7 + i * 11) % 35 < (i // 2) else 0
                bg[160 + i][y][x] = 1 if (x + y * 5 + i) % 19 == 0 and i > 4 else 0
    bg[255] = [[3] * 8 for _ in range(8)]
    for m in range(8):
        im = (
            wad.texture(("STARTAN3", "BROWN1", "COMPSTA1", "BIGDOOR2")[m // 2])
            .resize((8, 40), Image.Resampling.LANCZOS)
            .convert("L")
        )
        l = sorted(pixels(im))
        lo, hi = l[len(l) * 24 // 100], l[len(l) * 78 // 100]
        lo, hi = min(lo, hi - 2), max(lo + 2, hi)

        def tex(x, y):
            vv = im.getpixel((x, y))
            q = round(max(0, min(2, (vv - lo) * 2 / (hi - lo))))
            return min(3, q + 1) if m % 2 else min(2, q + int((x + y) % 4 in (1, 2)))

        for d in range(11):
            for y in range(8):
                for x in range(8):
                    if d < 5:
                        c = tex(x, 8 * d + y)
                    elif d < 8:
                        c = tex(x, y) if y >= 2 * (d - 4) else 0
                    else:
                        c = tex(x, 32 + y) if y < 2 * (d - 7) else 0
                    bg[64 + 11 * m + d][y][x] = c
    # Menu artwork, not the WAD soundtrack. Converted to eighty 8x8 tiles.
    logo = wad.patch("M_DOOM").resize((128, 40), Image.Resampling.LANCZOS)
    lum = sorted(p[0] * 0.3 + p[1] * 0.59 + p[2] * 0.11 for p in pixels(logo) if p[3] > 128)
    for y in range(40):
        for x in range(128):
            r, g, b, a = logo.getpixel((x, y))
            l = 0.3 * r + 0.59 * g + 0.11 * b
            bg[168 + (y // 8) * 16 + x // 8][y % 8][x % 8] = (
                0
                if a < 100
                else 1 + int(l > lum[len(lum) * 27 // 100]) + int(l > lum[len(lum) * 68 // 100])
            )
    # Floor is sampled in world-space at runtime. 16 microtiles represent luminance/
    # seam classes from an actual WAD flat, not a screen-space cycling background.
    floor_keys = list(range(248, 255)) + list(range(1, 10))
    flatname = "FLOOR4_8" if "FLOOR4_8" in wad.names else "FLOOR0_1"
    floor_img = wad.texture(flatname)
    floor_small = floor_img.convert("L").resize((16, 16), Image.Resampling.LANCZOS)
    vmin, vmax = floor_small.getextrema()
    floor_lut = [
        floor_keys[min(15, (int(v) - vmin) * 15 // max(1, vmax - vmin))]
        for v in pixels(floor_small)
    ]
    for k, tid in enumerate(floor_keys):
        for y in range(8):
            for x in range(8):
                d = (x * 13 + y * 19 + ((x + y) % 5) * 3) % 23
                c = 1 if d < 3 + k // 2 else 0
                if k > 10 and d < k - 10:
                    c = 2
                bg[tid][y][x] = c
    sp = [[[0] * 8 for _ in range(8)] for i in range(256)]
    sp[0] = [[1] * 8 for y in range(8)]

    def metasprite(k, base, w, h):
        im = wad.patch(k).resize((w, h), Image.Resampling.LANCZOS)
        lum = sorted([0.299 * r + 0.587 * g + 0.114 * b for r, g, b, a in pixels(im) if a >= 96])
        lo = lum[len(lum) * 30 // 100]
        hi = lum[len(lum) * 70 // 100]
        for y in range(h):
            for x in range(w):
                r, g, b, a = im.getpixel((x, y))
                l = 0.299 * r + 0.587 * g + 0.114 * b
                c = 0 if a < 96 else (1 if l < lo else 2 if l < hi else 3)
                sp[base + (y // 8) * (w // 8) + x // 8][y % 8][x % 8] = c

    metasprite("PISGA0", 1, 32, 32)
    metasprite("PISGB0", 17, 32, 32)
    metasprite("PISFA0", 33, 16, 16)
    for m, typ in enumerate(("SPOS", "POSS", "TROO")):
        for sz, (w, h) in enumerate(((8, 16), (16, 24), (24, 32))):
            metasprite(typ + "A1", 40 + m * 24 + (0, 2, 8)[sz], w, h)
    sp[120] = [[0] * 8 for _ in range(8)]
    for a, b in ((3, 0), (3, 1), (3, 5), (3, 6), (0, 3), (1, 3), (5, 3), (6, 3)):
        sp[120][b][a] = 2

    def planar(tile):
        return bytes(
            sum(((tile[y][x] >> bit) & 1) << (7 - x) for x in range(8))
            for bit in (0, 1)
            for y in range(8)
        )

    (out / "tiles.chr").write_bytes(b"".join(map(planar, bg + sp)))
    # Projection: for each column, 5-bit half-height, 3-bit material/light -> sixteen tile IDs.
    profiles = bytearray()
    for ty in range(16):
        for key in range(256):
            h = (1 + (key & 31)) * 2
            m = key >> 5
            a = 64 - h
            b = 64 + h
            y = ty * 8
            if y + 8 <= a:
                tile = 160 + (7 - ty)
            elif y >= b:
                tile = 152 + min(7, ty - 8)
            elif a > y:
                tile = 64 + m * 11 + 4 + (a - y) // 2
            elif b < y + 8:
                tile = 64 + m * 11 + 7 + (b - y) // 2
            else:
                v = (y + 4 - a) / (2 * h)
                d = (
                    0
                    if v < 0.13
                    else 4 if v > 0.84 else 3 if 0.69 < v < 0.77 else 2 if 0.38 < v < 0.49 else 1
                )
                tile = 64 + 11 * m + d
            profiles.append(tile)
    (out / "profiles.bin").write_bytes(profiles)

    def emitarr(f, label, arr):
        f.write(label + ":\n")
        arr = list(arr)
        for k in range(0, len(arr), 16):
            f.write("  .byte " + ",".join(str(x % 256) for x in arr[k : k + 16]) + "\n")

    angles = [t * 2 * math.pi / 256 for t in range(256)]
    with (out / "tables.inc").open("w") as f:
        f.write(
            "SPAWNX=%d\nSPAWNFX=%d\nSPAWNY=%d\nSPAWNFY=%d\nSPAWNYAW=%d\nEXITX=%d\nEXITY=%d\nENCOUNT=%d\n"
            % (px, fx, py, fy, yaw, ex, ey, len(actors))
        )
        f.write('.align 256\nworld: .incbin "map.bin"\n')
        f.write(
            "rowl: .repeat %d,I\n.byte <(world+I*128)\n.endrepeat\nrowh: .repeat %d,I\n.byte >(world+I*128)\n.endrepeat\n"
            % (H, H)
        )
        for axis, func in [("x", math.cos), ("y", math.sin)]:
            emitarr(f, "mv" + axis, [round(17 * func(a)) for a in angles])
            emitarr(f, "sg" + axis, [-1 if round(17 * func(a)) < 0 else 0 for a in angles])
            emitarr(f, "abs" + axis, [round(16 * abs(func(a))) for a in angles])
        f.write(".align 256\n")
        emitarr(
            f,
            "slope",
            [
                min(255, round(256 * abs(math.sin(a)) / (abs(math.cos(a)) + abs(math.sin(a)))))
                for a in angles
            ],
        )
        # initial DDA errors. Use 4 subdivisions, center sampled. Direction signs embedded.
        for axis in (0, 1):
            for frac in range(4):

                def comp(a):
                    s = abs(math.sin(a)) / (abs(math.sin(a)) + abs(math.cos(a)))
                    v = (frac + 0.5) / 4
                    if axis == 0:
                        return int(255 * s * ((1 - v) if math.cos(a) >= 0 else v))
                    return int(255 * (1 - s) * (v if math.sin(a) >= 0 else (1 - v)))

                emitarr(
                    f, ("phasex" if axis == 0 else "phasey") + str(frac), [comp(a) for a in angles]
                )
        # 1/8-cell normal distance; index table by absolute directional component.
        f.write(".align 256\nheight:\n")
        for factor in range(17):
            emitarr(
                f,
                "ht" + str(factor),
                [
                    max(0, min(31, round((173 * (factor / 16) / (max(1, d) / 8)) / 2) - 1))
                    for d in range(256)
                ],
            )
        for ri, row in enumerate((13, 14, 15)):
            # Normalized screen-space y to floor intersection with eye height=1 grid unit.
            # Pixel focal length ~192, one 64-WAD-unit repeat per grid cell.
            depth = 104.0 / ((row + 0.5) * 8 - 64)
            ft = "floor" + str(ri)
            for nm, vals in (
                (
                    "U",
                    [256 * depth * (math.cos(a) + (15 / 16) * 0.67 * math.sin(a)) for a in angles],
                ),
                (
                    "V",
                    [256 * depth * (math.sin(a) - (15 / 16) * 0.67 * math.cos(a)) for a in angles],
                ),
                ("D", [256 * depth * (-2 * 0.67 / 16) * math.sin(a) for a in angles]),
                ("E", [256 * depth * (2 * 0.67 / 16) * math.cos(a) for a in angles]),
            ):
                emitarr(f, ft + nm, [round(v) for v in vals])
        emitarr(f, "floorlut", floor_lut)
        emitarr(f, "shiftr4", [v >> 4 for v in range(256)])
        emitarr(
            f,
            "rayoff",
            [round(math.atan((i + 0.5 - 16) / 24) * 256 / (2 * math.pi)) for i in range(32)],
        )
        emitarr(f, "enX", [x[0] for x in enemypos])
        emitarr(f, "enY", [x[2] for x in enemypos])
        emitarr(f, "enQX", [(x[0] * 4 + x[1] // 64) % 256 for x in enemypos])
        emitarr(f, "enQY", [(x[2] * 4 + x[3] // 64) % 256 for x in enemypos])
        emitarr(f, "enType", [0 if t == 9 else 1 if t == 3004 else 2 for _, t in actors])
        f.write(".align 256\npolar:\n")
        for y in range(32):
            emitarr(f, "at" + str(y), [round(math.atan2(y, x) * 128 / math.pi) for x in range(32)])
        f.write('.align 256\nprofiles: .incbin "profiles.bin"\n')
