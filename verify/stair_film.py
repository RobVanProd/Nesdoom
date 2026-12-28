"""Compare three cold boots at the same refresh. Only the fifth step's floor byte changes."""

from argparse import ArgumentParser
import csv
import json
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image, ImageDraw

from button_film import BG, INK, SUB, AMBER, MINT, LINE, label
from capture import COLORS, digest, encode
from sector_capture import HZ, motion_check
from stair_byte import APPROACH, TRIGGER, RISES, buttons, check

SIZE = (1728, 972)
XS, TOP = (56, 608, 1160), 182
ACCENTS = (MINT, AMBER, "#ff917d")
TAGS = ("ORIGINAL", "TEST A", "TEST B")
# Controller inputs and video callbacks share a zero-based refresh index.
FRAMES = [int((j + 0.5) * HZ / 30) for j in range(450)]
CAPTIONS = [
    (0, "All three runs start at power-on with the same 901 controller inputs."),
    (3, "Only the fifth step changes. The player can climb up to 24 units at once."),
    (6.5, "Watch the cameras rise. On the right, the 32-unit step blocks the climb."),
    (9.3, "Same aim. Three different eye heights. All three fire on input 657."),
    (11.6, "The first two shots hit. The third player is still below the step and misses."),
]


def sources(out):
    meta = json.loads((out / "stair-byte.json").read_bytes())
    assert meta["region"] == "NTSC" and meta["file_offset"] == 0xA62B
    keys = buttons()
    assert FRAMES[-1] == len(keys) - 1 and TRIGGER in FRAMES and APPROACH + 1 in FRAMES
    rows, rgb, masks = [], [], []
    for rise, run in zip(RISES, meta["runs"], strict=True):
        d = out / f"rise{rise}"
        assert digest(d / "Nesdoom.nes") == run["rom_sha256"]
        assert run["rise"] == rise and run["value"] == (rise + 56) // 8 + 32
        assert (d / "video.csv").read_bytes() == (d / "walk-0.csv").read_bytes()
        with (d / "video.csv").open() as f:
            trace = [
                {k: v if k.endswith("hash") else int(v) for k, v in r.items()}
                for r in csv.DictReader(f)
            ]
        name = next(iter(run["cores"]))
        assert name.startswith("Nestopia 2.0") and check(trace, rise) == run["cores"][name]
        pages = np.memmap(d / "raw.rgb", dtype="u1", mode="r").reshape(len(keys), 240, 256, 3)
        motion_check(pages, trace)
        # Look only inside the game before the shot. Ignore the border and status row.
        r, g, b = pages[APPROACH, 8:208, 8:248].astype(np.int16).transpose(2, 0, 1)
        masks.append((g - r > 40) & (g - b > 40))
        rows.append(trace)
        rgb.append(pages)
    assert masks[0].sum() == 709 and not masks[2].any()
    # Compare the silhouettes after a four-row shift. The fixed sight
    # covers different parts of the guard at x=124..131, y=100..107.
    diff = masks[0][:-4] ^ masks[1][4:]
    diff[96 - 8 : 108 - 8, 124 - 8 : 132 - 8] = False
    assert not diff.any() and masks[1].sum() == masks[0].sum()
    top = [int(np.where(m)[0].min() + 8) if m.any() else None for m in masks]
    assert top == [76, 80, None]
    pcm = np.fromfile(out / "rise16/sound.s16", dtype="<i2").reshape(-1, 2)
    assert abs(len(pcm) / 48000 - len(keys) / HZ) < 0.01
    pcm[-960:] = pcm[-960:] * np.linspace(1, 0, 960)[:, None]
    return meta, rows, rgb, np.pad(pcm, ((0, 15 * 48000 - len(pcm)), (0, 0))), top


def layout(i, rows, pictures):
    img = Image.new("RGB", SIZE, BG)
    draw = ImageDraw.Draw(img)
    label(draw, 56, 24, "NESDOOM    /    E1M1    /    HANGAR", 24, MINT, "label")
    label(draw, 1672, 24, "NESTOPIA 2.0.0     NTSC     MMC3", 24, SUB, "label", "rt")
    label(draw, 54, 64, "One byte sets the height of step five", 52)
    label(draw, 1672, 81, f"INPUT  {i+1:>3} / 901", 28, INK, "label", "rt")
    for j, (x, color) in enumerate(zip(XS, ACCENTS)):
        row = rows[j][i]
        draw.rectangle((x, 134, x + 6, 163), fill=color)
        label(draw, x + 19, 135, f"{RISES[j]}-unit rise", 32, color)
        label(draw, x + 512, 140, f"{TAGS[j]}   0x{41+j:02X}", 24, SUB, "label", "rt")
        img.paste(
            Image.fromarray(pictures[j][i]).resize((512, 480), Image.Resampling.NEAREST), (x, TOP)
        )
        draw.rectangle((x, 666, x + 511, 769), fill="#142231")
        for n, (title, key) in enumerate(
            [
                ("FEET", "show_feet"),
                ("EYE", "show_eye"),
                ("BLOCKS", "blocks"),
                ("KILLS", "show_frags"),
            ]
        ):
            mid = x + 64 + n * 128
            label(draw, mid, 682, title, 21, SUB, "label", "mt")
            label(draw, mid, 715, str(row[key]) if row["pub"] else "—", 36, color, "bold", "mt")
    draw.rectangle((56, 791, 1671, 795), fill=LINE)
    draw.rectangle((56, 791, 56 + round(i / 900 * 1615), 795), fill=MINT)
    marker = 56 + round(TRIGGER / 900 * 1615)
    draw.rectangle((marker - 2, 785, marker + 2, 802), fill=AMBER)
    caption = next(line for sec, line in reversed(CAPTIONS) if i >= sec * HZ)
    label(draw, 864, 827, caption, 36, INK, "bold", "mt")
    label(
        draw,
        56,
        911,
        "SECTOR 27   /   FILE OFFSET 0xA62B   /   IDENTICAL GRAPHICS ROM",
        22,
        SUB,
        "label",
    )
    label(draw, 1672, 911, "RobVanProd/Nesdoom   ·   compact-hud", 22, SUB, "label", "rt")
    return img


def record(dest, rows, pictures, pcm):
    audio = dest.with_suffix(".s16")
    pcm.tofile(audio)
    cmd = "ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 1728x972 -framerate 30 -i - -f s16le -ar 48000 -ac 2 -i".split()
    cmd += [audio, "-filter_threads", "1", "-vf", COLORS]
    cmd += encode("Nesdoom | The height of step five", dest)
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as p:
        for i in FRAMES:
            p.stdin.write(layout(i, rows, pictures).tobytes())
        p.stdin.close()
        assert p.wait() == 0


def audit(dest, meta, pictures, pcm, top):
    probe = json.loads(
        subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", dest])
    )
    video, audio = probe["streams"]
    assert video["codec_name"] == "h264" and audio["codec_name"] == "aac"
    assert (video["width"], video["height"]) == SIZE and video["avg_frame_rate"] == "30/1"
    assert int(video["nb_frames"]) == len(FRAMES) and float(video["duration"]) == 15
    assert abs(float(audio["duration"]) - 15) < 0.01
    cmd = ["ffmpeg", "-v", "error", "-xerror", "-threads", "2", "-i", dest]
    # Reduce each 2x2 square to the original pixel before comparing all three windows.
    recover = (
        cmd
        + "-an -filter_threads 1 -vf scale=864:486:flags=area:in_color_matrix=bt709,format=rgb24 -f rawvideo -".split()
    )
    worst = [0.0] * 3
    with subprocess.Popen(recover, stdout=subprocess.PIPE) as p:
        for i in FRAMES:
            img = np.frombuffer(p.stdout.read(864 * 486 * 3), dtype="u1").reshape(486, 864, 3)
            for j, x in enumerate(XS):
                win = img[TOP // 2 : TOP // 2 + 240, x // 2 : x // 2 + 256]
                err = float(np.abs(win.astype(np.int16) - pictures[j][i]).mean())
                assert err < 10, (i, j, err)
                worst[j] = max(worst[j], err)
        assert not p.stdout.read() and p.wait() == 0
    sound = np.frombuffer(subprocess.check_output(cmd + ["-vn", "-f", "s16le", "-"]), dtype="<i2")
    assert 0 <= len(sound) - pcm.size <= 2048
    corr = float(np.corrcoef(pcm.ravel(), sound[: pcm.size])[0, 1])
    assert corr > 0.975
    report = dict(
        name=dest.name,
        sha256=digest(dest),
        seconds=15,
        hz=30,
        frames_per_window=len(FRAMES),
        rom_sha256=[r["rom_sha256"] for r in meta["runs"]],
        input_sha256=meta["input_sha256"],
        audio="Original 16-unit rise, 20 ms fade at end",
        audio_correlation=round(corr, 6),
        worst_frame_mean_rgb_error=[round(v, 4) for v in worst],
        green_pixels_at_input_565=[709, 709, 0],
        first_green_rows_at_input_565=top,
    )
    dest.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
    print(report)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("experiment", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--preview", action="store_true")
    args = p.parse_args()
    meta, rows, pics, audio, top = sources(args.experiment)
    layout(APPROACH, rows, pics).save(args.output.with_suffix(".png"))
    if not args.preview:
        record(args.output, rows, pics, audio)
        audit(args.output, meta, pics, audio, top)
