"""Pattern tables, projected strips and status bar for the 32-ray cartridge.

Tile indices here are the four hardware color codes, not RGB. The title
borrows the sprite table as a background. Gameplay uses both tables for
8x16 sprites, with the portrait stored above the background art.
"""

from PIL import Image, ImageDraw

LANCZOS = Image.Resampling.LANCZOS


def raster(w, h, color=0):
    return Image.new("L", (w, h), color)


def planar(tile):
    pix = tile.load()
    return bytes(
        sum(((pix[x, y] >> bit) & 1) << (7 - x) for x in range(8))
        for bit in (0, 1)
        for y in range(8)
    )


def tiles(im, pairs=False):
    w, h = im.size
    dy = 16 if pairs else 8
    assert w % 8 == 0 and h % dy == 0
    return [
        planar(im.crop((x, y + j, x + 8, y + j + 8)))
        for y in range(0, h, dy)
        for x in range(0, w, 8)
        for j in range(0, dy, 8)
    ]


def text(im, glyph, msg, cx, y, color, advance=6):
    start = cx - (advance * len(msg) - 1) // 2
    for i, c in enumerate(msg):
        for r, row in enumerate(glyph.get(c, ())):
            for x, v in enumerate(row):
                if v == "1":
                    im.putpixel((start + i * advance + x, y + r), color)


def walls(texture):
    # A WAD panel is mapped to two world-space strips. Keep the structural
    # ridges and highlights legible after reduction to 16x48 and 2 bits.
    patterns = []
    for kind, name in enumerate(("STARTAN3", "BROWN1", "COMPSTA1", "BIGDOOR2")):
        source = texture(name).convert("L").resize((16, 48), LANCZOS) if texture else None
        panel = raster(16, 48)
        for y in range(48):
            band, r = divmod(y, 8)
            for x in range(16):
                value = source.getpixel((x, y)) if source else 82
                if kind == 0:  # fluted STAR panels, steel rails
                    c = 2 if value >= (91 if band == 1 else 95) else 1
                    if x in (0, 15):
                        c = 0 if x == 0 else 1
                    if x == 1:
                        c = 2
                    if x == 14 and band == 4:
                        c = 0
                    if band in (0, 3, 5):
                        c = (0, 2, 1, 1, 1, 1, 0, 1)[r]
                        if x in (2, 13) and r == 4:
                            c = 0
                    if band == 2 and r in (1, 2) and 3 <= x <= 12:
                        c = 3
                elif kind == 1:  # brushed brown with recessed joints
                    c = 2 if value >= (87 if band == 1 else 86) else 1
                    if x == 0:
                        c = 0
                    if x == 1:
                        c = 1
                    if band == 4 and r == 7:
                        c = 1
                    if band in (0, 5, 3):
                        c = (0, 1, 1, 2, 2, 2, 2, 0)[r]
                        if x in (1, 14) and r == 3:
                            c = 0
                    if band == 2 and r == 7:
                        c = 0
                elif kind == 2:  # instrument bank
                    c = 1 if x not in (0, 15) else 0
                    if band in (1, 2):
                        c = 2 if value > 43 else 0
                        if 2 <= x <= 12 and r in (1, 3, 4, 6) and value > 58:
                            c = 3
                        if x in (0, 15) or r == 7:
                            c = 1
                    if band in (0, 3, 5):
                        c = (0, 1, 1, 0, 0, 2, 1, 1)[r]
                    if band == 4 and x % 4 == 0:
                        c = 0
                else:  # pressure door, status lamps
                    c = 2 if value > 88 else 1
                    if x in (0, 15):
                        c = 0
                    if x in (1, 14):
                        c = 1
                    if band in (0, 5):
                        c = 0 if r in (0, 7) or (x + r) % 8 < 4 else 3
                    if band == 2:
                        c = 0 if x in (3, 12) or r in (0, 7) else 1
                        if 4 <= x <= 11 and 2 <= r <= 5:
                            c = 3
                    if band == 3 and r < 2:
                        c = 0
                panel.putpixel((x, y), c)
        for left in (0, 8):
            strip = panel.crop((left, 0, left + 8, 48))
            p = tiles(strip)
            for n in (2, 4, 6):
                t = raster(8, 8)
                t.paste(strip.crop((0, 0, 8, n)), (0, 8 - n))
                p.append(planar(t))
            for n in (2, 4, 6):
                t = raster(8, 8)
                t.paste(strip.crop((0, 48 - n, 8, 48)), (0, 0))
                p.append(planar(t))
            patterns.extend(p)
    return patterns


def flats(bg, data, texture):
    # The two flats use separate luminance tables. The map cell chooses
    # the table, while the camera and the world-space projection choose UV.
    for k, (key, name) in enumerate((("floorlut", "FLOOR4_8"), ("slimeLut", "NUKAGE3"))):
        if texture:
            source = texture(name).convert("L").resize((16, 16), LANCZOS)
            samples = [source.getpixel((x, y)) for y in range(16) for x in range(16)]
            lo, hi = sorted(samples)[24], sorted(samples)[230]
            values = [min(5, max(0, round(5 * (v - lo) / (hi - lo)))) for v in samples]
        else:
            values = [
                1 if x == 0 or y == 0 else 5 if (x // 8 + y // 8) % 2 else 3
                for y in range(16)
                for x in range(16)
            ]
        data[key] = [len(bg) + n for n in values]
        for level in range(6):
            t = raster(8, 8)
            for y in range(8):
                for x in range(8):
                    v = (x * 17 + y * 37 + (x // 2) * 3 + 7 * (x * y % 3)) % 16
                    if k:
                        c = 0 if (x + y * 2) % 8 == 0 or y == 3 and (x + level) % 8 < 5 else 2
                        if v < level and y % 2 == 0:
                            c = 3
                    else:
                        # Match the fine diagonal mesh on the distant floor.
                        c = int((x + y * 2) % 4 == 0 or (x + y * 2) % 4 == 2 and v < 3 * level)
                        if level < 2 and v > 7 + level * 4:
                            c = 0
                    t.putpixel((x, y), c)
            bg.append(planar(t))


def projection(out, bg, data, const, heights, wall_ids, texture):
    # All wall codes precede FLOOR. This leaves an inexpensive occlusion
    # test for each moving floor sample.
    const["FLOOR"] = len(bg)
    floor_ids = []
    for level in range(8):
        t = raster(8, 8)
        for y in range(8):
            for x in range(8):
                if (x + 2 * y) % 4 == 0 and (5 * y + 3 * x) % 13 < min(12, level + 1):
                    t.putpixel((x, y), 1)
        if planar(t) not in bg:
            bg.append(planar(t))
        floor_ids.append(bg.index(planar(t)))
    ceil = len(bg)
    for level in range(4):
        t = raster(8, 8)
        for y in range(8):
            for x in range(8):
                if (x + 2 * y) % 4 == 0 and y < level * 2:
                    t.putpixel((x, y), 1)
        bg.append(planar(t))
    flats(bg, data, texture)
    # Match a ceiling panel to the same world sample as the projected
    # floor below it. A shared dark gray avoids tinting entire rooms.
    fixtures = len(bg)
    const["DARK_PANEL"] = fixtures + 3
    const["LIGHT_PANEL"] = fixtures + 2
    for kind in range(4):
        t = raster(8, 8)
        for y in range(8):
            for x in range(8):
                c = int((x + 2 * y) % 4 == 0)
                if kind == 1:
                    c = int(y == 0 or (y < 4 and x % 4 == 0))
                if kind == 2:
                    c = 1 if y in (0, 7) else 0 if y in (1, 6) else 2
                if kind == 3:
                    c = int(y in (1, 3, 5, 7))
                t.putpixel((x, y), c)
        bg.append(planar(t))
    data["ceilingLut"] = [
        fixtures
        + (2 if 4 <= x <= 11 and 5 <= y <= 10 else 1 if y in (0, 15) else 3 if x in (0, 15) else 0)
        for y in range(16)
        for x in range(16)
    ]
    profiles = bytearray()
    for row in range(22):
        y = row * 8
        for key in range(256):
            base = 1 + 12 * (key // 32)
            h = heights[key % 32]
            top, bot = 88 - h, 88 + h
            if y + 8 <= top:
                tile = ceil + max(0, 3 - row // 2)
            elif y >= bot:
                # The last three rows get world samples in ground().
                tile = floor_ids[min(7, row - 11)]
            elif top > y:
                tile = base + 5 + (y + 8 - top) // 2
            elif bot < y + 8:
                tile = base + 8 + (bot - y) // 2
            else:
                v = (y + 4 - top) / (2 * h)
                band = (
                    0
                    if y - top < 8
                    else (
                        5
                        if bot - y <= 8
                        else (
                            2
                            if abs(v - 0.38) < 2.1 / h
                            else 3 if abs(v - 0.64) < 2.1 / h else 1 if v < 0.64 else 4
                        )
                    )
                )
                tile = base + band
            profiles.append(wall_ids[tile] if y + 8 > top and y < bot else tile)
    (out / "profiles.bin").write_bytes(profiles)


def dashboard(bg, data, glyph, patch, masks, *, idle_border=False):
    def new(tile):
        if tile not in bg:
            bg.append(tile)
        return bg.index(tile)

    plate = raster(256, 32, 1)
    pen = ImageDraw.Draw(plate)
    pen.rectangle((0, 0, 255, 1), fill=0)
    for x1, x2 in ((0, 55), (56, 111), (112, 143), (144, 199), (200, 255)):
        pen.line((x1, 1, x2, 1), fill=2)
        pen.line((x1, 1, x1, 28), fill=2)
        pen.line((x2, 1, x2, 28), fill=0)
        for x in (x1 + 4, x2 - 4):
            pen.line((x, 5, x + 1, 5), fill=0)
            pen.line((x, 6, x + 1, 6), fill=2)
    pen.rectangle((0, 27, 255, 29), fill=0)
    pen.line((0, 27, 255, 27), fill=2)
    for x in (24, 80, 160, 216):
        pen.rectangle((x - 2, 2, x + 17, 16), fill=0)
        pen.line((x - 2, 15, x + 17, 15), fill=2)
    pen.point((80, 29), fill=1)  # opaque hit line
    if idle_border:
        # On an IRQ without a transfer the PPU also shows scanline 222.
        pen.line((0, 30, 255, 30), fill=0)
    pen.line((0, 31, 255, 31), fill=0)
    pen.rectangle((113, 2, 142, 27), fill=0)
    for x, s in ((32, "AMMO"), (88, "HEALTH"), (168, "FRAGS"), (224, "AREA")):
        text(plate, glyph, s, x, 17, 0)
        text(plate, glyph, s, x, 16, 2)
    data["dashboard"] = [new(t) for t in tiles(plate)]
    data["panelColors"] = [0xAA] * 8
    numbers = len(bg)
    for i in range(10):
        t = raster(8, 16, 0)
        pen = ImageDraw.Draw(t)
        pen.line((0, 0, 7, 0), fill=0)
        pen.line((0, 1, 7, 1), fill=2)
        if patch:
            a = patch("STTNUM" + str(i)).resize((7, 12), LANCZOS)
            for y in range(12):
                for x in range(7):
                    r, g, b, alpha = a.getpixel((x, y))
                    if alpha > 100:
                        t.putpixel((x, 3 + y), 3 if r > 106 else 0)
        else:
            a = raster(8, 8)
            text(a, glyph, str(i), 3, 0, 3)
            t.paste(a.resize((8, 12), Image.Resampling.NEAREST), (0, 3))
        bg.extend(tiles(t))
    data["tens"] = [numbers + 2 * (i // 10) for i in range(100)]
    data["ones"] = [numbers + 2 * (i % 10) for i in range(100)]
    data["icons"] = []
    for a, b in [("E1", "M1"), ("B", "//"), ("B", "GO")]:
        t = raster(16, 16, 0)
        # The sector HUD needs a black top scanline across *all* tiles.
        # The PPU can still be finishing a horizontal scroll on that line.
        text(t, glyph, a, 8, int(idle_border), 3 if a == "B" else 2)
        text(t, glyph, b, 8, 8, 2)
        data["icons"].extend(new(tile) for tile in tiles(t))

    def letter(c):
        if c == " ":
            return 0
        t = raster(8, 8)
        text(t, glyph, c, 3, 0, 2)
        return new(planar(t))

    for key, msg in [
        ("winText", "HANGAR CLEARED" if patch else "SECTOR CLEARED"),
        ("deadText", "YOU DIED"),
        ("restartText", "PRESS START"),
    ]:
        data[key] = [letter(c) for c in msg.center(32)]

    # Four map cells per tile. Equal adjacent rows and columns are
    # combined by the converter before laying out the map.
    map_tiles = [0]
    for mask in range(1, 16):
        t = raster(8, 8)
        for q in range(4):
            if mask & (1 << q):
                for y in range(4):
                    for x in range(4):
                        c = 1 if y and x else 0
                        t.putpixel((x + 4 * (q % 2), y + 4 * (q // 2)), c)
        map_tiles.append(new(planar(t)))
    page = [map_tiles[m] for m in masks]
    if patch:
        page[2 * 32 + 2 : 2 * 32 + 8] = list(map(letter, "HANGAR"))
        page[18 * 32 + 2 : 18 * 32 + 8] = list(map(letter, "PAUSED"))
        page[20 * 32 + 2 : 20 * 32 + 13] = list(map(letter, "PRESS START"))
        page[20 * 32 + 26 : 20 * 32 + 30] = list(map(letter, "EXIT"))
    data["mapScreen"] = page


def sky(bg, data, texture):
    # Fit SKY1 in the remaining space. Select representative 8x8 blocks
    # by farthest-first traversal, then reference them with a 32x8 tile map.
    limit = 206 - len(bg)
    assert limit >= 14, limit
    src = texture("SKY1").convert("L").resize((256, 64), LANCZOS) if texture else raster(256, 64)
    img = raster(256, 64)
    for y in range(64):
        for x in range(256):
            v = src.getpixel((x, y))
            d = ((0, 2), (3, 1))[y % 2][x % 2]
            if y >= 48:
                c = int(v > 35 + 2 * (y - 48) + 8 * d)
            else:
                c = int(v > 19 + 9 * d) + int(v > 78 + 9 * d) + int(v > 150 + 7 * d)
            img.putpixel((x, y), c)

    def indices(i, j):
        return bytes(img.crop((i * 8, j * 8, i * 8 + 8, j * 8 + 8)).tobytes())

    samples = [indices(i, j) for j in range(8) for i in range(32)]
    unique = list(dict.fromkeys(samples))
    reps = []
    distances = [9999] * len(unique)
    for n in range(min(limit, len(unique))):
        rep = unique[distances.index(max(distances))]
        reps.append(rep)
        distances = [
            min(d, sum((x - y) ** 2 for x, y in zip(a, rep))) for a, d in zip(unique, distances)
        ]
    ids = {}
    for a in unique:
        distances = [sum((x - y) ** 2 for x, y in zip(a, r)) for r in reps]
        ids[a] = len(bg) + distances.index(min(distances))
    for row in range(8):
        data["sky" + str(row)] = [ids[a] for a in samples[32 * row : 32 * (row + 1)]] * 2
    bg.extend(planar(Image.frombytes("L", (8, 8), r)) for r in reps)
    bg.extend([bytes(16)] * (206 - len(bg)))


def title(bank, data, glyph, patch, sectors=False, lights=False):
    # No sprite tiles are needed while the title is on screen.
    abc = " -/1ABCDEFGHILMNOPRSTUV"
    for i, c in enumerate(abc):
        t = raster(8, 8)
        text(t, glyph, c, 3, 0, 3)
        bank[i] = planar(t)
    if patch:
        im = patch("M_DOOM").resize((128, 56), LANCZOS)
        logo = raster(128, 56)
        for y in range(56):
            for x in range(128):
                r, g, b, a = im.getpixel((x, y))
                if a > 95:
                    v = max(r, g, b)
                    c = 0 if v < 38 else 2 if b > 67 else 1
                    if r > 60 or v > 184:
                        c = 3
                    if 16 <= y < 32:
                        c = 1 if b > r else 0 if r < 70 else 2 if r + g < 170 else 3
                    elif y >= 32:
                        c = 0 if r + g < 80 else 1 + int(r + g > 178) + int(r + g > 278)
                    if x == 0 or im.getpixel((x - 1, y))[3] < 90:
                        c = 3
                    logo.putpixel((x, y), c)
    else:
        small = raster(64, 10)
        text(small, glyph, "SECTOR", 32, 1, 3, 9)
        logo = small.resize((128, 56), Image.Resampling.NEAREST)
    bank[30:142] = tiles(logo)
    runs = []

    def run(addr, values):
        runs.extend([addr >> 8, addr & 255, len(values), *values])

    for r in range(7):
        run(
            0x2000 + 32 * (4 + r) + 8,
            [0 if 130 <= i < 138 else i for i in range(30 + 16 * r, 46 + 16 * r)],
        )
    for r, s in [
        (13, "E1M1 / HANGAR" if patch else "NINE / TEST RANGE"),
        (17, "PRESS START"),
        (21, "D-PAD  MOVE / TURN"),
        (23, "A  FIRE     B  USE"),
        (25, "START  MAP   SELECT  SOUND"),
    ]:
        run(0x2000 + 32 * r + (32 - len(s)) // 2, [abc.index(c) for c in s])
    if sectors:
        labels = [(15, "SECTOR RENDERER"), (27, "SELECT / D-PAD  TILT")]
        if lights:
            labels += [(19, "SELECT / B  LIGHTS")]
        for row, msg in labels:
            run(0x2000 + 32 * row + (32 - len(msg)) // 2, [abc.index(c) for c in msg])
    run(0x23C0 + 8, [0xA5] * 8 + [0] * 8 + [0x55] * 8 + [0xFF] * 8 + [0x55] * 16)
    data["titleRuns"] = runs + [0]
    data["titlePalette"] = [15, 7, 23, 39, 15, 1, 18, 39, 15, 1, 22, 39, 15, 0, 16, 48]


def sprites(bg, bank, data, const, patch):
    # Sprite IDs are the top tile's even index OR'd with the pattern bank.
    const.update(MARKER=143, SIGHT=145, PISTOL=214, RECOIL=147, FLASH=177, SMALL=181, PORTRAIT=244)
    data["medMob"] = [185, 221]
    data["bigMob"] = [197, 233]
    marker = raster(8, 16)
    marker.putpixel((0, 15), 1)
    bank[142:144] = tiles(marker, True)
    sight = raster(8, 16)
    for x, y in [(3, 0), (3, 1), (3, 5), (3, 6), (0, 3), (1, 3), (5, 3), (6, 3)]:
        sight.putpixel((x, y), 1 if x in (3,) and y in (1, 5) else 3)
    bank[144:146] = tiles(sight, True)

    const.update(ARROW=25, DOOR_ICON=27, HIT=29)
    for i, rows in enumerate(
        [
            [
                "...2....",
                "...32...",
                "...332..",
                "22233322",
                "22233322",
                "...332..",
                "...32...",
                "...2....",
            ],
            [
                "........",
                "........",
                ".111111.",
                ".122221.",
                ".133331.",
                ".111111.",
                "........",
                "........",
            ],
            [
                "33....33",
                "232..232",
                ".21..12.",
                "........",
                "........",
                ".21..12.",
                "232..232",
                "33....33",
            ],
        ]
    ):
        t = raster(8, 16)
        for y, line in enumerate(rows):
            for x, c in enumerate(line):
                if c != ".":
                    t.putpixel((x, y + 4), int(c))
        bank[24 + 2 * i : 26 + 2 * i] = tiles(t, True)

    def picture(name, w, h):
        if not patch:
            from range_assets import sprite

            return sprite(name, w, h)
        src = patch(name)
        scaled = src.resize((w, h), LANCZOS)
        t = raster(w, h)
        for y in range(h):
            for x in range(w):
                r, g, b, a = scaled.getpixel((x, y))
                if a < 90:
                    continue
                v = 0.3 * r + 0.59 * g + 0.11 * b
                if name.startswith("STF"):
                    c = 1 + int(v > 70) + int(v > 134)
                elif name.startswith("PISF"):
                    c = 1 + int(v > 130) + int(v > 200)
                elif name.startswith("PISG"):
                    c = 1 + int(v > 50) + int(v > 135)
                else:
                    c = 1 + int(v > 48) + int(v > 113)
                t.putpixel((x, y), c)
        return t

    def place(start, name, w, h):
        p = tiles(picture(name, w, h), True)
        assert start + len(p) <= 256
        bank[start : start + len(p)] = p

    place(146, "PISGB0", 40, 48)
    place(176, "PISFA0", 16, 16)
    place(180, "SPOSA1", 16, 16)
    for i, name in enumerate(("SPOSA1", "POSSA1")):
        place(184 + 36 * i, name, 24, 32)
        place(196 + 36 * i, name, 32, 48)
    # Eight headings from three base shapes and OAM flips.
    arrow = Image.new("L", (8, 16), 0)
    diag = Image.new("L", (8, 16), 0)
    for y, line in enumerate(
        [
            "...22...",
            "..2332..",
            ".233332.",
            "23333332",
            "...33...",
            "...33...",
            "...22...",
            "...22...",
        ]
    ):
        for x, c in enumerate(line):
            if c != ".":
                arrow.putpixel((x, y + 4), int(c))
    for y, line in enumerate(
        [
            "..222222",
            "....3332",
            "....3332",
            "...33332",
            "..332.32",
            ".332..32",
            "232....2",
            "22......",
        ]
    ):
        for x, c in enumerate(line):
            if c != ".":
                diag.putpixel((x, y + 4), int(c))
    assert len(bg) == 206, len(bg)
    const.update(ARROW_UP=206, ARROW_DIAG=208)
    bg.extend(tiles(arrow, True) + tiles(diag, True))
    # The title has a blank notch under the middle letters. Those eight
    # slots and two pairs in pattern bank zero hold a damage expression.
    pain = raster(24, 32)
    pain.paste(picture("STFOUCH0", 24, 29), (0, 2))
    hurt = tiles(pain, True)
    bank[130:138] = hurt[:8]
    bg.extend(hurt[8:])
    data["hurtTiles"] = [131, 133, 135, 137, 210, 212]
    bg.extend(tiles(picture("PISGA0", 40, 48), True))
    portrait = raster(24, 32)
    portrait.paste(picture("STFST00", 24, 29), (0, 2))
    bg.extend(tiles(portrait, True))


def graphics(out, glyph, patch, texture, heights, masks):
    data = {
        "palettes": [
            0x0F,
            0x00,
            0x10,
            0x31,
            0x0F,
            0x00,
            0x17,
            0x27,
            0x0F,
            0x00,
            0x10,
            0x26,
            0x0F,
            0x00,
            0x0C,
            0x2A,
            0x0F,
            0x06,
            0x17,
            0x37,
            0x0F,
            0x0F,
            0x16,
            0x37,
            0x0F,
            0x0F,
            0x00,
            0x30,
            0x0F,
            0x16,
            0x28,
            0x30,
        ]
    }
    const = {}
    patterns = [bytes(16)] + walls(texture)
    bg = list(dict.fromkeys(patterns))
    wall_ids = [bg.index(tile) for tile in patterns]
    bank = [bytes(16)] * 256
    projection(out, bg, data, const, heights, wall_ids, texture)
    dashboard(bg, data, glyph, patch, masks)
    title(bank, data, glyph, patch)
    sky(bg, data, texture)
    sprites(bg, bank, data, const, patch)
    assert len(bg) == len(bank) == 256
    (out / "tiles.chr").write_bytes(b"".join(bg + bank))
    return data, const
