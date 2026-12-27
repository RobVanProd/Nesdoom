"""Record the uncut NTSC controller replay with an unmodified Nestopia core."""

from argparse import ArgumentParser
import csv
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from detail import check
from raycheck import Inspector
from showcase import play

FPS = "60098814/1000000"
SCALE = "scale=1024:960:flags=neighbor"
COLORS = "scale=iw:ih:out_color_matrix=bt709:out_range=tv,format=yuv420p"


def capture(build, frontend, dest):
    dest.mkdir(exist_ok=True, parents=True)
    (dest / "replay.pad").write_bytes(play(True))
    args = [
        frontend.resolve(),
        (build / "Nesdoom.nes").resolve(),
        dest / "replay.pad",
        dest / "trace.csv",
        dest / "raw.rgb",
        dest / "sound.s16",
        dest / "rays.bin",
    ]
    core = subprocess.run(args, stderr=subprocess.PIPE, check=True, text=True)
    log = core.stderr
    assert "audio=48000.0 Hz" in log and "NTSC=1 60.0988" in log and "MARK " not in log, log[:500]
    (dest / "capture.log").write_text(log)
    return audit(build, dest)


def digest(file):
    with file.open("rb") as stream:
        h = sha256()
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
        return h.hexdigest()


def audit(build, dest):
    assert (dest / "replay.pad").read_bytes() == play(True)
    with (dest / "trace.csv").open() as f:
        rows = [
            {k: v if k.endswith("hash") else int(v) for k, v in row.items()}
            for row in csv.DictReader(f)
        ]
    assert bytes(r["pad"] for r in rows) == play(True)
    assert (dest / "raw.rgb").stat().st_size == 256 * 240 * 3 * len(rows)
    assert abs((dest / "sound.s16").stat().st_size / (4 * 48000) - len(rows) / 60.098814) < 0.01
    report = check(rows, "showcase")
    report.update(Inspector(build).inspect(dest))
    report["sha256"] = {
        p: digest(dest / p) for p in ["replay.pad", "trace.csv", "raw.rgb", "sound.s16"]
    }
    (dest / "capture.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2), flush=True)
    return report


def inputs(dest):
    return [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "256x240",
        "-framerate",
        FPS,
        "-i",
        dest / "raw.rgb",
        "-f",
        "s16le",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-i",
        dest / "sound.s16",
    ]


def encode(title, out):
    return [
        "-c:v",
        "libx264",
        "-threads",
        "3",
        "-preset",
        "veryfast",
        "-crf",
        "15",
        "-pix_fmt",
        "yuv420p",
        "-colorspace",
        "bt709",
        "-color_trc",
        "bt709",
        "-color_primaries",
        "bt709",
        "-c:a",
        "aac",
        "-b:a",
        "160k",
        "-movflags",
        "+faststart",
        "-metadata",
        "title=" + title,
        out,
    ]


def clean(dest):
    cmd = inputs(dest) + ["-vf", SCALE + "," + COLORS]
    cmd += encode("Nesdoom | E1M1 Hangar | Uncut NTSC emulator capture", dest / "Hangar.mp4")
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("build", type=Path)
    p.add_argument("frontend", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    capture(args.build, args.frontend, args.output)
    clean(args.output)
