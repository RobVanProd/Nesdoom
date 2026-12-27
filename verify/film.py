"""Optional 1080p presentation of a checked capture, plus explanatory graphics.

All graphics here live outside the native video area. FFmpeg places the
unmodified 256x240 source at 4x nearest-neighbor scale in the left pane.
"""

from argparse import ArgumentParser
from functools import lru_cache
from math import cos, sin, pi
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

from capture import FPS, SCALE, COLORS, audit, inputs, encode
from raycheck import Inspector

CHAPTERS = [
    (
        0,
        "Hangar in 6502 assembly",
        "The left side is an uncut emulator replay of DOOM’s first level, rebuilt for the NES. The diagram follows the game’s RAM.",
    ),
    (
        395,
        "From 16 to 32 wall rays",
        "The old build repeated each strip twice. Now each orange ray selects its own eight-pixel strip. Together they fill the screen.",
    ),
    (
        855,
        "From WAD to cartridge",
        "A build tool flattens Hangar into a 75 × 47 grid and reduces its art to NES colors. Start opens the in-game map.",
    ),
    (
        1345,
        "Two refreshes per view",
        "One background page stays visible while the NES fills the other, 16 columns at a time. They swap 30.05 times a second.",
    ),
    (
        1776,
        "An early start on tile writes",
        "A hidden sprite marks the bottom of the HUD. The NES turns off the picture there so tile writes can start before vertical blank.",
    ),
    (
        2212,
        "Eight sprites per scanline",
        "Two guards can share a row with the sight. Guards stay in place. The game checks aim, range and wall depth as you move.",
    ),
    (
        2660,
        "A 1.79 MHz CPU",
        "Each ray stops at a wall or after 20 grid crossings. Lookup tables turn the result into a wall height without division.",
    ),
    (
        3110,
        "The sky and floor move",
        "Turning scrolls the mountain panorama. Walking shifts the floor samples. Both the sky and the green pools come from the WAD.",
    ),
    (
        3565,
        "40 KiB on a plain cartridge",
        "Code, level data and tables share 32 KiB. Tiles use 8 KiB. The game needs no extra RAM or processor on the cartridge.",
    ),
    (
        4020,
        "NES controller and audio",
        "The NES reads controller 1 every refresh. A pulse channel and noise generate the gunshots, impacts and door sounds.",
    ),
    (
        4460,
        "Verified in three emulators",
        "The same inputs clear Hangar in Nestopia, Mesen and FCEUmm with 12 frags and 67 HP. Physical NES testing is still pending.",
    ),
]

PAPER = "#f1eee5"
SUB = "#b6bfca"
INK = "#0d1014"
PANEL = "#151a20"
EDGE = "#35424c"
ORANGE = "#ffb347"
CYAN = "#55dfd1"
RED = "#ff6655"
FONTS = {
    "label": "DejaVuSansMono-Bold.ttf",
    "mono": "DejaVuSansMono.ttf",
    "bold": "LiberationSans-Bold.ttf",
    "body": "LiberationSans-Regular.ttf",
    "title": "NimbusSansNarrow-Bold.otf",
}


@lru_cache(None)
def font(face, size):
    try:
        return ImageFont.truetype(FONTS[face], size)
    except OSError:
        if face == "title":
            return font("bold", int(size * 0.85))
        raise


def typeset(d, x, y, text, size, face="label", color=PAPER, anchor="lt"):
    d.text((x, y), text, font=font(face, size), fill=color, anchor=anchor)


def surround(dest):
    # Transparent opening for a 4x nearest-neighbor NES picture.
    shell = Image.new("RGBA", (1120, 1080), INK)
    d = ImageDraw.Draw(shell)
    d.rectangle((47, 59, 1072, 1020), outline=EDGE)
    d.rectangle((48, 60, 1071, 1019), fill=(0, 0, 0, 0))
    d.rectangle((48, 22, 59, 37), fill=ORANGE)
    typeset(d, 76, 21, "NES OUTPUT   /   NESTOPIA", 21)
    typeset(d, 1072, 21, "NTSC   60.10 Hz    •    256 × 240", 20, "mono", SUB, "rt")
    typeset(d, 48, 1041, "NROM-256    /    MAPPER 0", 20, "label", SUB)
    typeset(d, 1072, 1041, "github.com/Robvanprod/nesdoom", 20, "mono", SUB, "rt")
    shell.save(dest / "surround.png")


def controller(d, mask):
    # Buttons show exactly the sample handed to the core this refresh.
    def button(box, bit, color):
        d.rounded_rectangle(box, radius=7, fill=color if mask & bit else "#303943")

    for bit, dx, dy in [(1, 1, 0), (2, -1, 0), (4, 0, 1), (8, 0, -1)]:
        x, y = 123 + dx * 38, 694 + dy * 38
        button((x - 18, y - 18, x + 18, y + 18), bit, ORANGE)
        d.polygon(
            [
                (x + dx * 8, y + dy * 8),
                (x - dx * 5 + dy * 7, y - dy * 5 + dx * 7),
                (x - dx * 5 - dy * 7, y - dy * 5 - dx * 7),
            ],
            fill=INK if mask & bit else SUB,
        )
    d.ellipse((114, 685, 132, 703), fill=EDGE)
    for bit, x, s in [(32, 280, "SELECT"), (16, 394, "START")]:
        button((x - 36, 670, x + 36, 692), bit, ORANGE)
        typeset(d, x, 710, s, 18, "label", PAPER if mask & bit else SUB, "mt")
    for bit, x, s in [(64, 564, "B"), (128, 683, "A")]:
        d.ellipse((x - 44, 650, x + 44, 738), fill=INK)
        d.ellipse(
            (x - 36, 658, x + 36, 730),
            fill=RED if mask & bit else "#522f32",
            outline=RED if mask & bit else "#a44c49",
            width=3,
        )
        typeset(d, x, 694, s, 34, "bold", INK if mask & bit else "#ffb7a5", "mm")


def map_board(inspector):
    # The outline and door groups use the exact cell bytes in PRG ROM.
    board = Image.new("RGB", (675, 423), INK)
    d = ImageDraw.Draw(board)
    for x in range(4, 675, 18):
        for y in range(4, 423, 18):
            d.point((x, y), fill="#38464b")
    for x in range(75):
        for y in range(47):
            cell = inspector.world[64 * x + y]
            if 128 <= cell < 192:
                continue
            xx, yy = 9 * x, 9 * y
            c = "#20433e" if cell & 32 else "#2e404c" if cell & 64 and cell < 128 else "#34404a"
            d.rectangle((xx, yy, xx + 8, yy + 8), fill=c)
            for i, p in [
                (1, (0, 8, 8, 8)),
                (-1, (0, 0, 8, 0)),
                (64, (8, 0, 8, 8)),
                (-64, (0, 0, 0, 8)),
            ]:
                if 128 <= inspector.world[64 * x + y + i] < 192:
                    d.line((xx + p[0], yy + p[1], xx + p[2], yy + p[3]), fill="#8495a3")
    return board


def draw_map(d, inspector, view, doors):
    def pixel(pair):
        return (round(62 + 9 * pair[0]), round(151 + 9 * pair[1]))

    live = view.live if view else bytes([1] * 12)
    for x, y, index in doors:
        if view and view.state["doors"] & (1 << index):
            continue
        u, v = pixel((x + 0.5, y + 0.5))
        d.rectangle((u - 3, v - 4, u + 3, v + 4), fill=CYAN)
    if view:
        origin = pixel(view.camera)
        for i, end in enumerate(view.ends):
            dest = pixel(end)
            d.line((origin, dest), fill="#bb8135" if 0 < i < 31 else ORANGE, width=1)
            x, y = dest
            d.rectangle((x - 1, y - 1, x + 1, y + 1), fill=ORANGE)
    for alive, pair in zip(live, inspector.enemies):
        if alive:
            x, y = pixel(pair)
            d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=RED, outline=INK, width=2)
    if view:
        angle = view.state["yaw"] * pi / 128
        x, y = origin
        d.ellipse((x - 8, y - 8, x + 8, y + 8), fill=PAPER, outline=INK, width=3)
        d.polygon(
            [(x + 12 * cos(angle + t), y + 12 * sin(angle + t)) for t in (0, 2.38, -2.38)],
            fill=ORANGE,
        )


def panel(i):
    base = Image.new("RGB", (800, 1080), PANEL)
    d = ImageDraw.Draw(base)
    typeset(d, 61, 38, "NESDOOM", 77, "title")
    typeset(d, 740, 65, "E1M1  /  HANGAR", 24, "label", ORANGE, "rt")
    typeset(d, 62, 116, "RAY DIAGRAM", 19, "label", SUB)
    for x, color, title in [(337, ORANGE, "RAY"), (454, RED, "GUARD"), (607, CYAN, "DOOR")]:
        d.rectangle((x, 119, x + 10, 129), fill=color)
        typeset(d, x + 21, 116, title, 18, "mono", SUB)
    d.line((62, 593, 737, 593), fill=EDGE, width=1)
    typeset(d, 62, 613, "PORT 1  /  CONTROLLER REPLAY", 18, "label", SUB)
    d.line((62, 779, 737, 779), fill=EDGE, width=2)
    _, title, body = CHAPTERS[i]
    typeset(d, 62, 810, f"{i+1:02}   /   {len(CHAPTERS):02}", 19, "label", ORANGE)
    typeset(d, 62, 854, title, 45, "bold")
    assert font("bold", 45).getlength(title) <= 676, title
    line = ""
    y = 921
    for word in body.split() + [""]:
        if not word or font("body", 32).getlength(line + " " + word) > 675:
            typeset(d, 62, y, line, 32, "body", SUB)
            y += 39
            line = ""
        line = (line + " " + word).strip()
    assert y <= 1077, (title, y)
    return base


class Film:
    def __init__(self, inspector):
        self.inspector = inspector
        self.bases = [panel(i) for i in range(len(CHAPTERS))]
        self.doors = [
            (i // 64, i % 64, cell & 7) for i, cell in enumerate(inspector.world) if cell >= 192
        ]
        board = map_board(inspector)
        for b in self.bases:
            b.paste(board, (62, 151))

    def frame(self, i):
        chapter = max(n for n, (start, _, _) in enumerate(CHAPTERS) if i >= start)
        p = self.bases[chapter].copy()
        d = ImageDraw.Draw(p)
        draw_map(d, self.inspector, self.inspector.frames[i], self.doors)
        count = len(self.inspector.rows)
        typeset(d, 738, 613, f"FRAME {i+1:04} / {count}", 18, "mono", SUB, "rt")
        controller(d, self.inspector.rows[i]["pad"])
        d.rectangle((62, 778, 62 + round(675 * (i + 1) / count), 780), fill=ORANGE)
        return p


def render(build, dest):
    audit(build, dest)
    inspector = Inspector(build)
    inspector.inspect(dest)
    surround(dest)
    film = Film(inspector)
    cmd = inputs(dest) + [
        "-f",
        "rawvideo",
        "-s",
        "800x1080",
        "-pix_fmt",
        "rgb24",
        "-framerate",
        FPS,
        "-i",
        "-",
        "-i",
        dest / "surround.png",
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
        "How Nesdoom draws Hangar on a mapper 0 NES cartridge", dest / "Inside-Nesdoom.mp4"
    )
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as process:
        for i in range(len(inspector.rows)):
            process.stdin.write(film.frame(i).tobytes())
        process.stdin.close()
        if process.wait():
            raise SystemExit("FFmpeg failed")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path)
    parser.add_argument("capture_dir", type=Path)
    args = parser.parse_args()
    render(args.build, args.capture_dir)
