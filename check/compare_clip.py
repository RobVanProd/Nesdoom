"""Place the supplied reference and a real Hangar Lights run on the same clock.

External 744x700, 30 Hz reference required. No part of that clip is used to
build or run the cartridge. See docs/FLIGHT.md. Audio comes from the game.
"""

import argparse
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageDraw

from circuit import require
from flight import TV, font, samples
from profiler import rates, read_rows, window

COUNT = 1042
TICKS = COUNT * 2
HZ = 60
CLIP = "bf7faf7fd084c1d58e8d99c2a0b6bef6ecf7fa0b2f7122fe2fc9895f5bdeb8d5"


def streams(path):
    cmd = ["ffprobe", "-v", "error", "-show_streams", "-of", "json", path]
    return json.loads(subprocess.check_output(cmd))["streams"]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def plate(path, rate):
    canvas = Image.new("RGB", (1600, 900), "#0c131c")
    pen = ImageDraw.Draw(canvas)
    pen.line((800, 22, 800, 878), fill="#344351")
    pale, grey = "#f5f3e9", "#b6c4cf"
    for x, right, color, note, title, size, caption, sub in [
        (
            28,
            772,
            "#ffb960",
            "01   /   SUPPLIED FOOTAGE",
            "Reference clip",
            "744 × 700",
            "Source video at its original speed",
            "30 frames/s in the file    •    Game rendering rate unknown",
        ),
        (
            816,
            1584,
            "#66e3c5",
            "02   /   PLAYABLE ROM",
            "Hangar Lights",
            "256 × 240    /    3×",
            f"Corridor run    •    {rate:.2f} new views/s",
            "Nestopia NTSC    •    MMC3    •    Audio from this run",
        ),
    ]:
        pen.rectangle((x, 18, x + 4, 70), fill=color)
        for xx, yy, s, style, sz, ink, anchor in [
            (x + 17, 24, note, "label", 17, color, "lm"),
            (x + 17, 54, title, "title", 32, pale, "lm"),
            (right, 55, size, "label", 18, grey, "rm"),
            (x, 839, caption, "body", 25, pale, "lm"),
            (x, 872, sub, "label", 18, grey, "lm"),
        ]:
            face = font(style, sz)
            box = pen.textbbox((xx, yy), s, font=face, anchor=anchor)
            require(x - 2 <= box[0] and box[2] <= right + 2, "caption overflow")
            pen.text((xx, yy), s, fill=ink, font=face, anchor=anchor)
    canvas.save(path)


def encode(clip, game, movie, rate, start, stop):
    with TemporaryDirectory() as d:
        panel = Path(d) / "labels.png"
        plate(panel, rate)
        # The static label plate repeats on the overlay's primary clock.
        # The left input simply doubles each source frame. The right maps
        # NES refresh timestamps to 60 Hz with nearest-tick rounding.
        graph = (
            "[0]fps=60,setsar=1,setparams=range=tv:colorspace=bt709[left];"
            f"[1]trim=start_frame={start}:end_frame={stop},setpts=PTS-STARTPTS,"
            "fps=60,scale=768:720:flags=neighbor:out_color_matrix=bt709,"
            "setsar=1,format=yuv420p[right];"
            "[2]scale=out_color_matrix=bt709,format=yuv420p[plate];"
            "[plate][left]overlay=28:100:shortest=1[half];"
            "[half][right]overlay=816:90:shortest=1[v];"
            f"[3]atrim=start_sample={samples(start)}:end_sample={samples(start)+800*TICKS},"
            "asetpts=PTS-STARTPTS[a]"
        )
        command = [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-y",
            "-filter_complex_threads",
            "1",
            "-threads",
            "1",
            "-i",
            clip,
            "-f",
            "rawvideo",
            "-framerate",
            str(TV),
            "-s",
            "256x240",
            "-pix_fmt",
            "rgb24",
            "-i",
            game / "corridor.rgb",
            "-loop",
            "1",
            "-framerate",
            "60",
            "-i",
            panel,
            "-f",
            "s16le",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-i",
            game / "corridor.s16",
            "-filter_complex",
            graph,
            "-map",
            "[v]",
            "-map",
            "[a]",
            "-c:v",
            "libx264",
            "-threads",
            "2",
            "-crf",
            "16",
            "-preset",
            "veryfast",
            "-pix_fmt",
            "yuv420p",
            "-profile:v",
            "high",
            "-level:v",
            "4.2",
            "-g",
            "120",
            "-maxrate",
            "18M",
            "-bufsize",
            "28M",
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
            "title=NESDOOM | Hangar Lights beside the supplied reference",
            movie,
        ]
        subprocess.run(command, check=True)


def verify(clip, game, movie, start, stop, rows):
    v, a = streams(movie)
    require(
        v["codec_name"] == "h264"
        and v["pix_fmt"] == "yuv420p"
        and (v["width"], v["height"]) == (1600, 900)
        and int(v["nb_frames"]) == TICKS
        and Fraction(v["avg_frame_rate"]) == HZ,
        "video",
    )
    require(a["codec_name"] == "aac" and int(a["sample_rate"]) == 48000, "audio")
    with movie.open("rb") as f:
        require(b"moov" in f.read(1024), "fast start")
    raw = np.memmap(game / "corridor.rgb", np.uint8, "r").reshape(-1, 240, 256, 3)
    require(len(raw) == len(rows), "missing callback")
    timeline = {round((i - start) * HZ / TV): i for i in range(start, stop)}
    require(set(timeline) == set(range(TICKS)), "timestamp mapping")
    pages = {r["pub"] for r in rows[start:stop]}
    require({rows[t]["pub"] for t in timeline.values()} == pages, "lost display page")

    def command(src):
        return [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-xerror",
            "-threads",
            "1",
            "-filter_threads",
            "1",
            "-i",
            src,
        ]

    def y_plane(src):
        return subprocess.Popen(
            command(src) + ["-an", "-vf", "extractplanes=y", "-f", "rawvideo", "-"],
            stdout=subprocess.PIPE,
        )

    errors = []
    with y_plane(movie) as film, y_plane(clip) as left:
        for frame in range(TICKS):
            if frame % 2 == 0:
                ref = (
                    np.frombuffer(left.stdout.read(744 * 700), np.uint8)
                    .reshape(700, 744)
                    .astype(np.int16)
                )
            rgb = raw[timeline[frame]].astype(np.int32)
            y = 16 + (
                (11966 * rgb[:, :, 0] + 40254 * rgb[:, :, 1] + 4064 * rgb[:, :, 2] + 32768) >> 16
            )
            pair = np.frombuffer(film.stdout.read(1600 * 900), np.uint8).reshape(900, 1600)
            errors.append(
                [
                    np.abs(pair[100:800, 28:772] - ref).mean(),
                    np.abs(pair[91:810:3, 817:1584:3] - y).mean(),
                ]
            )
        require(not left.stdout.read(1) and not film.stdout.read(1), "extra samples")
        require(left.wait() == 0 and film.wait() == 0, "decode failed")
    require(np.max(errors) < 3.0, "game window or reference changed")
    track = subprocess.check_output(command(movie) + ["-vn", "-f", "s16le", "-"])
    audio = np.frombuffer(track, "<i2")[::2]
    pcm = np.memmap(game / "corridor.s16", "<i2", "r")[::2]
    n = TICKS * 800
    require(n <= len(audio) < n + 1024, "audio length")
    corr = float(np.corrcoef(pcm[samples(start) : samples(start) + n], audio[:n])[0, 1])
    require(corr > 0.985, "wrong soundtrack")
    return dict(
        output_frames=TICKS,
        hz=HZ,
        native_pages=len(pages),
        missed_pages=0,
        worst_frame_mean_luma_error=dict(zip(("source", "game"), np.max(errors, axis=0).round(4))),
        audio_correlation=round(corr, 6),
    )


def main(clip, game, movie, audit_only):
    ref = streams(clip)[0]
    require(
        digest(clip) == CLIP
        and (ref["width"], ref["height"]) == (744, 700)
        and int(ref["nb_frames"]) == COUNT
        and Fraction(ref["avg_frame_rate"]) == 30,
        "expected the supplied 34.73 s reference",
    )
    rows = read_rows(game / "corridor.csv")
    pad = (Path(__file__).parent / "inputs/corridor.pad").read_bytes()
    require(bytes(row["pad"] for row in rows) == pad, "controller recording")
    require(
        all(
            r["frame"] == i and not any(r[k] for k in ("late", "bad", "fault", "missed"))
            for i, r in enumerate(rows)
            if i >= 100
        ),
        "capture",
    )
    [(start, stop)] = window(rows, "corridor")
    require(round((stop - start) * HZ / TV) == TICKS, "corridor duration")
    flips = [i for i in range(start, stop) if rows[i - 1]["pub"] != rows[i]["pub"]]
    require(all(r["show_mode"] == 1 and not r["show_map"] for r in rows[start:stop]), "gameplay")
    speed = rates(np.diff(flips).tolist())
    if not audit_only:
        encode(clip, game, movie, speed["rate"], start, stop)
    return dict(
        reference_sha256=CLIP,
        source_frames=COUNT,
        source_hz=30,
        native_trace_sha256=digest(game / "corridor.csv"),
        capture_window=[start, stop],
        rates=speed,
        validation=verify(clip, game, movie, start, stop, rows),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clip", type=Path)
    parser.add_argument("game", type=Path, help="Folder with corridor.{rgb,csv,s16}")
    parser.add_argument("movie", type=Path)
    parser.add_argument("--audit-only", action="store_true")
    print(json.dumps(main(**vars(parser.parse_args())), indent=2))
