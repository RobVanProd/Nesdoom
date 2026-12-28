"""Put a read-only instrument panel beside the 4x NES video.

The game, its sprites, and the sound all come from sector_capture.py.
The panel uses the state of the page facing the TV, never the future
page being drawn. See docs/VIDEO.md for the exact cut list.
"""

from argparse import ArgumentParser
from functools import lru_cache
import json
from math import cos, sin, pi
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageColor
from capture import COLORS, FPS, SCALE, encode, inputs
from film import font
from sector_capture import HZ, audit, rows_for

# Half-open intervals in the original 60.0988 Hz capture. Preserve whole
# movements, including the ascent, turn and descent in one continuous shot.
CUTS = [(0, 364), (493, 2100), (2962, 3268), (5400, 6160), (6470, 6740), (7440, 7727)]
# First source refresh, diagram, short heading, caption. Keep the opening
# and ending hardware disclosures visible long enough to read at 1x.
SECTIONS = [
    (
        0,
        "config",
        "E1M1 on the NES",
        "A native 6502 engine draws Hangar using\nthe map and art from DOOM1.WAD.",
    ),
    (
        474,
        "stairs",
        "Seven steps up",
        "Each tread is 16 units higher. Watch the\ncamera climb from +32 to +144.",
    ),
    (
        779,
        "lower",
        "Enemies below",
        "The player stands on the third step.\nThe guards to either side are 48 units lower.",
    ),
    (
        1147,
        "higher",
        "Enemies above",
        "Two guards stand on the upper landing.\nYou can hit them from the steps.",
    ),
    (
        1416,
        "armor",
        "Beyond the landing",
        "The armor sits another 24 units up.\nWalk over it, then turn back to the stairs.",
    ),
    (
        1710,
        "overlook",
        "Look back down",
        "The camera stays at +144. Select + Down\nshifts the horizon to reveal the steps.",
    ),
    (
        1890,
        "down",
        "Seven steps down",
        "Gravity brings the player down each step.\nThe camera settles back at +32.",
    ),
    (
        2100,
        "map",
        "Find the first door",
        "Start pauses play and opens the automap.\nThe gold line here traces the actual route.",
    ),
    (
        2554,
        "map",
        "Following the map",
        "The compiler splits 85 sectors into 178\nconvex pieces. The NES projects the walls.",
    ),
    (
        2962,
        "door",
        "The door rises",
        "B raises the door 72 units. The player\nneeds 56 units of clearance to pass.",
    ),
    (
        3268,
        "map",
        "Computer room",
        "A wall or a ledge can block a shot. The NES\nchecks the target at its own depth.",
    ),
    (
        3654,
        "grid",
        "Inside the picture",
        "The CPU projects 32 strips. A tile can hold\ntwo bands, each four pixels high.",
    ),
    (
        4104,
        "config",
        "Inside the cartridge",
        "The MMC3 switches banks and signals\ninterrupts. The NES CPU draws the scene.",
    ),
    (
        4480,
        "map",
        "Under the walkway",
        "This crossing calls the lift across the pool.\nWe’ll call it again to make the ride.",
    ),
    (
        4920,
        "pair",
        "Two more doors",
        "The west door leads outside. Use the\nsouth door to reach the hidden passage.",
    ),
    (
        5400,
        "wall",
        "A wall drops",
        "Crossing line 308 lowers a wall. That opens\nthe route to the base of the lift.",
    ),
    (
        5610,
        "lift",
        "Call the lift",
        "Cross line 195 to lower the deck. It waits\nat −48 while the player runs back.",
    ),
    (
        5813,
        "lift",
        "Ride up 152 units",
        "Back onto the lift and face the guard.\nX, Y and aim stay fixed during the rise.",
    ),
    (
        6160,
        "map",
        "The upper passage",
        "At +104 the player can step off the lift.\nThe low tunnel behind is now blocked.",
    ),
    (
        6470,
        "ledge",
        "Off the ledge",
        "Look down from the passage, then walk\nover the edge. Gravity takes you to −48.",
    ),
    (
        6740,
        "map",
        "Back to the junction",
        "The route loops back to the exit hall.\nThe moving wall stays down.",
    ),
    (
        7215,
        "exitdoor",
        "The final door",
        "The fourth door guards the exit room.\nShoot the guard and find the switch.",
    ),
    (
        7440,
        "end",
        "The exit switch",
        "Press B at the switch to clear Hangar.\nThe longer replay takes on all 29 enemies.",
    ),
]
INK = "#0b0e12"
BG = "#14191f"
DECK = "#202b34"
RIM = "#384855"
GRID = "#28333d"
WHITE = "#f3f1e9"
GRAY = "#b4c2cb"
DIM = "#8699a7"
GOLD = "#ffb747"
CYAN = "#76ebdf"
CORAL = "#ff7861"
BRICK = "#8e4838"
W = 800
H = 1080


def txt(d, x, y, s, size=23, face="label", fill=WHITE, anchor="lt", limit=None):
    f = font(face, size)
    if limit is not None:
        assert f.getlength(s) <= limit, (s, round(f.getlength(s)), limit)
    d.text((x, y), s, fill=fill, font=f, anchor=anchor)


def signed(n):
    return f"+{n}" if n > 0 else str(n).replace("-", "−")


def dash(d, x0, x1, y, c=RIM):
    for x in range(x0, x1, 14):
        d.line((x, y, min(x + 6, x1), y), c, 2)


def label(d, x, y, s, c=GRAY, anchor="lt", size=19):
    txt(d, x, y, s, size, "label", c, anchor)


def surrounds(dest, short):
    surround = Image.new("RGBA", (1120, H), INK)
    d = ImageDraw.Draw(surround)
    d.rectangle((47, 59, 1072, 1020), outline=RIM)
    d.rectangle((48, 60, 1071, 1019), fill=(0, 0, 0, 0))
    for x in (48, 60, 72):
        d.polygon([(x, 40), (x + 7, 40), (x + 15, 19), (x + 8, 19)], GOLD)
    txt(d, 101, 18, "NESDOOM", 29, "title", WHITE)
    title = "E1M1  /  HANGAR"
    txt(d, 234, 20, title, 21, "label", GRAY)
    txt(d, 1072, 20, "NESTOPIA 2.0.0   ·   NTSC   60.10 Hz", 22, "label", WHITE, "rt")
    label(d, 48, 1040, "MMC3  /  MAPPER 4", GOLD, size=21)
    txt(
        d,
        1072,
        1040,
        "512 KiB PRG ROM   ·   16 KiB CHR ROM   ·   8 KiB WRAM",
        21,
        "mono",
        WHITE,
        "rt",
    )
    name = dest / ("shell-cut.png" if short else "shell.png")
    surround.save(name)
    return name


def shell(kind, title, body, short):
    card = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(card)
    d.rectangle((0, 0, 4, H), RIM)
    label(d, 44, 38, "EMULATOR CAPTURE", GOLD, size=23)
    label(d, 756, 38, "HIGHLIGHTS" if short else "UNCUT   /   1×", GRAY, "rt", 22)
    d.line((44, 82, 755, 82), RIM, 2)
    txt(d, 42, 111, title, 78, "title", WHITE, limit=712)
    for j, s in enumerate(body.splitlines()):
        txt(d, 44, 209 + 41 * j, s, 34, "body", WHITE, limit=712)
    d.rectangle((44, 318, 755, 661), INK)
    d.line((44, 318, 755, 318), RIM, 2)
    d.line((44, 661, 755, 661), RIM, 2)
    d.line((44, 785, 755, 785), RIM, 2)
    d.line((44, 970, 755, 970), RIM, 2)
    label(d, 44, 808, "PORT 1", GRAY, size=20)
    label(d, 755, 808, "INPUT REPLAY", GRAY, "rt", 20)
    txt(d, 44, 1008, "github.com/Robvanprod/nesdoom/tree/compact-hud", 18, "label", GRAY, limit=504)
    return card


def controller(d, keys):
    # A direct display of the sample handed to the emulator on this tick.
    def rect(box, bit):
        d.rounded_rectangle(box, 5, fill=GOLD if keys & bit else RIM)

    for bit, a, b in [(1, 1, 0), (2, -1, 0), (4, 0, 1), (8, 0, -1)]:
        x, y = 119 + 37 * a, 898 + 37 * b
        rect((x - 18, y - 18, x + 18, y + 18), bit)
        d.polygon(
            [
                (x + 8 * a, y + 8 * b),
                (x - 4 * a + 7 * b, y - 4 * b - 7 * a),
                (x - 4 * a - 7 * b, y - 4 * b + 7 * a),
            ],
            INK if bit & keys else WHITE,
        )
    d.ellipse((109, 888, 129, 908), DECK)
    for bit, x, s in [(32, 281, "SELECT"), (16, 401, "START")]:
        rect((x - 39, 877, x + 39, 898), bit)
        label(d, x, 916, s, WHITE if keys & bit else GRAY, "mt")
    for bit, x, s in [(64, 562, "B"), (128, 681, "A")]:
        d.ellipse((x - 47, 851, x + 47, 945), INK)
        d.ellipse((x - 37, 861, x + 37, 935), CORAL if keys & bit else "#5a302d", CORAL, 3)
        txt(d, x, 898, s, 36, "bold", INK if keys & bit else "#ffb4a6", "mm")


def metrics(d, items):
    for n, (name, v, c) in enumerate(items):
        x = 46 + 242 * n
        if n:
            d.line((x - 22, 687, x - 22, 758), RIM, 2)
        label(d, x, 688, name, GRAY)
        txt(d, x, 721, str(v), 47, "bold", c, limit=211)


def bar(d, y, left, right, active=False):
    d.line((68, y + 40, 731, y + 40), GRID, 1)
    label(d, 68, y + 5, left, DIM, size=19)
    txt(d, 730, y + 2, right, 26, "bold", CYAN if active else WHITE, "rt", 492)


def configuration(d, rom):
    label(d, 68, 341, "HARDWARE TARGET", GOLD, size=21)
    label(d, 731, 342, "NES 2.0", GRAY, "rt", 20)
    for j, (key, value) in enumerate(
        [
            ("CPU", "Ricoh 2A03   /   1.79 MHz"),
            ("RAM", "2 KiB internal  +  8 KiB on cartridge"),
            ("PPU   2C02", "256 × 240   /   8 sprites per line"),
            ("CARTRIDGE", "MMC3   /   vertical mirroring"),
            ("ROM", "512 KiB program  +  16 KiB graphics"),
        ]
    ):
        bar(d, 383 + j * 44, key, value, j == 0)
    label(d, 68, 619, "ROM SHA-256", DIM)
    txt(d, 732, 619, rom[:20] + "…", 20, "mono", GRAY, "rt")


def grid(d):
    for x in range(68, 734, 35):
        d.line((x, 394, x, 617), DECK)
    for y in range(394, 620, 32):
        d.line((68, y, 732, y), DECK)


def axis(z, low, high):
    return round(610 - 205 * (z - low) / (high - low))


def player(d, x, y, eye, heading=None, enemy=False):
    c = CORAL if enemy else CYAN
    # The scale marks the soles and the camera, with the eye above them.
    d.line((x, eye + 6, x, y - 3), INK, 11)
    d.line((x, eye + 6, x, y - 3), c, 5)
    d.line((x - 12, y - 3, x + 12, y - 3), INK, 8)
    d.line((x - 12, y - 3, x + 12, y - 3), c, 4)
    if enemy:
        d.rectangle((x - 9, eye - 9, x + 9, eye + 8), c)
        d.rectangle((x - 6, eye - 2, x + 6, eye + 2), INK)
    else:
        if heading:
            d.polygon(
                [(x + heading * 12, eye - 6), (x + heading * 24, eye), (x + heading * 12, eye + 6)],
                c,
            )
        d.ellipse((x - 10, eye - 10, x + 10, eye + 10), INK, c, 5)


def steps(d, r, kind):
    grid(d)
    label(d, 68, 342, "SIDE VIEW   /   MAP UNITS", GOLD, size=20)
    label(d, 732, 342, "EYE HEIGHT", CYAN, "rt", 20)

    # A schematic X section through the center of the stairway. Coordinates
    # run west toward the landing. Compress only the long flat approaches.
    def xx(q):
        if q > 136:
            return max(88, round(213 - (q - 136) * 5.5))
        if q >= 112:
            return round(213 + (136 - q) * 61 / 4)
        return min(712, round(579 + (112 - q) * 2.87))

    def yy(z):
        return axis(z, -16, 176)

    outline = [(68, yy(-8))]
    levels = [(136 - 4 * i, 8 + 16 * i) for i in range(7)]
    if kind == "armor":
        levels.append((72, 128))
    for q, z in levels:
        outline.extend([(xx(q), outline[-1][1]), (xx(q), yy(z))])
    outline.append((732, outline[-1][1]))
    d.polygon(outline + [(732, 631), (68, 631)], "#303e49")
    d.line(outline, GOLD, 5)
    xx0 = xx(r["show_x"] / 64)
    feet = yy(r["show_feet"])
    ey = yy(r["show_eye"])
    dash(d, 68, 732, ey, CYAN)
    direction = 1 if 64 <= r["show_yaw"] < 192 else -1
    player(d, xx0, feet, ey, direction)
    label(d, 69, 388, "LOW  −8", GRAY, size=20)
    label(d, 731, 388, "PAD  +128" if kind == "armor" else "TOP  +104", GRAY, "rt", 20)
    if kind == "overlook":
        end = xx0 - 268
        y = ey + round(-r["show_pitch"] * 12)
        d.line((xx0 - 8, ey, end, y), CYAN, 3)
        d.polygon([(end, y), (end + 15, y - 13), (end + 19, y)], CYAN)


def enemies(d, r, low):
    grid(d)
    goal = -8 if low else 104
    targets = [r["id" + i] for i in "01" if r["id" + i] < 29 and r["z" + i] == goal]
    label(d, 68, 342, "FLOOR COMPARISON", GOLD, size=20)
    label(d, 732, 342, "SAME VERTICAL SCALE", GRAY, "rt", 19)

    def y(z):
        return axis(z, -16, 180)

    a = y(r["show_feet"])
    b = y(goal)
    for left, end, level in [(68, 350, a), (448, 732, b)]:
        d.rectangle((left, level, end, 630), DECK)
        d.line((left, level, end, level), GOLD, 5)
    player(d, 209, a, y(r["show_eye"]), 1)
    for j in range(len(targets)):
        player(d, 590 + 38 * (2 * j + 1 - len(targets)), b, y(goal + 40), enemy=True)
    label(d, 209, 391, "PLAYER", CYAN, "mt", 22)
    label(
        d,
        590,
        391,
        (
            ("GUARDS" if len(targets) == 2 else "GUARD")
            if targets
            else "LOW FLOOR" if low else "LANDING"
        ),
        CORAL if targets else GRAY,
        "mt",
        22,
    )
    d.line((393, a, 405, a), WHITE, 3)
    d.line((399, a, 399, b), WHITE, 2)
    d.line((393, b, 405, b), WHITE, 3)
    delta = goal - r["show_feet"]
    txt(d, 399, min(a, b) - 14, signed(delta), 34, "bold", WHITE, "mb")


def stripes(d, rect):
    a, b, c, e = rect
    d.rectangle(rect, GOLD)
    for i in range(a, c - (e - b), 32):
        d.polygon([(i, b), (i + 11, b), (i + 11 + (e - b), e), (i + (e - b), e)], INK)


def slab(d, x, opening):
    y = 608
    bottom = y - int(opening * 2.15)
    d.rectangle((x - 110, 399, x + 110, y), DECK)
    d.rectangle((x - 91, 399, x + 91, y), INK)
    d.rectangle((x - 90, 399, x + 90, bottom), BRICK)
    for iy in range(405, bottom - 27, 21):
        d.line((x - 82, iy, x + 82, iy), CORAL, 2)
    stripes(d, (x - 90, bottom - 17, x + 90, bottom - 1))
    d.line((x - 110, y, x + 110, y), GRAY, 4)


def doors(d, r, kind):
    grid(d)
    if kind == "pair":
        label(d, 68, 342, "DOOR OPENINGS", GOLD, size=20)
        for j, (x, key) in enumerate([(238, "door_2"), (562, "door_3")]):
            val = r[key] + 24
            slab(d, x, val)
            label(d, x, 621, ("WEST" if j == 0 else "SOUTH") + "  " + str(val), WHITE, "mt", 20)
        return
    gap = r["door_1"] if kind == "door" else r["door_4"] + 24
    clear = gap >= 56
    label(d, 68, 342, "SIDE VIEW   /   OPENING", GOLD, size=20)
    label(d, 732, 342, "CLEAR" if clear else "BLOCKED", CYAN if clear else CORAL, "rt", 20)
    slab(d, 476, gap)
    d.line((68, 608, 732, 608), GOLD, 5)
    distance = r["show_x"] / 64 - 290 if kind == "door" else r["show_y"] / 64 - 324
    # The speed differs on the two approaches. Clamp the diagram at its margins.
    x = max(162, min(578, round(476 + distance * 17)))
    player(d, x, 608, 522, 1)
    dash(d, 68, 732, 488)
    txt(d, 70, 472, "56", 24, "label", GRAY, "lb")
    start = 608 - round(gap * 2.15)
    if gap:
        d.line((621, start, 621, 608), CYAN, 3)
        d.line((615, start, 627, start), CYAN, 3)
        d.line((615, 608, 627, 608), CYAN, 3)
    txt(d, 645, min(570, (start + 608) // 2 - 5), str(gap), 44, "bold", CYAN, "lm")


def moving(d, r, kind):
    grid(d)

    def y(z):
        return axis(z, -64, 160)

    if kind == "wall":
        label(d, 68, 342, "SECTOR 59   /   SECRET", GOLD, size=20)
        label(d, 732, 342, "WALL HEIGHT", GRAY, "rt", 20)
        top = y(r["secret"])
        d.rectangle((68, y(-48), 732, 632), DECK)
        d.line((68, y(-48), 732, y(-48)), GOLD, 4)
        d.rectangle((335, top, 465, y(-48)), BRICK)
        stripes(d, (335, top, 465, top + 14))
        dash(d, 68, 732, y(96))
        label(d, 78, y(96) - 10, "+96", GRAY, "lb", 20)
        label(d, 720, y(-48) - 14, "−48", GRAY, "rb", 20)
        txt(d, 482, top - 9, signed(r["secret"]), 31, "bold", WHITE, "lb")
        return
    if kind == "ledge":
        label(d, 68, 342, "SIDE VIEW   /   DROP", GOLD, size=20)
        label(d, 732, 342, "152 UNITS", GRAY, "rt", 20)
        d.polygon(
            [(68, 631), (68, y(104)), (399, y(104)), (399, y(-48)), (732, y(-48)), (732, 631)], DECK
        )
        d.line([(68, y(104)), (399, y(104)), (399, y(-48)), (732, y(-48))], GOLD, 4)
        xx = round(max(197, min(581, 399 + (r["show_y"] / 64 - 132) * 16)))
        player(d, xx, y(r["show_feet"]), y(r["show_eye"]), 1)
        label(d, 82, y(104) - 10, "+104", GRAY, "lb", 20)
        label(d, 726, y(-48) - 14, "−48", GRAY, "rb", 20)
        return
    stage = ("TOP", "LOWERING", "WAITING", "RISING")[r["lift_stage"]]
    label(d, 68, 342, "SECTOR 70   /   LIFT", GOLD, size=20)
    label(d, 732, 342, stage, CYAN, "rt", 20)
    t, b = y(104), y(-48)
    d.rectangle((68, b, 324, 630), DECK)
    d.rectangle((502, t, 732, 630), DECK)
    d.line((68, b, 324, b), GOLD, 4)
    d.line((502, t, 732, t), GOLD, 4)
    dash(d, 68, 502, t)
    dash(d, 324, 732, b)
    label(d, 731, t - 12, "+104", GRAY, "rb", 21)
    label(d, 72, b - 13, "−48", GRAY, "lb", 21)
    z = y(r["lift"])
    d.rectangle((395, z + 14, 432, 636), RIM)
    d.line((405, z + 14, 405, 636), DIM, 4)
    stripes(d, (324, z, 501, z + 17))
    d.line((324, z, 501, z), WHITE, 3)
    if r["show_sector"] == 70:
        x = 413
    elif r["show_sector"] == 58:
        x = round(137 + max(0, min(24, r["show_x"] / 64 - 512)) * 7.2)
    elif r["show_sector"] == 62:
        x = 583
    else:
        x = None
    if x is not None:
        if any(r["id" + j] == 2 and r["z" + j] == -48 for j in "01"):
            player(d, 180, b, y(-8), enemy=True)
        player(
            d, x, y(r["show_feet"]), y(r["show_eye"]), 1 if (r["show_yaw"] + 64) % 256 < 128 else -1
        )


def map_base(build):
    # Read the same polygon index and sector elevations as the cartridge.
    data = (build / "cells.bin").read_bytes()
    const = dict(line.split("=$") for line in (build / "constants.inc").read_text().splitlines())
    bank = (build / "banks.bin").read_bytes()[40960:49152]

    def read(name, i):
        return bank[int(const[name], 16) - 0xA000 + i]

    bitmap = Image.new("RGB", (576, 352), INK)
    px = bitmap.load()
    for i, c in enumerate(data):
        if c == 255:
            continue
        s = read("sectorCell", c)
        z = read("sectorFloor", s)
        color = "#435b68" if z < 32 else "#657886" if z < 39 else "#8399a6"
        if read("sectorFlags", s) & 32:
            color = "#426550"
        if s in (4, 68, 76, 81):
            color = CORAL
        if s == 70:
            color = GOLD
        px[i % 576, i // 576] = ImageColor.getrgb(color)
    return bitmap.resize((480, 293), Image.Resampling.NEAREST)


def map_draw(d, panel, board, trail, r):
    panel.paste(board, (69, 342))
    if len(trail) > 1:
        d.line(trail, GOLD, 3)
    x, y = trail[-1]
    a = r["show_yaw"] * pi / 128
    d.ellipse((x - 10, y - 10, x + 10, y + 10), INK, CYAN, 3)
    d.polygon(
        [(x + 23 * cos(a + da), y + 23 * sin(a + da)) for da in [-0.38, 0, 0.38]] + [(x, y)], CYAN
    )
    label(d, 582, 367, "SECTOR", GRAY, size=20)
    txt(d, 582, 397, str(r["show_sector"]), 48, "bold", WHITE)
    label(d, 582, 467, "HITS", GRAY, size=20)
    txt(d, 582, 496, str(r["show_frags"]), 48, "bold", WHITE)
    label(d, 582, 565, "DOORS", GRAY, size=20)
    txt(d, 582, 595, str(r["show_doors"].bit_count()) + " / 4", 43, "bold", WHITE)


def zoom(d, panel, picture):
    label(d, 68, 342, "8 × 8 PIXEL TILES", GOLD, size=20)
    label(d, 732, 342, "CENTER DETAIL", GRAY, "rt", 20)
    region = picture.crop((64, 80, 192, 128)).resize((640, 240), Image.Resampling.NEAREST)
    panel.paste(region, (80, 388))
    for x in range(80, 721, 40):
        d.line((x, 388, x, 628), GRAY)
    for y in range(388, 629, 40):
        d.line((80, y, 720, y), GRAY)
    d.rectangle((360, 468, 399, 507), outline=GOLD, width=3)
    d.line((360, 488, 399, 488), GOLD, 2)


def finish(d, stats, r):
    label(d, 68, 342, "HANGAR   /   E1M1", GOLD, size=20)
    label(d, 732, 342, "CLEARED" if r["show_mode"] == 2 else "AT THE EXIT", CYAN, "rt", 20)
    for i, (k, v) in enumerate(
        [
            ("PRIMARY RUN", "19 hits   /   4 doors   /   exit"),
            ("GAMEPLAY", f'{stats["play_view_rate"]:.1f} views/s on this route'),
            ("REPLAY", "Controller 1 from power-on"),
            ("EMULATOR", "Nestopia 2.0.0   /   f7f5868"),
            ("PHYSICAL NES", "Awaiting a cartridge test"),
        ]
    ):
        bar(d, 393 + 46 * i, k, v, i == 1)


@lru_cache(maxsize=32)
def controls(pad):
    base = Image.new("RGB", (800, 1080), BG)
    controller(ImageDraw.Draw(base), pad)
    return base.crop((44, 837, 755, 959))


class Film:
    def __init__(self, build, dest, short):
        self.short = short
        self.rows = rows_for(dest)
        self.stats = json.loads((dest / "capture.json").read_text())
        self.base = [shell(k, title, body, short) for _, k, title, body in SECTIONS]
        self.kind = [k for _, k, _, _ in SECTIONS]
        self.map = map_base(build)
        self.trail = []
        self.end = []
        self.pictures = (dest / "raw.rgb").open("rb")
        for r in self.rows:
            x, y = r["show_x"] / 64, r["show_y"] / 64
            point = (69 + round(x * 480 / 576), 342 + round(y * 293 / 352))
            if r["pub"] and (not self.trail or self.trail[-1] != point):
                self.trail.append(point)
            self.end.append(len(self.trail))
        self.saved = None
        self.actions = []
        action = ""
        until = 0
        prev = 0
        # A short written cue stays readable after a one-sample press.
        # The controller graphic itself always uses the current sample.
        for i, r in enumerate(self.rows):
            pad = r["pad"]
            edge = pad & ~prev
            if edge & 16:
                action = "START  /  " + (
                    "PLAY" if not r["pub"] else "RESUME" if r["show_map"] else "MAP"
                )
                until = i + 30
            elif edge & 128:
                action = "A  /  FIRE"
                until = i + 24
            elif edge & 64 and not pad & 15:
                action = "B  /  USE"
                until = i + 36
            elif pad & 32 and pad & 12 and (i >= until or action.startswith("SELECT")):
                action = "SELECT  /  LOOK " + ("UP" if pad & 8 else "DOWN")
                until = i + 12
            self.actions.append(action if i < until else "")
            prev = pad

    def picture(self, i):
        self.pictures.seek(i * 184320)
        return Image.frombytes("RGB", (256, 240), self.pictures.read(184320))

    def frame(self, i):
        sec = max(j for j, (f, *_) in enumerate(SECTIONS) if i >= f)
        kind = self.kind[sec]
        r = self.rows[i]
        key = (sec, r["pub"], r["pad"], r["scroll_x"], i // 15, self.actions[i])
        if self.saved and self.saved[0] == key:
            return self.saved[1]
        p = self.base[sec].copy()
        d = ImageDraw.Draw(p)
        feet, eye = r["show_feet"], r["show_eye"]
        third = ("SECTOR", r["show_sector"], GOLD)
        if kind == "config":
            configuration(d, self.stats["rom_sha256"])
        elif kind in ("stairs", "overlook", "down", "armor"):
            steps(d, r, kind)
            if kind == "overlook":
                third = ("HORIZON", signed(r["show_pitch"] * 8) + " px", GOLD)
            elif kind != "armor":
                third = ("STEP", f"{min(7,max(0,round((feet+8)/16)))} / 7", GOLD)
        elif kind in ("lower", "higher"):
            low = kind == "lower"
            enemies(d, r, low)
            third = ("ENEMY FLOOR", signed(-8 if low else 104), CORAL)
        elif kind == "map":
            map_draw(d, p, self.map, self.trail[: self.end[i]], r)
            third = ("HEALTH", r["show_hp"], GOLD)
        elif kind in ("door", "exitdoor", "pair"):
            doors(d, r, kind)
            if kind != "pair":
                third = ("OPENING", r["door_1"] if kind == "door" else r["door_4"] + 24, GOLD)
        elif kind in ("lift", "wall", "ledge"):
            moving(d, r, kind)
            if kind != "ledge":
                third = (
                    "LIFT" if kind == "lift" else "WALL",
                    signed(r["lift" if kind == "lift" else "secret"]),
                    GOLD,
                )
            else:
                third = ("LANDING", "−48", GOLD)
        elif kind == "grid":
            zoom(d, p, self.picture(i))
            third = ("VIEW", "32 × 25", GOLD)
        elif kind == "end":
            finish(d, self.stats, r)
            third = ("HITS", r["show_frags"], GOLD)
        else:
            raise ValueError(kind)
        blank = "—"
        items = (
            [("FEET", signed(feet), WHITE), ("CAMERA Z", signed(eye), CYAN), third]
            if r["pub"]
            else [("FEET", blank, WHITE), ("CAMERA Z", blank, CYAN), ("SECTOR", blank, GOLD)]
        )
        metrics(d, items)
        if self.actions[i]:
            label(d, 376, 806, self.actions[i], GOLD, "mt", 23)
        p.paste(controls(r["pad"]), (44, 837))
        # Count page flips over a trailing 60-refresh window, sampled
        # four times a second. The console's region clock stays constant.
        at = i // 15 * 15
        if at >= 165 and r["show_mode"] == 1 and not r["show_map"]:
            rate = self.rows[at]["pub"] - self.rows[at - 60]["pub"]
            info = f"{rate} views/s"
        elif r["show_map"]:
            info = "PAUSED"
        elif r["show_mode"] == 2:
            info = "EXIT"
        else:
            info = "BOOT" if not r["pub"] else "PLAY"
        txt(d, 756, 1008, info, 24, "label", CYAN, "rt")
        self.saved = (key, p)
        return p

    def preview(self, dest, i):
        shell = Image.open(surrounds(dest, self.short)).convert("RGB")
        pic = Image.new("RGB", (1920, 1080))
        pic.paste(shell, (0, 0))
        pic.paste(self.picture(i).resize((1024, 960), Image.Resampling.NEAREST), (48, 60))
        pic.paste(self.frame(i), (1120, 0))
        pic.save(dest / f"sample-{i}.png")


def conform(frames, rows):
    """Go from NTSC to 60 Hz without losing any changed pictures or inputs."""
    n = len(frames)
    nominal = {int((i + 0.5) * HZ / 60) for i in range(round(n * 60 / HZ))}
    # A turning view can change at every refresh for a while. Near each
    # nominal drop, remove only a repeated sample in the same shot.
    repeats = {
        i
        for i, (a, b) in enumerate(zip(frames, frames[1:]), 1)
        if b == a + 1 and all(rows[a][k] == rows[b][k] for k in ("full_hash", "pad", "pub"))
    }
    skip = set()
    for k in sorted(set(range(n)) - nominal):
        i = min(repeats, key=lambda j: (abs(j - k), j))
        assert abs(i - k) < 60
        repeats.remove(i)
        skip.add(i)
    return [f for i, f in enumerate(frames) if i not in skip]


def source_for_cut(dest, intervals, n, samples):
    # Concatenate the exact raw emulator frames. Short fades in audio
    # only at edit points prevent clicks. No speed change or interpolation.
    import numpy as np

    output = dest / "cut"
    output.mkdir(exist_ok=True)
    pcm = np.memmap(dest / "sound.s16", dtype="<i2", mode="r").reshape(-1, 2)
    with (dest / "raw.rgb").open("rb") as frames, (output / "raw.rgb").open("wb") as pics, (
        output / "sound.s16"
    ).open("wb") as sound:
        for i in samples:
            frames.seek(i * 184320)
            data = frames.read(184320)
            assert len(data) == 184320
            pics.write(data)
        for a, b in intervals:
            audio = pcm[round(len(pcm) * a / n) : round(len(pcm) * b / n)].copy()
            fade = np.linspace(0, 1, 768).reshape(-1, 1)
            audio[:768] = audio[:768] * fade
            audio[-768:] = audio[-768:] * fade[::-1]
            sound.write(audio.tobytes())
    return output


def render(build, dest, short, reuse):
    stats = audit(build, dest, False)
    film = Film(build, dest, short)
    n = len(film.rows)
    intervals = CUTS if short else [(0, n)]
    assert n == 7727 and n == stats["refreshes"]
    samples = [i for a, b in intervals for i in range(a, b)]
    if short:
        samples = conform(samples, film.rows)
    source = (
        source_for_cut(dest, intervals, n, samples)
        if short and not reuse
        else dest / "cut" if short else dest
    )
    out = dest / ("Nesdoom-heights.mp4" if short else "Nesdoom-explained.mp4")
    # 60 fps delivery for social sites. The uncut file retains every
    # refresh and the program audio at the source rate.
    rate = "60" if short else FPS
    length = len(samples)
    shell = surrounds(dest, short)
    assert (source / "raw.rgb").stat().st_size == length * 184320
    cmd = inputs(source)
    cmd[cmd.index("-framerate") + 1] = rate
    cmd += [
        "-f",
        "rawvideo",
        "-s",
        "800x1080",
        "-pix_fmt",
        "rgb24",
        "-framerate",
        rate,
        "-i",
        "-",
        "-i",
        shell,
        "-filter_complex_threads",
        "2",
        "-filter_complex",
        "[0:v]" + SCALE + ",format=rgb24,pad=1120:1080:48:60[base];"
        "[base][3:v]overlay=0:0:format=rgb[left];"
        "[left][2:v]hstack=shortest=1," + COLORS + "[movie]",
        "-map",
        "[movie]",
        "-map",
        "1:a",
    ]
    cmd += encode(
        "Nesdoom | How the NES handles height in E1M1 | " + ("Highlights" if short else "Uncut"),
        out,
    )
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        saved = None
        for j, i in enumerate(samples):
            p = film.frame(i)
            if p is not saved:
                cached = p.tobytes()
                saved = p
            proc.stdin.write(cached)
            if j % 600 == 0:
                print(out.name, j, "/", length, flush=True)
        proc.stdin.close()
        if proc.wait():
            raise SystemExit("Film encoding failed")
    print(out, flush=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path)
    parser.add_argument("capture_dir", type=Path)
    parser.add_argument("--short", action="store_true")
    parser.add_argument("--reuse-cut", action="store_true")
    parser.add_argument("--preview", nargs="+", type=int)
    args = parser.parse_args()
    if args.preview:
        f = Film(args.build, args.capture_dir, args.short)
        for i in args.preview:
            f.preview(args.capture_dir, i)
    else:
        render(args.build, args.capture_dir, args.short, args.reuse_cut)
