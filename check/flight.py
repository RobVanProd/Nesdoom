"""Film Hangar Lights from NTSC Nestopia callbacks, with annotations outside the PPU.

Use check/gallery.py --keep for the four landing replays, and capture
check/inputs/demo.pad as demo.{rgb,csv,s16,log} in the same directory.
See docs/FLIGHT.md for the exact commands. No save states or video filters.
"""

import argparse
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from circuit import require
from gallery import buttons, verify
from hangar import staircase
from profiler import HZ, read_rows

TV = Fraction(HZ).limit_denominator(10000)
SAMPLE_RATE = 48000
# Source refreshes use zero-based, half-open intervals. All camera changes
# within either staircase, the door crossing and lift ride are continuous.
SCENES = [
    ("tap", 1388, 1721, "Hangar Lights", "Select + B switches the lamps during combat.", "lamp"),
    ("demo", 360, 785, "Climb the first flight", "The camera rises with the floor.", "stairs"),
    (
        "demo",
        785,
        1100,
        "Look over the ledge",
        "The guard is 48 map units below the player.",
        "guard",
    ),
    (
        "demo",
        1100,
        1395,
        "Guards on the landing",
        "The upper floor is 112 units above the lobby.",
        "guard",
    ),
    ("demo", 1395, 1720, "Pick up the armor", "The armor sits on a raised pedestal.", "stairs"),
    ("demo", 1720, 1890, "Look back down", "Tilt changes while the player stands still.", "pitch"),
    (
        "demo",
        1890,
        2200,
        "Descend both flights",
        "The player returns to the lower floor.",
        "stairs",
    ),
    ("demo", 2890, 3230, "Raise the door", "Press B and walk under the striped edge.", "door"),
    (
        "demo",
        3230,
        3520,
        "Through the computer room",
        "Walk through the opening and fire at the guards.",
        "fight",
    ),
    (
        "demo",
        4600,
        4920,
        "Along the toxic pool",
        "The walkway and liquid have different heights.",
        "guard",
    ),
    ("demo", 5730, 6190, "Ride the lift", "The platform climbs 152 units with the player.", "lift"),
]
DARK, RULE = "#101419", "#313942"
WHITE, DUST, HOT, COOL = "#f6f4ee", "#bbc4ce", "#ffb044", "#86e0d3"
FONTS = Path("/usr/share/fonts/truetype")
TYPE = {
    "label": "dejavu/DejaVuSansMono-Bold.ttf",
    "title": "open-sans/OpenSans-ExtraBold.ttf",
    "body": "open-sans/OpenSans-Semibold.ttf",
}


@lru_cache(None)
def font(style, size):
    return ImageFont.truetype(str(FONTS / TYPE[style]), size)


def text(d, x, y, s, size, color=WHITE, face="label", anchor="lm", limit=None):
    f = font(face, size)
    while limit and d.textlength(s, font=f) > limit:
        size -= 1
        f = font(face, size)
    d.text((x, y), s, fill=color, font=f, anchor=anchor)


class Run:
    def __init__(self, folder, name):
        prefix = folder / name
        log = prefix.with_suffix(".log").read_text()
        require("NTSC=1 60.0988" in log and "core=Nestopia 2.0.0 f7f5868" in log, name)
        self.rows = read_rows(prefix.with_suffix(".csv"))
        keys = (
            (Path(__file__).parent / "inputs/demo.pad").read_bytes()
            if name == "demo"
            else buttons(name)
        )
        require(bytes(v["pad"] for v in self.rows) == keys, "unexpected controller input")
        require(all(r["frame"] == i for i, r in enumerate(self.rows)), "dropped callback")
        self.images = np.memmap(prefix.with_suffix(".rgb"), np.uint8, "r").reshape(-1, 240, 256, 3)
        self.pcm = np.memmap(prefix.with_suffix(".s16"), "<i2", "r").reshape(-1, 2)
        require(len(self.images) == len(keys), "video length")
        require(abs(len(self.pcm) - samples(len(keys))) < 480, "audio length")
        if name == "demo":
            staircase(self.rows)

    def paste(self, im, index, x, y, zoom):
        # Nearest-neighbor integer enlargement of the complete callback.
        frame = Image.fromarray(self.images[index])
        im.paste(frame.resize((256 * zoom, 240 * zoom), Image.Resampling.NEAREST), (x, y))


def samples(count):
    return round(count * SAMPLE_RATE / TV)


def stats(r, focus):
    enemy = next((r["z" + k] for k in "01" if r["id" + k] < 29), None)
    player = [("FEET", r["show_feet"]), ("EYE", r["show_eye"])]
    if focus in ("lamp", "fight"):
        return [("HEALTH", r["show_hp"]), ("AMMO", r["show_ammo"]), ("KILLS", r["show_frags"])]
    if focus == "door":
        return [("OPENING", r["door_1"]), ("EYE", r["show_eye"]), ("SECTOR", r["show_sector"])]
    third = {
        "guard": ("ENEMY", enemy),
        "stairs": ("SECTOR", r["show_sector"]),
        "lift": ("LIFT", r["lift"]),
        "pitch": ("TILT", r["show_pitch"]),
    }
    return player + [third[focus]]


def controller(d, value, x, y):
    # Highlight the actual controller sample, even during a repeated TV page.
    for mask, u, v in [(8, 0, -1), (4, 0, 1), (2, -1, 0), (1, 1, 0), (0, 0, 0)]:
        a, b = x + u * 24, y + v * 24
        d.rectangle((a - 11, b - 11, a + 11, b + 11), HOT if value & mask else "#46515d")
    for i, key in enumerate(["B", "A"]):
        a = x + 146 + 53 * i
        active = value & (64 << i)
        d.ellipse((a - 21, y - 21, a + 21, y + 21), HOT if active else RULE)
        text(d, a, y, key, 23, DARK if active else DUST, anchor="mm")
    for i, key in enumerate(["SEL", "STA"]):
        b = y - 16 + 32 * i
        active = value & (32 >> i)
        d.rounded_rectangle((x + 52, b - 12, x + 107, b + 12), 5, HOT if active else RULE)
        text(d, x + 80, b, key, 17, DARK if active else DUST, anchor="mm")


@lru_cache(None)
def panel(chapter):
    name, start, stop, title, note, focus = SCENES[chapter]
    im = Image.new("RGB", (768, 1024), DARK)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 767, 5), RULE)
    text(d, 24, 34, "NESDOOM  /  E1M1", 23, HOT)
    text(
        d,
        744,
        34,
        "HANGAR LIGHTS   %02d / %02d" % (chapter + 1, len(SCENES)),
        20,
        DUST,
        anchor="rm",
    )
    text(d, 22, 79, title, 43, WHITE, "title", limit=724)
    text(d, 24, 853, note, 27, WHITE, "body", limit=720)
    d.line((24, 882, 744, 882), RULE, 2)
    d.line((24, 977, 744, 977), RULE, 2)
    text(d, 24, 999, "NESTOPIA 2.0.0  /  NTSC  /  MMC3", 18, DUST)
    text(d, 744, 999, "512K PRG  16K CHR  8K WRAM", 18, DUST, anchor="rm")
    return im


def portrait(run, index, chapter):
    im = panel(chapter).copy()
    d = ImageDraw.Draw(im)
    _, start, stop, _, _, focus = SCENES[chapter]
    d.rectangle((0, 0, round(767 * (index - start + 1) / (stop - start)), 5), HOT)
    run.paste(im, index, 0, 110, 3)
    r = run.rows[index]
    for j, (name, value) in enumerate(stats(r, focus)):
        x = 24 + j * 147
        text(d, x, 907, name, 20, DUST)
        text(d, x, 947, "—" if value is None else str(value), 39, COOL if j == 2 else WHITE)
    controller(d, r["pad"], 519, 929)
    return im


# Each replay pair has an identical input prefix. Pause on a real frame for
# inspection, always labeling that hold. Only the left recording is audible.
PAIRS = (
    ("control", "off", 1330, 1620, 1500, 100, "One lamp switch", "LAMPS ON", "LAMPS OFF"),
    ("tap", "pacifist", 1410, 1721, 1710, 145, "One pistol shot", "PRESS A", "NO SHOT"),
)


def side_by_side(runs, index, pair, still):
    a, b, start, stop, freeze, extra, headline, left, right = PAIRS[pair]
    im = Image.new("RGB", (1280, 720), DARK)
    d = ImageDraw.Draw(im)
    text(d, 56, 30, "NESDOOM  /  HANGAR LIGHTS", 22, HOT)
    phase = "PAUSED AT FRAME " if still else "FRAME "
    text(d, 1224, 30, phase + str(index), 22, COOL if still else DUST, anchor="rm")
    text(d, 54, 78, headline, 46, face="title")
    tick = 1635 if pair else 1422
    button = "A" if pair else "Select + B"
    caption = f"Only {button} at frame {tick} differs between the two runs."
    text(d, 1224, 77, caption, 26, DUST, "body", anchor="rm", limit=720)
    for name, label, x in [(a, left, 60), (b, right, 708)]:
        r = runs[name]
        color = DUST if index < tick else COOL if name == a else HOT
        d.rectangle((x, 114, x + 511, 150), RULE)
        text(d, x + 256, 131, label if index >= tick else "SAME INPUT", 23, color, anchor="mm")
        r.paste(im, index, x, 151, 2)
        if pair:
            s = r.rows[index]
            value = "HP %d     AMMO %d     KILLS %d" % (
                s["show_hp"],
                s["show_ammo"],
                s["show_frags"],
            )
        else:
            value = (
                ("No buttons at frame 1422" if name == a else "Select + B for one refresh")
                if index >= tick
                else "Approaching the upper landing"
            )
        text(d, x + 256, 647, value, 25, color, anchor="mm", limit=512)
    d.line((60, 675, 1219, 675), RULE, 2)
    text(d, 60, 698, "NESTOPIA  /  NTSC  /  MMC3", 19, DUST)
    text(d, 1220, 698, "SAME ROM    •    TWO POWER-ON REPLAYS", 19, DUST, anchor="rm")
    return im


def sequence(runs, pair):
    if pair:
        for n, (_, _, start, stop, freeze, extra, *_) in enumerate(PAIRS):
            for index in range(start, stop):
                yield side_by_side(runs, index, n, False)
                if index == freeze:
                    frame = side_by_side(runs, index, n, True)
                    for _ in range(extra):
                        yield frame
    else:
        for n, (name, start, stop, *_) in enumerate(SCENES):
            for index in range(start, stop):
                yield portrait(runs[name], index, n)


def sound(runs, pair):
    # Preserve one contiguous piece of audio through adjacent cuts.
    parts = []
    if pair:
        for a, _, start, stop, freeze, extra, *_ in PAIRS:
            parts.extend([(a, start, freeze + 1), (None, 0, extra), (a, freeze + 1, stop)])
    else:
        for name, start, stop, *_ in SCENES:
            if parts and parts[-1][0] == name and parts[-1][2] == start:
                parts[-1] = (name, parts[-1][1], stop)
            else:
                parts.append((name, start, stop))
    length = 0
    for name, start, stop in parts:
        count = samples(length + stop - start) - samples(length)
        piece = np.zeros((count, 2), dtype="<i2")
        if name:
            pcm = runs[name].pcm[samples(start) : samples(start) + count]
            piece[: len(pcm)] = pcm
            fade = min(180, len(pcm) // 2)
            ramp = np.linspace(0.0, 1.0, fade)[:, None]
            piece[:fade] = (piece[:fade] * ramp).astype("<i2")
            tail = piece[len(pcm) - fade : len(pcm)]
            tail[:] = (tail * ramp[::-1]).astype("<i2")
        length += stop - start
        yield piece


def make(folder, output, pair=False):
    verify(folder, folder)
    names = ["tap", "pacifist", "control", "off"] if pair else ["demo", "tap"]
    runs = {k: Run(folder, k) for k in names}
    size = "1280x720" if pair else "768x1024"
    with TemporaryDirectory() as d:
        track = Path(d) / "track.s16"
        with track.open("wb") as f:
            for piece in sound(runs, pair):
                f.write(piece.tobytes())
        command = [
            "ffmpeg",
            "-nostdin",
            "-y",
            "-v",
            "error",
            "-filter_threads",
            "1",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-framerate",
            str(TV),
            "-s",
            size,
            "-i",
            "pipe:0",
            "-f",
            "s16le",
            "-ac",
            "2",
            "-ar",
            str(SAMPLE_RATE),
            "-i",
            str(track),
            # The phone cut uses standard 60 Hz timestamps. No optical flow
            # or blended frames. The uncut recording retains all callbacks.
            "-vf",
            "fps=60,scale=out_color_matrix=bt709,setsar=1,format=yuv420p",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-threads",
            "2",
            "-crf",
            "16",
            "-maxrate",
            "12M",
            "-bufsize",
            "20M",
            "-g",
            "120",
            "-profile:v",
            "main",
            "-level:v",
            "4.0",
            "-colorspace",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-c:a",
            "aac",
            "-b:a",
            "144k",
            "-movflags",
            "+faststart",
            "-metadata",
            "title=NESDOOM | Hangar Lights | " + ("Two inputs" if pair else "The stair test"),
            str(output),
        ]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as enc:
            for i, im in enumerate(sequence(runs, pair), 1):
                enc.stdin.write(im.tobytes())
            enc.stdin.close()
            if enc.wait() != 0:
                raise RuntimeError("ffmpeg failed")
        require(track.stat().st_size == 4 * samples(i), "sound length")
        print(output, i, "source refreshes", round(i / HZ, 3), "seconds")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--pair", action="store_true", help="render the two side-by-side comparisons"
    )
    make(**vars(parser.parse_args()))
