"""Cut native NTSC Nestopia captures with the player and cartridge data alongside.

Each capture stem has .csv .rgb and .s16 companions from verify/headless.c.
Video on the left is exactly 3x original pixels before encoding. No in-game overlays.
"""

import argparse
import csv
from functools import lru_cache
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HZ = 60.0988139
# [start, stop), in the source controller movie. No speed changes.
CUTS = [
    (
        "light",
        120,
        425,
        "Switch the light",
        "Watch the blue pool on the floor.\nSelect + B moves the lamp, switches\nit off, then brings it back.",
        "lamp",
    ),
    (
        "light",
        425,
        688,
        "Moving shadows",
        "The CPU places a shadow using\nthe lamp and sentry positions.\nWatch it vanish after the shot.",
        "fight",
    ),
    (
        "full",
        100,
        628,
        "Two elevations",
        "The blue sentry starts on the left,\n12 units above the red one. The\nreadout follows the blue sentry.",
        "guard",
    ),
    (
        "full",
        716,
        1135,
        "Three steps",
        "Walk up, turn around and look\ndown. The eye rises with the floor.\nLooking down changes only tilt.",
        "stairs",
    ),
    (
        "full",
        1694,
        2041,
        "Rising shutter",
        "The relay unlocks the door. B lifts\nthe shutter. Walk underneath and\nthe shutter closes behind you.",
        "door",
    ),
    (
        "full",
        4050,
        4448,
        "Ride the lift",
        "The platform raises the player to\nthe relay in bay 3, then returns to\nthe lower level.",
        "lift",
    ),
    (
        "full",
        4448,
        4758,
        "Back down",
        "Ride up again, then step off as\nthe lift comes down. Watch the\nfloor and eye heights change.",
        "lift",
    ),
    (
        "full",
        19700,
        20199,
        "Bay 12 exit",
        "All 12 bays in the complete replay\nheld one view every two refreshes.\nThat is 30.05 views per second.",
        "finish",
    ),
    (
        "hangar",
        115,
        465,
        "Inside Hangar",
        "A separate 6502 cartridge uses\nconverted E1M1 sectors. Its view\nrate varies with the scene.",
        "stairs",
    ),
    (
        "hangar",
        465,
        875,
        "The first flight",
        "Follow the steps from the lobby.\nFloor and eye heights here use\nthe original map units.",
        "stairs",
    ),
    (
        "hangar",
        875,
        1180,
        "At the turn",
        "Watch the vertical tilt while aiming.\nThe view shifts vertically, but\nthe eye stays at 80.",
        "stairs",
    ),
    (
        "hangar",
        1180,
        1524,
        "Higher ground",
        "The guards on the upper landing\nstand at 104. The next platform\nrises to 128.",
        "enemy",
    ),
    (
        "hangar",
        1524,
        1790,
        "Turn around",
        "From the high platform, turn back\ntoward the stairs and the lobby\nbelow.",
        "stairs",
    ),
    (
        "hangar",
        1790,
        2110,
        "Look down",
        "Tilt down to see the lower floor.\nWatch the camera level out on\nthe walk back down.",
        "stairs",
    ),
    (
        "hangar",
        2955,
        3350,
        "Door sector 4",
        "The door rises in eight-unit steps.\nWatch the next room appear as\nthe gap opens.",
        "door",
    ),
    (
        "hangar",
        5565,
        5860,
        "Call the lift",
        "The floor of sector 70 descends\nfrom 104 to −48. Wait for it to\nreach the bottom.",
        "lift",
    ),
    (
        "hangar",
        5860,
        6250,
        "A 152-unit ride",
        "Step onto the platform. As it rises,\nthe enemy below drops out of view.\nThe player reaches the upper hall.",
        "lift",
    ),
]
FG = "#f5f6f3"
DIM = "#a9bac9"
ARC = "#ffb56d"
HANGAR = "#62e0c6"
BG = "#10161d"
BLOCK = "#1d2834"
RULE = "#354453"
FONTS = Path("/usr/share/fonts/truetype")


@lru_cache(maxsize=None)
def font(f, size):
    path = {
        "m": "dejavu/DejaVuSansMono-Bold",
        "b": "liberation/LiberationSans-Bold",
        "r": "liberation/LiberationSans-Regular",
    }[f]
    return ImageFont.truetype(str(FONTS / (path + ".ttf")), size)


def words(d, x, y, t, n, color=FG, kind="b", anchor="lm"):
    f = font(kind, n)
    b = d.textbbox((x, y), t, font=f, anchor=anchor)
    if not (0 <= b[0] and b[2] <= 508):
        raise ValueError((b, t))
    d.text((x, y), t, font=f, fill=color, anchor=anchor)


def still(i):
    key, start, stop, title, desc, mode = CUTS[i]
    arc = key != "hangar"
    team = ARC if arc else HANGAR
    p = Image.new("RGB", (512, 720), BG)
    d = ImageDraw.Draw(p)
    d.rectangle((0, 0, 4, 719), team)
    words(
        d,
        31,
        41,
        "ARC FAULT   /   VAULT" if arc else "NESDOOM   /   E1M1",
        22,
        team,
        "m",
    )
    words(d, 482, 41, f"{i+1:02} / {len(CUTS)}", 18, DIM, "m", "rm")
    d.line((31, 73, 481, 73), fill=RULE, width=2)
    words(d, 31, 122, title, 47)
    for j, t in enumerate(desc.splitlines()):
        words(d, 32, 183 + j * 34, t, 26, FG, "r")
    d.line((31, 292, 481, 292), fill=RULE, width=2)
    words(d, 31, 325, "DISPLAYED VIEW", 19, team, "m")
    words(d, 31, 469, "CONTROLLER  1", 19, team, "m")
    d.line((31, 569, 481, 569), fill=RULE, width=2)
    words(d, 31, 602, "Nestopia f7f5868    ·    NTSC NES    ·    MMC3", 21, FG)
    words(d, 31, 640, "1.79 MHz    /    2 KiB RAM + 8 KiB cart RAM", 21, DIM, "r")
    words(
        d,
        31,
        674,
        "512 KiB PRG    /    "
        + ("128" if arc else "16")
        + " KiB CHR    /    256 × 240",
        21,
        DIM,
        "r",
    )
    return p


def values(key, mode, n, v):
    arc = key != "hangar"
    factor = 8 if arc else 1

    def z(name):
        return v[name] // factor

    floor = ("Floor", z("show_feet"))
    eye = ("Eye", z("show_eye"))
    up = [z("z" + str(k)) for k in (0, 1) if v["id" + str(k)] < 128]
    blue = z("z1") if v["id1"] == 1 else "—"
    if mode == "lamp":
        return [
            (
                "Lamp",
                (
                    "1"
                    if n < 226 or 400 <= n < 522
                    else "2" if n < 328 or n >= 522 else "Off"
                ),
            ),
            floor,
            eye,
        ]
    if mode == "guard":
        return [floor, eye, ("Blue", blue)]
    if mode == "enemy":
        return [floor, eye, ("Guard", min(up) if up else "—")]
    if mode in ("fight", "finish"):
        return [
            ("Bay", v["show_sector"]),
            ("KOs", v["show_frags"]),
            ("Health", v["show_hp"]),
        ]
    if mode == "door":
        return [
            ("Door", z("door_1") + (32 if arc else 0)),
            floor,
            ("Bay" if arc else "Sector", v["show_sector"]),
        ]
    if mode == "lift":
        return [("Lift", z("lift") + (32 if arc else 0)), floor, eye]
    return [floor, eye, ("Tilt", v["show_pitch"])]


def panel(base, i, n, row):
    key, begin, end, _, _, mode = CUTS[i]
    team = HANGAR if key == "hangar" else ARC
    p = base.copy()
    d = ImageDraw.Draw(p)
    t = f"#{row['pub']:05}"
    words(d, 482, 325, t, 20, FG, "m", "rm")
    for j, (s, v) in enumerate(values(key, mode, n, row)):
        x = 31 + 155 * j
        d.rounded_rectangle((x, 352, x + 139, 432), radius=6, fill=BLOCK)
        words(d, x + 69, 372, s.upper(), 17, DIM, "m", "mm")
        words(d, x + 69, 406, str(v), 32, FG, "m", "mm")
    words(d, 482, 469, "TV " + f"{n:05}", 18, DIM, "m", "rm")
    x = 31
    for mask, name, width in [
        (2, "←", 45),
        (8, "↑", 45),
        (4, "↓", 45),
        (1, "→", 45),
        (32, "SEL", 59),
        (16, "START", 79),
        (64, "B", 45),
        (128, "A", 45),
    ]:
        on = mask & row["pad"]
        d.rounded_rectangle(
            (x, 495, x + width - 1, 540), radius=6, fill=team if on else BLOCK
        )
        words(
            d,
            x + width // 2,
            518,
            name,
            24 if width < 59 else 18,
            BG if on else DIM,
            "m",
            "mm",
        )
        x += width + 6
    d.rectangle((6, 714, 511, 719), RULE)
    d.rectangle((6, 714, 6 + int(505 * (n - begin + 1) / (end - begin)), 719), team)
    return p


def read(stem):
    with stem.with_suffix(".csv").open() as data:
        rows = [
            {k: int(v) for k, v in r.items() if "hash" not in k}
            for r in csv.DictReader(data)
        ]
    frames = np.memmap(stem.with_suffix(".rgb"), "u1", "r").reshape((-1, 240, 256, 3))
    samples = np.memmap(stem.with_suffix(".s16"), "<i2", "r").reshape((-1, 2))
    assert len(rows) == len(frames)
    # Nestopia's reset refresh is about 65 samples shorter than later ones.
    offset = len(samples) - round(len(rows) * 48000 / HZ)
    assert abs(offset) < 128
    return rows, frames, samples


def main(light, full, hangar, output, inspect=False):
    source = {
        s: read(p) for s, p in [("light", light), ("full", full), ("hangar", hangar)]
    }
    slides = [still(i) for i in range(len(CUTS))]
    output.parent.mkdir(exist_ok=True, parents=True)
    rgb = np.empty((720, 1280, 3), np.uint8)

    def view(i, n):
        key = CUTS[i][0]
        rows, frames, _ = source[key]
        rgb[:, :768].reshape(240, 3, 256, 3, 3)[...] = frames[n, :, None, :, None, :]
        rgb[:, 768:] = np.asarray(panel(slides[i], i, n, rows[n]))
        return rgb

    if inspect:
        for i, (_, a, b, *_) in enumerate(CUTS):
            Image.fromarray(view(i, (a + b) // 2)).save(
                output.with_name(f"shot-{i:02}.png")
            )
        return
    with TemporaryDirectory() as tmp:
        audio = Path(tmp) / "cut.pcm"
        with audio.open("wb") as f:
            elapsed = 0
            for key, a, b, title, *_ in CUTS:
                print(
                    f"{elapsed/HZ:7.3f}  {key:6s}  {a:5d}  {b:5d}  {title}", flush=True
                )
                _, frames, samples = source[key]
                start = (
                    round(a * 48000 / HZ)
                    + len(samples)
                    - round(len(frames) * 48000 / HZ)
                )
                length = round((elapsed + b - a) * 48000 / HZ) - round(
                    elapsed * 48000 / HZ
                )
                segment = source[key][2][start : start + length].copy()
                # Short ramps at cuts keep the DAC from clicking.
                ramp = np.linspace(0, 1, 128)[:, None]
                segment[:128] = segment[:128] * ramp
                segment[-128:] = segment[-128:] * ramp[::-1]
                assert length - 1 <= len(segment) <= length
                f.write(segment.tobytes())
                elapsed += b - a
        cmd = [
            "ffmpeg",
            "-loglevel",
            "error",
            "-nostdin",
            "-y",
            "-filter_threads",
            "1",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            "1280x720",
            "-framerate",
            "60099/1000",
            "-i",
            "-",
            "-f",
            "s16le",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-i",
            str(audio),
            "-vf",
            "fps=60,scale=1280:720:out_color_matrix=bt709:out_range=tv,format=yuv420p",
            "-c:v",
            "libx264",
            "-profile:v",
            "high",
            "-level",
            "4.1",
            "-preset",
            "veryfast",
            "-threads",
            "3",
            "-g",
            "120",
            "-crf",
            "16",
            "-colorspace",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-c:a",
            "aac",
            "-b:a",
            "160k",
            "-movflags",
            "+faststart",
            "-metadata",
            "title=Arc Fault and Nesdoom | NTSC NES | Controller replays in Nestopia",
            str(output),
        ]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
            for i, (_, a, b, *_) in enumerate(CUTS):
                for n in range(a, b):
                    encoder.stdin.write(view(i, n))
            encoder.stdin.close()
            if encoder.wait():
                raise RuntimeError("ffmpeg failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for p in ("light", "full", "hangar", "output"):
        parser.add_argument(p, type=Path)
    parser.add_argument("--inspect", action="store_true")
    main(**vars(parser.parse_args()))
