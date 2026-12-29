"""Vertical proof clip of the moving shadow using the two Vault lamp recordings.

The first part runs in real time with NES sound. The inspection plates are
explicitly paused. All markers are confined to the magnified floor sample.
"""

from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess

import numpy as np
from PIL import Image, ImageDraw

from circuit import require
from film import font, FG, DIM, RULE, BG, ARC, HANGAR, HZ
from profiler import read_rows

RATE = 30
START, STOP = 120, 752
COUNT = round((STOP - START) * RATE / HZ)


def record(light, dark):
    def load(stem):
        data = np.memmap(stem.with_suffix(".rgb"), "uint8", "r").reshape(
            -1, 240, 256, 3
        )
        table = read_rows(stem.with_suffix(".csv"))
        require(len(table) == len(data) == 1311, "Use the Vault lamp test")
        return data, table

    on, l = load(light)
    off, d = load(dark)
    # Match the entire control picture, not just an isolated floor patch.
    frames = (224, 226)
    require(np.array_equal(off[224], off[226]), "camera or actors changed")
    data = {}
    masks = []
    for n in frames:
        for k in (
            "show_x",
            "show_y",
            "show_eye",
            "show_yaw",
            "show_pitch",
            "id0",
            "id1",
            "z0",
            "z1",
            "show_hp",
            "show_frags",
        ):
            require(l[224][k] == l[n][k] == d[n][k], f"unaligned {k}")
        delta = (on[n, 128:160].astype(int) - off[n, 128:160]).sum(axis=2)
        mask = delta < 0
        masks.append(mask)
        y, x = np.where(mask)
        require(
            len(x) == 63 and min(x) > 16 and max(x) < 232, "unexpected floor shadow"
        )
        data[n] = dict(
            dark_pixels=len(x),
            x_bounds=[int(x.min()), int(x.max())],
            y_bounds=[128 + int(y.min()), 128 + int(y.max())],
            bright_pixels=int((delta > 0).sum()),
            mean_bright_x=round(float(np.where(delta > 0)[1].mean()), 2),
            changed_full_screen=int(np.any(on[n] != off[n], axis=2).sum()),
        )
    require(
        np.array_equal(np.roll(masks[0], 8, axis=1), masks[1]), "shadow changed shape"
    )
    require(
        data[226]["mean_bright_x"] < data[224]["mean_bright_x"],
        "lamp did not move left",
    )
    require(all(np.array_equal(on[i], off[i]) for i in range(328, 400)), "off state")
    return (
        on,
        off,
        dict(
            frames=data, identical_unlit=True, shadow_shift_x=8, floor_rows=[128, 159]
        ),
    )


def frame(a, b, n, plate=0, marked=False):
    capture = b[n] if plate == 3 else a[n]
    screen = Image.fromarray(capture)
    result = Image.new("RGB", (720, 1280), BG)
    draw = ImageDraw.Draw(result)

    def label(x, y, msg, size, ink=FG, kind="b", anchor="lm"):
        f = font(kind, size)
        left, top, right, bottom = draw.textbbox((x, y), msg, font=f, anchor=anchor)
        require(
            19 <= left and right < 702 and 0 <= top < bottom < 1280,
            (msg, left, top, right, bottom),
        )
        draw.text((x, y), msg, font=f, fill=ink, anchor=anchor)

    def copy(box, y, scale):
        patch = screen.crop(box)
        require(patch.width * scale == 720, "width")
        result.paste(
            patch.resize((720, patch.height * scale), Image.Resampling.NEAREST), (0, y)
        )

    kind = "PAUSED" if plate else "REPLAY"
    label(32, 35, "ARC FAULT   /   VAULT", 21, HANGAR, "m")
    label(688, 35, "NTSC NES   ·   MMC3", 21, DIM, "m", "rm")
    label(32, 95, "The 63-pixel shadow", 54)
    copy((8, 8, 248, 216), 144, 3)
    top = 128 + round(24 * max(0, min(1, (n - 425) / 150)))
    if plate:
        top = 120
    label(
        32,
        800,
        "SHADOW HIGHLIGHT   ×5" if marked else "FLOOR DETAIL   ×5",
        21,
        HANGAR if marked else FG,
        "m",
    )
    label(688, 800, f"{kind}   /   {n:04}", 21, ARC if plate else HANGAR, "m", "rm")
    copy((56, top, 200, top + 40), 830, 5)
    if plate in (1, 2):
        if marked:
            delta = (a[n, 128:160].astype(int) - b[n, 128:160]).sum(axis=2)
            for y0, x0 in zip(*np.where(delta < 0)):
                x1, y1 = (int(x0) - 56) * 5, 830 + (128 + int(y0) - top) * 5
                draw.rectangle((x1, y1, x1 + 4, y1 + 4), fill=HANGAR)
        x = (114 - 56) * 5 + (40 if plate == 2 else 0)
        # In the detail panel only. Both brackets are outside the changed pixels.
        for i in (x - 8, x + 102):
            sign = 1 if i < x else -1
            draw.line(
                [(i + 9 * sign, 902), (i, 902), (i, 952), (i + 9 * sign, 952)],
                fill=ARC,
                width=3,
            )
        if plate == 2:
            draw.line([(x + 17, 974), (x + 47, 974)], fill=ARC, width=3)
            draw.polygon([(x + 47, 968), (x + 47, 980), (x + 57, 974)], fill=ARC)
    if plate == 1:
        line1 = "A shadow in 63 pixels"
        lines = (
            "With the lamp on the right, 63 floor",
            "pixels go dark under the sentry.",
        )
    elif plate == 2:
        line1 = "One tile to the right"
        lines = (
            "The lamp moved left. Every dark dot",
            "shifted eight pixels the other way.",
        )
    elif plate == 3:
        line1 = "Control run  ·  Lamp off"
        lines = (
            "With the light off, refreshes 224 and 226",
            "match at every pixel on the screen.",
        )
        label(688, 995, "224 = 226", 21, FG, "m", "rm")
    elif n < 226:
        line1 = "Watch above the barrel"
        lines = ("The sentry casts a small shadow", "next to the pool of light.")
    elif n < 328:
        line1 = "Switch lamps"
        lines = ("The light moves to the left.", "The shadow slides to the right.")
    elif n < 400:
        line1 = "Lights off"
        lines = ("Both patterns disappear.",)
    elif n < 522:
        line1 = "Move through the room"
        lines = ("The shadow follows the sentry.",)
    elif n < 592:
        line1 = "Fire"
        lines = ("The sentry uses sprites.", "The shadow uses background tiles.")
    else:
        line1 = "The target is gone"
        lines = (
            "The pool of light returns on its own.",
            "Next, compare two paused views.",
        )
    label(32, 1080, line1, 39, ARC if plate else FG)
    for y, line in zip((1137, 1176), lines):
        label(32, y, line, 30, FG, "r")
    draw.line([(32, 1221), (688, 1221)], fill=RULE, width=2)
    label(32, 1250, "NESTOPIA 2.0   /   EMULATED", 18, DIM, "m")
    label(688, 1250, "6502  +  PPU", 18, DIM, "m", "rm")
    return result


def make(light, dark, destination, inspect):
    on, off, report = record(light, dark)
    print(json.dumps(report, indent=2), flush=True)
    if inspect:
        destination.mkdir(parents=True, exist_ok=True)
        for n, plate in [
            (180, 0),
            (226, 0),
            (338, 0),
            (500, 0),
            (554, 0),
            (712, 0),
            (224, 1),
            (226, 2),
            (224, 3),
        ]:
            frame(on, off, n, plate).save(destination / f"frame-{plate}-{n}.png")
        return
    audio = np.fromfile(light.with_suffix(".s16"), "<i2").reshape(-1, 2)
    require(abs(len(audio) - 48000 * 1311 / HZ) < 1800, "audio length")
    plates = [(224, 1, 112), (226, 2, 116), (224, 3, 106)]
    size = COUNT + sum(reps for _, _, reps in plates)
    soundtrack = np.zeros((size * 1600, 2), "<i2")
    pos = round(START * len(audio) / 1311)
    soundtrack[: COUNT * 1600] = audio[pos : pos + COUNT * 1600]
    with TemporaryDirectory() as tmp:
        pcm = Path(tmp) / "audio.s16"
        soundtrack.tofile(pcm)
        cmd = [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pixel_format",
            "rgb24",
            "-video_size",
            "720x1280",
            "-framerate",
            "30",
            "-i",
            "-",
            "-f",
            "s16le",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-i",
            str(pcm),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-profile:v",
            "baseline",
            "-level:v",
            "3.1",
            "-threads",
            "2",
            "-preset",
            "fast",
            "-crf",
            "15",
            "-g",
            "30",
            "-maxrate",
            "8500k",
            "-bufsize",
            "10000k",
            "-c:a",
            "aac",
            "-b:a",
            "144k",
            "-movflags",
            "+faststart",
            str(destination),
        ]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as p:
            for j in range(COUNT):
                n = START + round(j * HZ / RATE)
                p.stdin.write(frame(on, off, n).tobytes())
            for n, plate, reps in plates:
                raw = frame(on, off, n, plate).tobytes()
                for i in range(reps):
                    if i == 40 and plate < 3:
                        raw = frame(on, off, n, plate, True).tobytes()
                    p.stdin.write(raw)
            p.stdin.close()
            require(p.wait() == 0, "FFmpeg error")


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for arg in ("light", "dark", "destination"):
        p.add_argument(arg, type=Path)
    p.add_argument("--inspect", action="store_true")
    make(**vars(p.parse_args()))
