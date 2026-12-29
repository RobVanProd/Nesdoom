"""Playfield and single-row status strip with an MMC3 bank switch."""

from PIL import Image
import art
from font import glyph


def graphics(out, b, g):
    from portals import worklights
    from portals.surfaces import Atlas, install

    atlas = Atlas(lights=b.lights)
    bg, slots = atlas.bg, atlas.slots
    ui = [bytes(16)]
    data = {}
    art.dashboard(ui, data, glyph, g.wad.patch, g.masks, idle_border=True)
    # R1 holds world tiles during play, then the dashboard below
    # it. Its 2 KiB alternate bank shares the unused tail of the title.
    title = [bytes(16)] * 256
    art.title(title, data, glyph, g.wad.patch, sectors=True, lights=b.lights)
    assert not any(map(any, title[144:]))
    mapping = {0: 0}
    # The end messages show up in the regular playfield.
    keep = set()
    for key in ("winText", "deadText", "restartText"):
        keep.update(data[key])
    for i in sorted(keep - {0}):
        mapping[i] = slots.pop(0)
        assert mapping[i] < 128
        bg[mapping[i]] = ui[i]
    install(atlas, g, b)
    if b.lights:
        worklights.panel_inks(bg, g.panels)
    free = set(range(144, 256))

    def hud_pattern(pattern, split=False):
        # At the IRQ either bank can be sampled for the first scanline.
        if pattern == bytes(16):
            return 0
        preferred = [k for k in sorted(free) if bg[k][0] == bg[k][8] == 0]
        if split:
            assert pattern[0] == pattern[8] == 0
        if split and not preferred:
            k = slots.pop(0)
            assert k < 128
            bg[k] = pattern
        else:
            k = preferred[0] if split else min(free)
            free.remove(k)
            title[k] = pattern
        return k

    # One tile per letter. Leave line 208 black across the bank switch.
    def number(c):
        t = art.raster(8, 8)
        art.text(t, glyph, str(c), 3, 1, 3)
        if b.lights:
            worklights.digits(t)
        return hud_pattern(art.planar(t), True)

    numbers = [number(i) for i in range(10)]
    data["tens"] = [numbers[i // 10] for i in range(100)]
    data["ones"] = [numbers[i % 10] for i in range(100)]
    t = art.raster(256, 8)
    if b.lights:
        worklights.panel(t, b.constants["ENCOUNT"])
    else:
        for x, label in ((18, "HP"), (82, "AM"), (146, "AR")):
            art.text(t, glyph, label, x, 1, 3)
            art.text(t, glyph, ":", x + 9, 1, 3)
        art.text(t, glyph, "K", 195, 1, 3)
        # Two dynamic digits are followed by the fixed total from THINGS.
        art.text(t, glyph, str(b.constants["ENCOUNT"]), 226, 1, 3)
        for y in range(7):
            t.putpixel((219 - y // 2, y + 1), 2)
    row = [hud_pattern(p, True) for p in art.tiles(t)]
    # Sprite zero meets a single black-looking, nonzero pixel on line 217.
    pin = art.raster(8, 8)
    pin.putpixel((0, 1), 1)
    data["dashboard"] = [0] * 64 + row + [0] * 10 + [hud_pattern(art.planar(pin))] + [0] * 21
    assert len(data["dashboard"]) == 128
    del data["icons"]
    for k in ("winText", "deadText", "restartText", "mapScreen"):
        for i in data[k]:
            if i not in mapping:
                mapping[i] = hud_pattern(ui[i])
        data[k] = [mapping[i] for i in data[k]]
    b.constants["HUD_BANK"] = 10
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
    # The cue fits into the final 16 pixels before the scroll mask.
    # Keep B at the same size as the HUD and draw two tiny suffixes.
    for index, shape in enumerate(
        (
            ("0020020", "0020020", "0200200", "2002000", "2002000"),
            ("2220222", "2000202", "2020202", "2020202", "2220222"),
        )
    ):
        t = art.raster(16, 16)
        art.text(t, glyph, "B", 3, 9, 3)
        for y, row in enumerate(shape):
            for x, pixel in enumerate(row):
                t.putpixel((8 + x, 10 + y), int(pixel))
        fixed[38 + 4 * index : 42 + 4 * index] = art.tiles(t, True)
    # Keep the WAD's flash. The slide below is drawn directly in the
    # three inks available to this sprite palette.
    fixed[122:126] = bank[176:180]
    const.pop("PORTRAIT", None)
    const.update(
        ARROW_UP=31,
        ARROW_DIAG=33,
        MARKER=35,
        SIGHT=37,
        DOOR_PROMPT=39,
        EXIT_PROMPT=43,
        PISTOL=63,
        RECOIL=93,
        FLASH=123,
        SMALL=129,
    )
    del data["hurtTiles"]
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
                    if name.startswith("SPOS"):
                        if y < h // 5 and red > green * 1.25 and v > 108:
                            c = 3
                        elif green > 68 and abs(red - blue) < 12:
                            c = 3
                    if b.lights and h > 16:
                        # Three inks in each 8x16 cell. Bring out the folds
                        # in dark trousers, retaining a black outline.
                        if y >= (h - 16):
                            c = 1 + int(val > 29) + int(val > 79)
                        elif y >= 16:
                            c = 1 + int(val > 38) + int(val > 87)
                        if name[4] == "F" and red > 168 and green > 55:
                            c = 3
                elif name.startswith(("MEDI", "STIM")):
                    c = 2 if red > green + 35 else 3 if v > 85 else 1
                else:
                    c = 1 + int(v > 54) + int(v > 151)
                t.putpixel((x, y), c)
        if name[:5] in ("SPOSA", "SPOSC", "SPOSF"):
            # Preserve the eye sockets and jaw when the original
            # face is reduced to three sprite colors. Each pose has
            # a different center in the supplied patch.
            pose = "ACF".index(name[4])
            center = {16: (7, 7, 8), 32: (10, 11, 13), 48: (14, 15, 17)}[h][pose]
            face = {
                16: ["23332", "31313", "13331"],
                32: ["2233322", "2333332", "3113113", "3313133", "1333331", "1313131"],
                48: [
                    "2223333222",
                    "2333333332",
                    "2333333332",
                    "3311331133",
                    "3111331113",
                    "2333113332",
                    "2133333312",
                    "2131313312",
                    "2123333212",
                ],
            }[h]
            for y, row in enumerate(face):
                for i, ink in enumerate(row):
                    x = center + i - len(row) // 2
                    if t.getpixel((x, y)):
                        t.putpixel((x, y), int(ink))
        return art.tiles(t, True)

    for i, name in enumerate(["ARM1A0", "ARM2A0", "CLIPA0", "MEDIA0", "STIMA0", "BAR1A0"]):
        fixed[i * 4 : i * 4 + 4] = picture(name, 16, 16)

    def sidearm(kick):
        if b.lights:
            return worklights.sidearm(g.wad.patch, kick)
        # Half-width rows, from the centered front sight to the grip.
        # Mirror about the middle, with a darker right edge. Recoil
        # moves the body upward into the muzzle flash by four pixels.
        rows = (
            ["1", "3", "121", "123", "123", "123", "123", "122"]
            + ["1223", "1223", "1223", "1223", "1222"]
            + ["13222", "13211", "12111", "11222"]
            + ["131222", "132222", "132222", "131111", "132333"]
            + ["1222222", "1221111", "13222222", "12222222", "112222222", "121111111"]
        )
        if kick:
            rows += ["122222222", "132222222", "1222222222", "1122222222"]
        t = art.raster(40, 48)
        for y, half in enumerate(rows, 48 - len(rows)):
            right = half[::-1]
            if len(half) > 3 and right.endswith("31"):
                right = right[:-2] + "21"
            for x, v in enumerate(half + right, 20 - len(half)):
                t.putpixel((x, y), int(v))
        # trim in actors.inc omits the two outer cells on the last row.
        tiles = art.tiles(t, True)
        assert not any(map(any, tiles[20:22] + tiles[28:30]))
        return tiles

    fixed[62:92] = sidearm(False)
    fixed[92:122] = sidearm(True)
    # One opaque 8 by 16 tile covers the far edge of fine scrolling.
    fixed[126:128] = [b"\xff" * 8 + bytes(8)] * 2
    const["GUTTER"] = 127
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
    data["panelColors"] = [0] * 8
    data["palettes"] = [
        0x0F,
        0x00,
        0x10,
        0x30,  # metal
        0x0F,
        0x00,
        0x17,
        0x27,  # copper
        0x0F,
        0x00,
        0x12,
        0x2C,  # displays and carpet
        0x0F,
        0x00,
        0x1A,
        0x29,  # nukage
        0x0F,
        0x06,
        0x17,
        0x37,
        0x0F,
        0x0B,
        0x2A,
        0x30,
        0x0F,
        0x0F,
        0x10,
        0x30,
        0x0F,
        0x06,
        0x16,
        0x30,
    ]
    if b.lights:
        worklights.finish(data)
        worklights.tables(out, b)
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
