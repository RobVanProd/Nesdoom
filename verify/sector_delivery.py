"""Decode the delivery file and compare the game window and audio with the capture.

This check also runs on the 60 fps edit. It allows for H.264/AAC losses
but not a shifted time base, a frame painted over the game or silent audio.
"""

from argparse import ArgumentParser
from fractions import Fraction
from pathlib import Path
import json
import subprocess

import numpy as np

from capture import digest
from sector_capture import HZ, rows_for
from sector_film import CUTS, conform


def verify(source, video, short=False, *, segment=None, mobile=False):
    metadata = json.loads(
        subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", video])
    )
    v, a = metadata["streams"]
    assert v["codec_name"] == "h264" and a["codec_name"] == "aac"
    assert a["sample_rate"] == "48000" and a["channels"] == 2
    assert abs(float(v["duration"]) - float(a["duration"])) < 0.025
    hz = float(Fraction(v["avg_frame_rate"]))
    assert not (segment and short) and (segment or not mobile)
    assert abs(hz - (30 if mobile else 60 if short else HZ)) < 0.0001
    width, height = v["width"], v["height"]
    assert (width, height) in ([(768, 720)] if mobile else [(1024, 960), (1920, 1080)])
    raw = source / "cut" if short else source
    rows = rows_for(source)
    intervals = CUTS if short else [segment or (0, len(rows))]
    ids = [j for x, y in intervals for j in range(x, y)]
    count = int(v["nb_frames"])
    assert count == round(len(ids) * hz / HZ)
    selected = conform(ids, rows) if short else ids
    if mobile:
        selected = [ids[int((i + 0.5) * HZ / hz)] for i in range(count)]
    assert count == len(selected)
    offsets = {j: i for i, j in enumerate(ids)}
    omitted = sorted(set(ids) - set(selected)) if short else []
    for j in omitted:
        assert j - 1 in selected
        assert all(rows[j - 1][k] == rows[j][k] for k in ("full_hash", "pad", "pub"))
    pictures = np.memmap(
        source / "raw.rgb", dtype=np.uint8, mode="r", shape=(len(rows), 240, 256, 3)
    )
    # Use area averaging for each decoded 4x4 square to recover its color.
    vf = (
        "crop=1024:960:48:60," if width == 1920 else ""
    ) + "scale=256:240:flags=area:in_color_matrix=bt709,format=rgb24"
    command = [
        "ffmpeg",
        "-v",
        "error",
        "-xerror",
        "-threads",
        "2",
        "-filter_threads",
        "1",
        "-i",
        video,
    ]
    per_frame = []
    with subprocess.Popen(
        command + ["-an", "-vf", vf, "-f", "rawvideo", "-"], stdout=subprocess.PIPE
    ) as p:
        prev = -1
        for i, j in enumerate(selected):
            assert abs(offsets[j] - (i + 0.5) * HZ / hz + 0.5) < 1
            data = p.stdout.read(256 * 240 * 3)
            image = np.frombuffer(data, dtype=np.uint8).reshape(240, 256, 3)
            assert j > prev
            prev = j
            delta = np.abs(image.astype(np.int16) - pictures[j])
            # Ignore subpixel chroma errors. A one-frame mismatch in
            # high-contrast edges normally exceeds this by a wide margin.
            error = float(delta.mean())
            assert error < 6, (i, j, error)
            per_frame.append(error)
        assert not p.stdout.read(1)
        assert not p.wait()
    # Decode at the original clock. AAC can pad the last audio packet.
    audio = subprocess.check_output(command + ["-vn", "-f", "s16le", "-"])
    actual = np.frombuffer(audio, dtype="<i2")
    pcm = np.memmap(raw / "sound.s16", dtype="<i2", mode="r")
    if segment:
        offset = 2 * round(segment[0] / HZ * 48000)
        pcm = pcm[offset : offset + 2 * round(count / hz * 48000)]
    size = min(len(actual), len(pcm))
    assert abs(len(actual) - len(pcm)) <= 2048
    x = actual[:size:8].astype(float)
    y = pcm[:size:8].astype(float)
    correlation = float((x @ y) / np.sqrt((x @ x) * (y @ y)))
    assert correlation > 0.975, correlation
    result = dict(
        name=video.name,
        sha256=digest(video),
        seconds=float(v["duration"]),
        frame_rate=hz,
        dimensions=[width, height],
        frames_compared=count,
        omitted_identical_samples=omitted,
        mean_rgb_error=round(float(np.mean(per_frame)), 4),
        worst_frame_mean_rgb_error=round(max(per_frame), 4),
        audio_correlation=round(correlation, 6),
        intervals_from_source_refreshes=intervals,
        resampled_to_30_hz=mobile,
    )
    video.with_suffix(".json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result), flush=True)
    return result


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("video", type=Path)
    p.add_argument("--short", action="store_true")
    a = p.parse_args()
    verify(a.source, a.video, a.short)
