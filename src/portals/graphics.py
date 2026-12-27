"""Two independent 8x4 bands in each tile, with the HUD in unused pairs."""

from PIL import Image
import art
from font import glyph


def worlds():
    # Each 4-pixel band can border any other band. Two-pixel ribs
    # distinguish a riser from floor dither, even at composite resolution.
    strips = [
        ["00000000"] * 4,  # blank
        ["00001000", "00000000", "01000000", "00000000"],  # ceiling
        ["11001100", "00000000", "00110011", "00000000"],  # floor
        ["10001000", "00100010", "10001000", "00100010"],  # slime
        ["11111111"] * 4,  # horizontal tread
        ["11111111", "13333331", "12222221", "00000000"],  # light
        ["11001100"] * 4,  # 8 to 24 unit riser
        ["33333333", "22222222", "11111111", "00000000"],  # leading edge
    ]
    patterns = [bytes(16)] * 256
    slots = []
    for i in range(256):
        a, b = divmod(i, 16)
        if max(a, b) >= len(strips):
            slots.append(i)
        else:
            tile = Image.frombytes(
                "L", (8, 8), bytes(int(c) for row in strips[a] + strips[b] for c in row)
            )
            patterns[i] = art.planar(tile)
    return patterns, slots


def graphics(out, b, g):
    bg, slots = worlds()
    ui = [bytes(16)]
    data = {}
    art.dashboard(ui, data, glyph, g.wad.patch, g.masks, idle_border=True)
    # Keep contiguous slots for the ten two-tile digits.
    slots = slots[-64:] + slots[:-64]
    mapping = [0] + slots[1 : len(ui)]
    assert len(mapping) == len(ui)
    for i, t in enumerate(ui):
        bg[mapping[i]] = t
    # Entire wall tiles can use any unused pattern. Only a boundary
    # shared with a different surface needs the four-pixel band alphabet.
    install_panels(bg, slots[len(ui) :], g, b)
    for k, values in data.items():
        if k != "panelColors":
            data[k] = [mapping[v] for v in values]
    title = [bytes(16)] * 256
    art.title(title, data, glyph, g.wad.patch, sectors=True)
    bank = [bytes(16)] * 256
    extra = [None] * 206
    const = {}
    art.sprites(extra, bank, data, const, g.wad.patch)
    # Two fixed sprite banks for the interface, weapon and items. Each
    # visible enemy gets an independent 1 KiB CHR bank on the next flip.
    fixed = [bytes(16)] * 128
    fixed[24:30] = bank[24:30]
    fixed[30:34] = extra[206:210]
    fixed[34:38] = bank[142:146]
    fixed[38:50] = extra[244:256]
    fixed[50:62] = bank[130:138] + extra[210:214]
    fixed[62:92] = extra[214:244]
    fixed[92:126] = bank[146:180]
    const.update(
        ARROW_UP=31,
        ARROW_DIAG=33,
        MARKER=35,
        SIGHT=37,
        PORTRAIT=39,
        PISTOL=63,
        RECOIL=93,
        FLASH=123,
        SMALL=129,
    )
    data["hurtTiles"] = list(range(51, 63, 2))
    del data["medMob"], data["bigMob"]

    def picture(name, w, h):
        raw = g.wad.patch(name)
        im = raw.resize((w, h), Image.Resampling.LANCZOS)
        t = art.raster(w, h)
        for y in range(h):
            for x in range(w):
                red, green, blue, alpha = im.getpixel((x, y))
                if alpha < 96:
                    continue
                v = max(red, green, blue)
                if name.startswith("TROO"):
                    c = 1 + int(v > 65) + int(v > 130)
                    if red > 120 and green < 60:
                        c = 3
                elif name.startswith("ARM"):
                    c = 1 + int(v > 63) + int(v > 148)
                elif name.startswith(("SPOS", "POSS")):
                    val = 0.3 * red + 0.59 * green + 0.11 * blue
                    c = 1 + int(val > 48) + int(val > 113)
                else:
                    c = 1 + int(v > 54) + int(v > 151)
                t.putpixel((x, y), c)
        return art.tiles(t, True)

    for i, name in enumerate(["ARM1A0", "ARM2A0", "CLIPA0", "MEDIA0", "STIMA0", "BAR1A0"]):
        fixed[i * 4 : i * 4 + 4] = picture(name, 16, 16)
    assert len(fixed) == 128
    actors = []
    for kind in ("SPOS", "POSS", "TROO"):
        for pose in ("A1", "C1"):
            sheet = []
            for w, h in ((16, 16), (24, 32), (32, 48)):
                sheet += picture(kind + pose, w, h)
            if pose == "A1":
                sheet += picture(kind + "F1", 32, 48)
            else:
                sheet += picture(kind + "F1", 16, 16)
                sheet += picture(kind + "F1", 24, 32)
                sheet += picture(kind + "I0", 16, 16)
                sheet += picture(kind + "K0", 16, 16)
            assert len(sheet) == 64
            actors += sheet
    b.constants.update(const)
    data["palettes"] = [
        15,
        0,
        16,
        48,
        15,
        0,
        23,
        39,
        15,
        0,
        16,
        38,
        15,
        0,
        28,
        42,
        15,
        6,
        23,
        55,
        15,
        6,
        22,
        55,
        15,
        15,
        0,
        48,
        15,
        22,
        40,
        48,
    ]
    for k, values in data.items():
        b.put(5, k, values)
    chrdata = b"".join(bg + fixed + actors[:128] + title + actors[128:])
    assert len(chrdata) == 16384
    (out / "tiles.chr").write_bytes(chrdata)


TEXTURES = [
    "STARTAN3",
    "BROWN1",
    "COMPSTA1",
    "BIGDOOR2",
    "SUPPORT2",
    "SW1STRTN",
    "STARG3",
    "BROWNGRN",
    "LITE3",
    "COMPUTE2",
    "EXITDOOR",
    "DOORTRAK",
    "TEKWALL1",
    "STARGR1",
    "STARTAN1",
    "COMPTILE",
]


def install_panels(bg, slots, g, b):
    ids = {}

    def register(t):
        if t not in ids:
            if t not in bg:
                bg[slots.pop()] = t
            ids[t] = bg.index(t)
        return ids[t]

    columns = art.walls(g.wad.texture)
    panels = []
    for k in range(4):
        panels.append(
            [[register(columns[24 * k + 12 * u + r]) for r in range(6)] for u in range(2)]
        )
    for name in ("SUPPORT2", "SW1STRTN", "LITE3", "DOORTRAK"):
        im = g.wad.texture(name).resize((16, 48), Image.Resampling.LANCZOS).convert("L")
        values = sorted(im.tobytes())
        a, z = values[30], values[-30]
        tiles = []
        for u in range(2):
            ids_ = []
            for band in range(6):
                tile = art.raster(8, 8)
                for y in range(8):
                    for x in range(8):
                        px = x + 8 * u
                        v = (im.getpixel((px, y + 8 * band)) - a) / max(1, z - a)
                        color = 0 if v < 0.09 else 1 if v < 0.47 else 2 if v < 0.91 else 3
                        if name == "SUPPORT2":
                            color = 0 if px in (0, 15) else 1 if v < 0.48 else 2
                            if y == 0 and band in (1, 5):
                                color = 0
                            if y == 1 and band == 1:
                                color = 3
                        if name == "SW1STRTN" and band in (2, 3) and 3 <= px <= 12:
                            color = 0 if px in (3, 12) or y == 7 else 3 if band == 2 else 1
                        if name == "LITE3":
                            color = 0 if px in (0, 15) else (1, 0, 2, 3, 3, 3, 2, 0)[y]
                        if name == "DOORTRAK":
                            color = (0, 1, 1, 2, 1, 0, 0, 0)[px % 8]
                        tile.putpixel((x, y), color)
                ids_.append(register(art.planar(tile)))
            tiles.append(ids_)
        panels.append(tiles)
    g.panels = panels
    # The remaining slots contain the flats and a compact SKY1 panorama.
    flat = []
    lut = {}
    art.flats(flat, lut, g.wad.texture)
    flat_ids = [register(t) for t in flat]
    b.add(31, 0x1A00, [flat_ids[i] for i in lut["floorlut"]])
    b.add(31, 0x1B00, [flat_ids[i] for i in lut["slimeLut"]])
    n = len(slots)
    sky = [bytes(16)] * (206 - n)
    art.sky(sky, lut, g.wad.texture)
    sky_ids = [register(t) for t in sky[206 - n :]]
    b.add(
        31,
        0x1C00,
        [
            sky_ids[lut["sky" + str(min(7, max(0, row - 13)))][x] - (206 - n)]
            for x in range(32)
            for row in range(32)
        ],
    )
    print("sky patterns", n, "free slots", len(slots))
    # A quarter-turn offset in the heading table gives the Y coordinate.
    # Sample at the center of the first tile and step across the row.
    from math import pi, sin, cos

    for row in range(6, 32):
        d = 2 * 40 * 20 / max(1, row - 10.5)
        start = []
        delta = []
        for j in range(128):
            a = j * pi / 64
            du = round(-d * sin(a) / 20)
            start.append(round(d * cos(a) - du * 15.5))
            delta.append(du)
        b.add(31, (row - 6) * 256, start + delta)


def sheets(b, g):
    """Four strips by sixteen projected scales per material."""
    from math import sin, pi

    phase = []
    for q in range(32, 96):
        d = 2 ** (q / 10) / 1.28
        for i in range(-64, 64):
            phase.append(round(d * sin(i * pi / 128)))
    b.add(58, 0, phase)

    # Rows within a profile repeat at a 128-unit interval. Changing eye
    # height scrolls the start pointer instead of regenerating the wall.
    periods = [min(86, round(128 * 5 * 1.28 / 2 ** ((32 + scale * 4) / 10))) for scale in range(16)]
    assert all(0 < period <= 86 for period in periods)
    b.phase = [10 + round(dz * n / 16) % n for dz in range(16) for n in periods]
    for family in range(8):
        dest = []
        for n in periods:
            row = 128 / n
            for side in range(2):
                for tile in range(128):
                    height = (40 - (tile - 20.5) * row) % 128
                    if family in (3, 5):
                        band = min(5, max(0, int((80 - height) * 6 / 80)))
                    elif min(height, 128 - height) < row / 2:
                        band = 5
                    elif abs(height - 72) < row / 2:
                        band = 0
                    elif abs(height - 32) < row / 2:
                        band = 3
                    elif abs(height - 56) < row / 2 and row <= 21:
                        band = 2
                    elif 32 < height < 72:
                        band = 1
                    else:
                        band = 4
                    dest.append(g.panels[family][side][band])
        b.add([4, 59, 60, 61][family // 2], 4096 * (family % 2), dest)
