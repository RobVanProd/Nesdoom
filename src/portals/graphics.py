"""Two independent 8x4 bands in each tile, with the HUD in unused pairs."""

from PIL import Image
import art
from font import glyph


def graphics(out, b, g):
    from portals.surfaces import Atlas, install

    atlas = Atlas()
    bg, slots = atlas.bg, atlas.slots
    ui = [bytes(16)]
    data = {}
    art.dashboard(ui, data, glyph, g.wad.patch, g.masks, idle_border=True)
    # R1 holds world tiles during play, then the dashboard below
    # it. Its 2 KiB alternate bank shares the unused tail of the title.
    title = [bytes(16)] * 256
    art.title(title, data, glyph, g.wad.patch, sectors=True)
    assert not any(map(any, title[144:]))
    mapping = {0: 0}
    # End messages use the play bank. The upper left rule also has to
    # survive a pattern prefetch before the dashboard IRQ takes effect.
    keep = set(data["dashboard"][:16])
    for key in ("winText", "deadText", "restartText"):
        keep.update(data[key])
    for i in sorted(keep - {0}):
        mapping[i] = slots.pop(0)
        assert mapping[i] < 128
        bg[mapping[i]] = ui[i]
    install(atlas, g, b)
    # Digit pairs are read by number and number+1. Their first scanline
    # is black in *both* R1 banks, including the two bitplanes of each
    # tile. This makes the top line independent of CPU interrupt latency.
    free = set(range(144, 256))
    for i in data["ones"][:10]:
        j = next(k for k in sorted(free) if k + 1 in free and bg[k][0] == bg[k][8] == 0)
        assert ui[i][0] == ui[i][8] == 0
        free.difference_update([j, j + 1])
        mapping[i], mapping[i + 1] = j, j + 1
    for i in range(1, len(ui)):
        if i not in mapping:
            mapping[i] = min(free)
            free.remove(mapping[i])
        if mapping[i] >= 128:
            title[mapping[i]] = ui[i]
    for k in (
        "dashboard",
        "tens",
        "ones",
        "icons",
        "winText",
        "deadText",
        "restartText",
        "mapScreen",
    ):
        data[k] = [mapping[v] for v in data[k]]
    first_line = data["dashboard"][:32] + data["icons"][::4] + data["icons"][1::4]
    for i in first_line:
        tile = (bg if i < 128 else title)[i]
        assert tile[0] == tile[8] == 0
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
                    if name.startswith("SPOS"):
                        if y < h // 5 and red > green * 1.25 and v > 108:
                            c = 3
                        elif green > 68 and abs(red - blue) < 12:
                            c = 3
                elif name.startswith(("MEDI", "STIM")):
                    c = 2 if red > green + 35 else 3 if v > 85 else 1
                elif name.startswith("PISG"):
                    val = 0.3 * red + 0.59 * green + 0.11 * blue
                    if y < 21:
                        c = 1 + int(val > 25) + int(val > 88)
                    else:
                        c = 1 + int(val > 60) + int(val > 134)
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
        if name.startswith("PISG"):
            # Keep the muzzle centered. Its smaller silhouette leaves
            # the floor and the base of a low door in view.
            pistol = art.raster(40, 48)
            pistol.paste(t, ((40 - w) // 2, 48 - h))
            t = pistol
        return art.tiles(t, True)

    for i, name in enumerate(["ARM1A0", "ARM2A0", "CLIPA0", "MEDIA0", "STIMA0", "BAR1A0"]):
        fixed[i * 4 : i * 4 + 4] = picture(name, 16, 16)
    fixed[62:92] = picture("PISGA0", 24, 36)
    fixed[92:122] = picture("PISGB0", 24, 37)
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
        0x00,
        0x30,
        0x0F,
        0x06,
        0x16,
        0x30,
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
