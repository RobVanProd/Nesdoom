"""Alternate 2bpp patterns for the same 16 KiB CHR board."""

import art


def costumes():
    """One palette selection per 8x16 sprite, in CHR bank order.

    Changing banks swaps the idle, stride and attack rows. The sprite
    number after aperture clipping indexes the corresponding costume.
    """
    uniforms = []
    for distant, medium, near, firing in [
        ("11", "101222", "100111112222", "100133112222"),
        ("00", "202000", "200222220000", "200233220000"),
        ("33", "030000", "033000000000", "033000000000"),
    ]:
        pose = distant + medium + near
        uniforms.extend(map(int, pose + firing + pose + distant + medium + "3333"))
    assert len(uniforms) == 192
    for palette in range(4):
        uniforms.extend([palette] * 2)  # two cells for each supply
    offsets = [0] * 16
    for i, bank in enumerate((6, 7, 12, 13, 14, 15)):
        offsets[bank] = 32 * i
    return {"costumes": uniforms, "costumeBase": offsets}


def sidearm(patch, kick):
    """Adapt the player's slide and gloved hand from the supplied IWAD."""
    from PIL import Image

    # Align the rear sight in the middle of the 40-pixel sprite group.
    # Use a second sprite palette for the lower 16 lines of the glove.
    source = patch("PISGB0" if kick else "PISGA0")
    h = 42 if kick else 35
    width = 30 if kick else 32
    im = source.resize((width, h), Image.Resampling.LANCZOS)
    t = art.raster(40, 48)
    for y in range(h):
        screen_y = y + 48 - h
        for x in range(width):
            r, g, b, a = im.getpixel((x, y))
            if a < 96:
                continue
            value = (3 * r + 6 * g + b) // 10
            if screen_y < 32:
                color = 1 + int(value >= 52) + int(value > 134)
            else:
                color = 1 + int(value >= 62) + int(value > 118)
            t.putpixel((x, screen_y), color)
    tiles = art.tiles(t, True)
    assert not any(map(any, tiles[28:30]))
    return tiles


def diffuser(atlas, vote, width, height):
    """Seven projected sizes, sharing their larger edges and reflectors."""

    def tile(col, row):
        if height == 1:
            if width == 1:
                pattern = [
                    "11111111",
                    "11111111",
                    "00000000",
                    "12333321",
                    "13333331",
                    "11000011",
                    "11111111",
                    "11111111",
                ]
            else:
                pattern = [
                    "11111111",
                    "00000000",
                    "23333333",
                    "33333333",
                    "33333333",
                    "23333333",
                    "10000000",
                    "11111111",
                ]
                if col == width - 1:
                    pattern = [s[::-1] for s in pattern]
                elif col:
                    pattern = ["11111111", "00000000"] + ["33333333"] * 4 + ["00000000", "11111111"]
            return atlas.tile(pattern, vote)
        # A single bevel profile for each edge. A lit panel has one
        # column of dark frame at either side, even in a low ceiling.
        if not row:
            pattern = [
                "00000000",
                "02222222",
                "10333333",
                "10233333",
                "10233333",
                "10233333",
                "11033333",
                "11023333",
            ]
        elif row == height - 1:
            pattern = [
                "11110233",
                "11110233",
                "11111033",
                "11111023",
                "11111023",
                "11111102",
                "11111100",
                "11111111",
            ]
        else:
            pattern = ["11023333"] * 2 + ["11102333"] * 4 + ["11110233"] * 2
        if col == width - 1:
            pattern = [s[::-1] for s in pattern]
        elif col:
            pattern = [s[-1] * 8 for s in pattern]
        return atlas.tile(pattern, vote)

    return [tile(x, y) for x in range(width) for y in range(height)]


def prototypes(name, sizes, lit):
    # Build signed-distance templates in 8x8 neighborhoods, then share
    # six common slopes across all scales. A zero means no ink change.
    import numpy as np

    tiles = []
    for w, h in sizes:
        y, x = np.indices((8 * h, 8 * w))
        u, v = (2 * x + 1) / (w * 8) - 1, (2 * y + 1) / (h * 8) - 1
        r = np.sqrt(u * u + v * v)
        weight = np.clip(1 - r, 0, 1)
        if lit:
            weight = 0.74 * weight + 1.2 * weight**2 - 0.96 * weight**3
        else:
            weight = np.clip(1.7 * weight - 0.035, 0, 0.95)
        tiles.extend(weight.reshape(h, 8, w, 8).transpose(2, 0, 1, 3).reshape(-1, 64))
    tiles = np.array(tiles)
    ids = [np.zeros(64)]

    def errors():
        return ((tiles[:, None, :] - np.array(ids)) ** 2).sum(axis=2)

    while len(ids) < 7:
        ids.append(tiles[errors().min(axis=1).argmax()])
    for _ in range(6):
        match = errors().argmin(axis=1)
        for j in range(1, len(ids)):
            ids[j] = tiles[match == j].mean(axis=0)
    matrix = {}
    labels = errors().argmin(axis=1)
    for (w, h), size in zip(sizes, ("Near", "Mid", "Far")):
        matrix[name + size] = [
            [f"{name}Ink{k}" if k else "0" for k in row] for row in labels[: w * h].reshape(w, h)
        ]
        labels = labels[w * h :]
    return matrix, ids[1:]


def gradients(atlas, b):
    from portals.surfaces import CARPET

    threshold = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))
    # Only floor materials and their seam tiles may receive shading.
    # Their palette votes must be unchanged after the attribute pass.
    receivers = {}
    for surface, tile in (("Steel", 0x99), ("Blue", 0x55)):
        tag = "Gray" if surface == "Steel" else surface
        codes = {tile}
        for key in ["post" + tag, "post" + tag + "Back", "edgeRow" + surface, "edgeBack" + surface]:
            codes.update(b.grid[key])
        receivers[surface] = codes
    assert not (receivers["Steel"] & receivers["Blue"])
    b.stamps, b.ink = {}, {}
    for name, sizes in (("pool", [(11, 5), (9, 3), (5, 3)]), ("cast", [(7, 3), (5, 2), (3, 1)])):
        lit = name == "pool"
        masks, slopes = prototypes(name, sizes, lit)
        b.stamps.update(masks)
        for j, values in enumerate(slopes, 1):
            table = list(range(256))
            for surface, base, vote in (("Steel", 1, 0), ("Blue", 2, CARPET)):

                def shade(x, y):
                    d = values[y * 8 + x]
                    cut = (threshold[y % 4][x % 4] + 0.5) / 16
                    if lit:
                        return base + int(d > cut) + int(base == 1 and d > 0.78 + 0.42 * cut)
                    return 0 if d > cut else base

                rows = [[str(shade(x, y)) for x in range(8)] for y in range(8)]
                index = atlas.tile(rows, vote)
                for source in receivers[surface]:
                    assert atlas.classes[source] == atlas.classes[index]
                    table[source] = index
                if lit:
                    receivers[surface].add(index)
            b.ink[name + "Ink" + str(j)] = table
    print("after light", len(atlas.slots), "patterns left")


def offsets(emit):
    """Thresholds for the shadow of a point 8 map units above the deck.

    H is the distance from the receiver to the lamp in steps of 8 units.
    D is lamp depth divided by actor depth. In pixels measured from the
    horizon and along the screen, the projected displacement is

        dx = (actor_x - lamp_x) * D / (H - D)
        dy = (foot_y - horizon) * (D - 1) / (H - D).

    Store the separation at which |dx| or |dy| reaches half a tile.
    Quantize depth using the same tenths of an octave as the walls.
    Keep distant rays bounded if the point projects behind the camera.
    """
    from math import ceil, log2

    emit("sourceRange", [32 + round(10 * log2(1.92 * max(1, z))) for z in range(107)])
    for axis in ("castX", "castY"):
        for height in range(2, 32):

            def threshold(step):
                d = 2 ** (step / 10)
                if axis == "castX":
                    return max(1, min(64, ceil((height - d) / d)))  # half tiles
                if step == 0:
                    return 255
                return max(1, min(254, ceil(4 * (height - d) / abs(d - 1))))  # pixels

            emit(axis + str(height), [threshold(k) for k in range(-32, 32)])
        for which, symbol in (("Lo", "<"), ("Hi", ">")):
            emit(axis + which, [symbol + axis + str(h) for h in range(2, 32)])


def tables(out, b):
    with (out / "radiance.inc").open("w") as f:

        def emit(name, data):
            f.write(name + ": .byte " + ",".join(map(str, data)) + "\n")

        f.write('.segment "UPLOAD"\n')
        # One 128-byte table per observed eye-to-floor height.
        # Normalized depth is measured in units of six map units.
        for z in range(16):
            emit(
                "floorLight" + str(z),
                [min(63, round((20 * 8 * z) / (6 * max(1, d)))) for d in range(128)],
            )
        emit("lightRowLo", ["<floorLight" + str(z) for z in range(16)])
        emit("lightRowHi", [">floorLight" + str(z) for z in range(16)])
        for name, data in b.ink.items():
            emit(name, data)
        f.write('.segment "PHYSICS"\n')
        offsets(emit)
        for label, columns in b.stamps.items():
            f.write(label + ":\n")
            f.write(f" stampAt {len(columns)//2},{len(columns[0])//2}\n")
            for column in columns:
                f.write(" stamp " + ",".join(column) + "\n")
            f.write(" rts\n")


def digits(im):
    # Make the counters legible at 1x. Keep line 208 clear for R1.
    for y in range(1, 8):
        for x in reversed(range(1, 8)):
            if im.getpixel((x - 1, y)) and not im.getpixel((x, y)):
                im.putpixel((x, y), 3 if y in (1, 7) else 2)
    return im


def panel(t, total):
    from font import glyph

    # Four isolated 64-pixel color cells. Each number begins on the
    # same nametable byte as the unmodified status strip.
    icons = (
        ("0033300", "0033300", "3333333", "3333333", "2223322", "0023300", "0022200"),
        ("0300030", "2320232", "2320232", "2320232", "2320232", "0100010", "2220222"),
        ("0033300", "3333333", "3231322", "3231322", "0321220", "0322200", "0022000"),
        ("0333330", "3333333", "3033303", "3003003", "2331332", "0333330", "0202020"),
    )
    for i, icon in enumerate(icons):
        dx = 192 if i == 3 else 9 + i * 64
        for y, row in enumerate(icon, 1):
            for x, pixel in enumerate(row):
                t.putpixel((dx + x, y), int(pixel))
    for x, label in ((23, "HP"), (87, "AM"), (151, "AR")):
        art.text(t, glyph, label, x, 1, 3)
    art.text(t, glyph, str(total), 227, 1, 3)
    for y in range(7):
        t.putpixel((220 - y // 2, y + 1), 2)
    return t


def finish(data):
    data.update(costumes())
    # Warm leather on the glove, cool metal on the slide.
    data["palettes"][17:20] = [0x07, 0x17, 0x37]


def panel_inks(bg, panels):
    """Artwork variants keep all shared profile offsets and palette classes."""
    from portals.surfaces import block

    # The panel repetitions are sampled at one of eight positions. Preserve
    # the waveform, including the high/low pairs that cross a tile boundary.
    # Shade the phosphor below the trace and bars with a one-pixel
    # dark edge. Keep the center bright without a second palette.
    copper, side, display, door, post = panels[:5]
    screen = {i for r in (1, 2, 3, 4, 8, 9) for i in display[r][1:7]}
    for index in screen:
        lo, hi = bg[index][:8], bytearray(bg[index][8:])
        for y in range(1, 8):
            hi[y] &= lo[y] | (lo[y - 1] ^ 255)
        bg[index] = lo + hi
    bg[display[2][0]] = block(["01210022"] * 8)
    bg[display[2][7]] = block(["22001010"] * 8)

    # Steel columns share the outer trim with recessed door jambs.
    # Alternate the white and grey highlights around the centerline.
    for col, pair in [
        (2, ("22222232", "22232323")),
        (3, ("32333333", "23333333")),
        (4, ("33232222", "32322222")),
        (6, ("22212212", "21221221")),
    ]:
        bg[post[1][col]] = block(list(pair) * 4)
    bg[post[3][0]] = block(
        [
            "22222222",
            "21111111",
            "00000000",
            "00000000",
            "00000000",
            "11111111",
            "33333333",
            "22222222",
        ]
    )
    bg[door[3][3]] = block(
        [
            "00000000",
            "11111111",
            "01111110",
            "12333321",
            "12222221",
            "01111110",
            "11111111",
            "00000000",
        ]
    )

    # The vent grille becomes separate louvers near the eye. Keep the
    # small distant panels readable with a broken highlight and a seam.
    for col, left, right in [(1, "0", ""), (2, "", ""), (6, "", "0")]:
        slat = [
            "00000000",
            "22322222",
            "22222222",
            "00000000",
            "22222232",
            "22222222",
            "20002000",
            "00000000",
        ]
        bg[copper[1][col]] = block([left + r[len(left) : 8 - len(right)] + right for r in slat])
    bg[copper[10][3]] = block(
        [
            "22222222",
            "22232222",
            "22222222",
            "22222222",
            "02222202",
            "00000000",
            "00000000",
            "02020202",
        ]
    )
    bg[side[10][3]] = block(
        [
            "22222222",
            "32223222",
            "22222222",
            "22222222",
            "02022202",
            "00000000",
            "00000000",
            "02020202",
        ]
    )
    bg[copper[3][2]] = block(
        [
            "00000000",
            "33333333",
            "22222222",
            "22222222",
            "02020202",
            "00000000",
            "00000000",
            "22222222",
        ]
    )
    # A soft top edge just under the inset. Its sides remain aligned
    # with the vertical grooves on the lower part of the panel.
    bg[copper[8][3]] = block(
        [
            "22222222",
            "22222222",
            "22222222",
            "22222222",
            "20202020",
            "00000000",
            "33333333",
            "22222222",
        ]
    )
    bg[copper[11][3]] = block(
        [
            "00000000",
            "32223222",
            "22222222",
            "00000000",
            "22222222",
            "22222222",
            "00000000",
            "22222222",
        ]
    )
