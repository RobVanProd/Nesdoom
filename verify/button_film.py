"""Side-by-side excerpt from the two NTSC controller tests in one_button.py."""

from argparse import ArgumentParser
import csv
import json
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image, ImageDraw

from capture import digest, encode, COLORS
from film import font
from one_button import inputs
from sector_capture import HZ

WIDTH, HEIGHT = 1152, 864
LEFT, RIGHT, TOP = 48, 592, 172
BG, INK, SUB = "#0b111a", "#f2f5f8", "#acbfd4"
AMBER, MINT, LINE = "#fcbc69", "#55e1cb", "#2e4155"
NAMES = ("closed", "open")


def label(d, x, y, text, size=22, color=INK, face="bold", anchor="lt"):
    d.text((x, y), text, font=font(face, size), fill=color, anchor=anchor)


def caption(i):
    if i < -190:
        return "The same ROM starts from power-on in both windows."
    if i < 0:
        return "Both controllers follow the same route to the first door."
    if i < 94:
        return "At poll 1,155 only the right controller taps B. Every later input matches."
    if i < 213:
        return "Both players walk forward. The closed door blocks the player on the left."
    if i < 305:
        return "Both fire once. Only the player inside the room hits a guard."
    return "Try either route or take control yourself. The ROM reads controller 1."


def layout(i, poll, rows, pictures, rom):
    img = Image.new("RGB", (WIDTH, HEIGHT), BG)
    d = ImageDraw.Draw(img)
    label(d, LEFT, 27, "NESDOOM    /    E1M1    +    HANGAR", 20, MINT, "label")
    label(d, WIDTH - LEFT, 27, "NTSC   /   MMC3   /   NESTOPIA 2.0", 20, SUB, "label", "rt")
    label(d, LEFT - 2, 65, "One button changes the outcome", 46)
    label(d, WIDTH - LEFT, 81, f"POLL  {i + 1:>4} / {len(rows[0])}", 21, INK, "label", "rt")
    for j, (x, color, title) in enumerate(
        ((LEFT, AMBER, "No button at the door"), (RIGHT, MINT, "B for one poll"))
    ):
        r = rows[j][i]
        d.rectangle((x, 132, x + 5, 155), fill=color)
        label(d, x + 18, 133, title, 26, color)
        if i >= poll:
            label(d, x + 512, 136, "00" if j == 0 else "40", 20, color, "label", "rt")
            label(d, x + 467, 136, "HEX AT 1,155", 18, SUB, "mono", "rt")
        d.rectangle((x - 1, TOP - 1, x + 512, TOP + 480), outline=LINE)
        img.paste(
            Image.fromarray(pictures[j][i]).resize((512, 480), Image.Resampling.NEAREST), (x, TOP)
        )
        for dx, name, key in (
            (0, "DOOR GAP", "door_1"),
            (210, "SECTOR", "show_sector"),
            (398, "KILLS", "show_frags"),
        ):
            label(d, x + dx, 678, name, 20, SUB, "label")
            label(
                d,
                x + dx + {"door_1": 120, "show_sector": 94, "show_frags": 77}[key],
                674,
                r[key],
                29,
                color,
            )
    first = poll - 421

    def pos(k):
        return int(LEFT + (WIDTH - LEFT * 2) * (k - first) / (len(rows[0]) - first - 1))

    d.rectangle((LEFT, 725, WIDTH - LEFT, 729), fill=LINE)
    d.rectangle((LEFT, 725, pos(i), 729), fill=MINT if i >= poll else SUB)
    d.rectangle((pos(poll) - 2, 718, pos(poll) + 2, 736), fill=AMBER)
    label(d, LEFT, 756, caption(i - poll), 28)
    label(d, LEFT, 815, "PORT 1     /     TWO RUNS     /     ONE BIT CHANGED", 18, SUB, "label")
    label(d, WIDTH - LEFT, 815, "ROM SHA-256   " + rom[:16], 18, SUB, "mono", "rt")
    return img


def render(d, dest):
    stats = json.loads((d / "one-button.json").read_text())
    poll, pads = inputs()
    assert stats["region"] == "NTSC" and stats["changed_poll_zero_based"] == poll
    assert next(iter(stats["cores"])).startswith("Nestopia 2.0")
    n = len(pads["open"])
    rows, pictures = [], []
    for name in NAMES:
        with (d / (name + "-0.csv")).open() as f:
            rows.append(list(csv.DictReader(f)))
        assert bytes(int(r["pad"]) for r in rows[-1]) == pads[name]
        pictures.append(
            np.memmap(d / (name + "-0.rgb"), dtype="u1", mode="r").reshape(n, 240, 256, 3)
        )
    first = next(iter(stats["cores"].values()))["first_different_picture"]
    assert np.array_equal(pictures[0][:first], pictures[1][:first])
    assert not np.array_equal(pictures[0][first], pictures[1][first])
    # Use an uninterrupted excerpt, audio from the right. Select real
    # video callbacks nearest each 30 Hz sample. Include the B press.
    start = poll - 421
    ids = [start + round(i * HZ / 30) for i in range(int((n - start) * 30 / HZ))]
    assert len(ids) and poll in ids
    audio = np.memmap(d / "open-0.s16", dtype="<i2", mode="r").reshape(-1, 2)
    assert abs(len(audio) / 48000 - n / HZ) < 0.01

    def draw(i):
        return layout(i, poll, rows, pictures, stats["rom_sha256"])

    worst = encode_windows(
        dest,
        "Nesdoom | One button changes the outcome",
        ids,
        pictures,
        draw,
        audio,
        start,
        d / "excerpt.s16",
    )
    draw(poll + 200).save(dest.with_suffix(".png"))
    report = dict(
        name=dest.name,
        sha256=digest(dest),
        rom_sha256=stats["rom_sha256"],
        frames_per_window=len(ids),
        hz=30,
        source_range=[ids[0], ids[-1]],
        audio="open",
        worst_frame_mean_rgb_error=[round(v, 4) for v in worst],
    )
    dest.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
    print(report)


def encode_windows(dest, title, ids, pictures, draw, audio, start, audio_path):
    """Encode two synchronized 2x windows. Decode and check every frame of both."""
    at = round(start / HZ * 48000)
    audio[at : at + 1600 * len(ids)].tofile(audio_path)
    args = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-s",
        f"{WIDTH}x{HEIGHT}",
        "-pix_fmt",
        "rgb24",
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
        audio_path,
        "-vf",
        COLORS,
        "-profile:v",
        "baseline",
        "-level:v",
        "3.1",
        "-af",
        "afade=in:d=0.04,afade=out:d=0.12:st=" + str(len(ids) / 30 - 0.13),
    ]
    args += encode(title, dest)
    with subprocess.Popen(args, stdin=subprocess.PIPE) as f:
        for i in ids:
            img = draw(i)
            f.stdin.write(img.tobytes())
        f.stdin.close()
        assert not f.wait()
    # Decode both windows and confirm they follow the source samples.
    worst = [0.0, 0.0]
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-xerror",
        "-i",
        dest,
        "-an",
        "-vf",
        "scale=576:432:flags=area:in_color_matrix=bt709,format=rgb24",
        "-f",
        "rawvideo",
        "-",
    ]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as f:
        for i in ids:
            frame = np.frombuffer(f.stdout.read(576 * 432 * 3), dtype="u1").reshape(432, 576, 3)
            for j, x in enumerate((LEFT // 2, RIGHT // 2)):
                window = frame[TOP // 2 : TOP // 2 + 240, x : x + 256]
                error = float(np.abs(window.astype(np.int16) - pictures[j][i]).mean())
                worst[j] = max(error, worst[j])
                assert error < 10, (i, j, error)
        assert not f.stdout.read(1) and not f.wait()
    return worst


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("capture", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    render(args.capture, args.output)
