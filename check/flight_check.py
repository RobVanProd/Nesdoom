"""Decode the three MP4s and compare each game window to its Nestopia callback."""

import argparse
from fractions import Fraction
import json
from pathlib import Path
import subprocess

import numpy as np

from flight import PAIRS, SCENES, TV, Run, sound
from circuit import require


def plan(which):
    if which == "Uncut":
        return 768, 720, TV, 3, [(0, 0)], [(("demo",), i) for i in range(7727)]
    if which == "Phone":
        timeline = [((name,), i) for name, a, b, *_ in SCENES for i in range(a, b)]
        return 768, 1024, Fraction(60), 3, [(0, 110)], timeline
    timeline = []
    for a, b, start, stop, freeze, extra, *_ in PAIRS:
        for i in range(start, stop):
            timeline.extend([((a, b), i)] * (1 + (extra if i == freeze else 0)))
    return 1280, 720, Fraction(60), 2, [(60, 151), (708, 151)], timeline


def audit(movie, runs, which):
    w, h, rate, zoom, origins, timeline = plan(which)
    probe = ["ffprobe", "-v", "error", "-show_streams", "-of", "json", movie]
    video, audio = json.loads(subprocess.check_output(probe))["streams"]
    require((video["width"], video["height"]) == (w, h), "wrong video size")
    require(video["codec_name"] == "h264" and video["pix_fmt"] == "yuv420p", "video format")
    require(audio["codec_name"] == "aac" and int(audio["sample_rate"]) == 48000, "audio format")
    require(Fraction(video["avg_frame_rate"]) == rate, "video rate")
    with movie.open("rb") as f:
        head = f.read(1024)
        require(b"moov" in head and b"mdat" not in head, "MP4 needs fast start")

    # ffmpeg fps=60 rounds the input timestamps to the nearest output
    # tick and retains the last input at that tick. Reconstruct that map.
    ticks = {round(i * rate / TV): item for i, item in enumerate(timeline)}
    count = round(len(timeline) * rate / TV)
    require(int(video["nb_frames"]) == count, "length")
    errors = []
    frames = set()
    pages = set()
    command = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-threads", "2", "-i", movie]
    # Use the center of each enlarged source pixel in the encoded BT.709
    # luma plane. This avoids 4:2:0 chroma subsampling and RGB upscaling.
    decode = command + ["-an", "-vf", "extractplanes=y", "-f", "rawvideo", "-"]
    with subprocess.Popen(decode, stdout=subprocess.PIPE) as p:
        for t in range(count):
            raw = p.stdout.read(h * w)
            require(len(raw) == h * w, f"missing decoded frame {t}")
            y = np.frombuffer(raw, np.uint8).reshape(h, w)
            names, i = ticks[t]
            for name, (x0, y0) in zip(names, origins, strict=True):
                r = runs[name]
                src = r.images[i].astype(np.int32)
                # Rec.709 limited range. The encoding matrix is applied
                # before compression, so these are lossy error bounds.
                ref = 16 + (
                    (11966 * src[:, :, 0] + 40254 * src[:, :, 1] + 4064 * src[:, :, 2] + 32768)
                    >> 16
                )
                cut = y[y0 : y0 + 240 * zoom, x0 : x0 + 256 * zoom]
                decoded = cut[zoom // 2 :: zoom, zoom // 2 :: zoom]
                err = float(np.abs(ref - decoded).mean())
                require(err < 4, f"{name} refresh {i}, output {t}, luma error {err:.2f}")
                errors.append(err)
                frames.add((name, i))
                pages.add((name, r.rows[i]["pub"]))
        require(not p.stdout.read(1) and p.wait() == 0, "decode failed or extra frames")
    wanted = {(n, runs[n].rows[i]["pub"]) for names, i in timeline for n in names}
    require(wanted == pages, "lost a published page during movie conversion")

    raw = subprocess.check_output(command + ["-vn", "-f", "s16le", "-"])
    pcm = (
        runs["demo"].pcm
        if which == "Uncut"
        else np.concatenate(list(sound(runs, which == "Two-Inputs")))
    )
    decoded = np.frombuffer(raw, "<i2").reshape(-1, 2)
    require(abs(len(pcm) - len(decoded)) <= 1024, "audio sample count")
    n = min(len(pcm), len(decoded))
    ref = pcm[:n, 0].astype(np.float64)
    y = decoded[:n, 0].astype(np.float64)
    corr = np.dot(ref, y) / (np.linalg.norm(ref) * np.linalg.norm(y))
    require(corr > 0.93, f"audio mismatch {corr}")
    return dict(
        frames=count,
        rate=str(rate),
        seconds=float(video["duration"]),
        size=[w, h],
        video="H.264 4:2:0",
        audio="AAC",
        fast_start=True,
        distinct_source_callbacks=len(frames),
        window_checks=len(errors),
        missed_pages=0,
        mean_luma_error=round(float(np.mean(errors)), 4),
        worst_window_mean_luma_error=round(max(errors), 4),
        left_audio_correlation=round(float(corr), 6),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("captures", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--only", choices=("Phone", "Two-Inputs", "Uncut"))
    args = p.parse_args()
    runs = {
        name: Run(args.captures, name) for name in ("demo", "tap", "control", "off", "pacifist")
    }
    reports = {}
    for k in ([args.only] if args.only else ["Two-Inputs", "Phone", "Uncut"]):
        reports[k] = audit(args.out / f"Hangar-Lights-{k}.mp4", runs, k)
    print(json.dumps(reports, indent=2))
