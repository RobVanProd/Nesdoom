"""Run the same directional, fire and use inputs on the two NTSC cartridges."""

from argparse import ArgumentParser
import csv
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw

from capture import FPS, COLORS, encode, digest
from film import EDGE, INK, SUB, ORANGE, PAPER, typeset
from showcase import play


def capture(build, frontend, dest):
    dest.mkdir(parents=True, exist_ok=True)
    pad = dest / "route.pad"
    pad.write_bytes(play(False))
    for k in ["classic", "detail"]:
        d = dest / k
        d.mkdir(exist_ok=True)
        subprocess.run(
            [
                frontend.resolve(),
                (build / k / "Nesdoom.nes").resolve(),
                pad,
                d / "camera.csv",
                d / "raw.rgb",
                d / "sound.s16",
            ],
            check=True,
        )


def compare(build, dest):
    with (dest / "classic/camera.csv").open() as f:
        a = list(csv.DictReader(f))
    with (dest / "detail/camera.csv").open() as f:
        b = list(csv.DictReader(f))
    assert bytes(int(r["pad"]) for r in a) == bytes(int(r["pad"]) for r in b) == play(False)
    # Compare the simulated camera at the end of every pair of samples.
    # Neither stream is delayed or sped up to align the display latency.
    paired = [(p, q) for p, q in zip(a, b) if q["rays"] == "17" and q["mode"] == "1"]
    assert paired and all(p[k] == q[k] for p, q in paired for k in ("x", "y", "yaw"))
    assert all(p["late"] == q["late"] == q["missed"] == "0" for p, q in zip(a[10:], b[10:]))
    final = {k: int(b[-1][k]) for k in "x y yaw hp ammo frags doors shots mode".split()}
    assert final["mode"] == 2 and all(int(a[-1][k]) == v for k, v in final.items())
    report = dict(
        rom_sha256={k: digest(build / k / "Nesdoom.nes") for k in ("classic", "detail")},
        input_sha256=digest(dest / "route.pad"),
        refreshes=len(a),
        matching_camera_samples=len(paired),
        final=final,
    )
    (dest / "comparison.json").write_text(json.dumps(report, indent=2) + "\n")
    print(report, flush=True)


def render(dest):
    canvas = Image.new("RGBA", (1920, 1080), INK)
    d = ImageDraw.Draw(canvas)
    typeset(d, 128, 42, "NESDOOM", 70, "title")
    typeset(d, 445, 62, "E1M1  /  HANGAR", 27, "label", ORANGE)
    typeset(d, 1792, 61, "SAME INPUT   /   NESTOPIA   /   NTSC", 24, "mono", SUB, "rt")
    d.line((128, 118, 1792, 118), fill=EDGE, width=2)
    for x, name, rate, rays, hue in [
        (128, "Original", "60.10", "16 rays    /    256 × 128", PAPER),
        (1024, "Rebuilt", "30.05", "32 rays    /    256 × 176", ORANGE),
    ]:
        typeset(d, x, 155, name, 45, "bold", hue)
        typeset(d, x + 768, 167, rate + " views/s", 25, "label", hue, "rt")
        d.rectangle((x - 1, 215, x + 768, 936), outline=EDGE)
        d.rectangle((x, 216, x + 767, 935), fill=(0, 0, 0, 0))
        typeset(d, x, 961, rays, 26, "label", hue)
    typeset(d, 128, 1021, "github.com/Robvanprod/nesdoom", 21, "mono", SUB)
    typeset(d, 1792, 1021, "AUDIO FROM THE REBUILT CARTRIDGE", 21, "mono", SUB, "rt")
    canvas.save(dest / "compare.png")
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
    for k in ("classic", "detail"):
        cmd += [
            "-f",
            "rawvideo",
            "-s",
            "256x240",
            "-pix_fmt",
            "rgb24",
            "-framerate",
            FPS,
            "-i",
            dest / k / "raw.rgb",
        ]
    cmd += [
        "-i",
        dest / "compare.png",
        "-f",
        "s16le",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-i",
        dest / "detail/sound.s16",
        "-filter_complex_threads",
        "2",
        "-filter_complex",
        "[0:v]scale=768:720:flags=neighbor,format=rgb24,pad=1920:1080:128:216[base];"
        "[1:v]scale=768:720:flags=neighbor,format=rgb24[new];"
        "[base][new]overlay=1024:216:format=rgb:shortest=1[both];"
        "[both][2:v]overlay=0:0:format=rgb," + COLORS + "[out]",
        "-map",
        "[out]",
        "-map",
        "3:a",
    ]
    cmd += encode(
        "Nesdoom | Original and rebuilt | Identical controller replay",
        dest / "Before-and-after.mp4",
    )
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("build", type=Path)
    p.add_argument("frontend", type=Path)
    p.add_argument("dest", type=Path)
    args = p.parse_args()
    capture(args.build, args.frontend, args.dest)
    compare(args.build, args.dest)
    render(args.dest)
