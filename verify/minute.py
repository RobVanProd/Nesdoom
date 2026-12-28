"""One-minute 4:5 cut from the unmodified NTSC ROM's controller replays."""

from argparse import ArgumentParser
import csv
import json
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image, ImageDraw
from button_film import BG, INK, SUB, AMBER, MINT, LINE
from capture import COLORS, digest
from film import font
from one_button import inputs
from sector_capture import HZ, rows_for

WIDTH, HEIGHT, RATE = 1080, 1350, 30
# Clip, first zero-based source refresh, number of output frames.
# Select a real refresh at the center of every output interval.
CUTS = [
    ("corridor", 1718, 120),
    ("open", 789, 435),
    ("tour", 501, 795),
    ("tour", 5478, 315),
    ("tour", 7447, 135),
]
PANEL = "#142231"
TICKS = "#465b71"
GOLD = "#ffcc80"


def samples():
    for source, start, count in CUTS:
        for i in range(count):
            yield source, start + int((i + 0.5) * HZ / RATE)


def windows(name):
    # Only frame borders, titles and data are added by the video editor.
    if name == "open":
        return [("closed", 20, 222, 2), ("open", 548, 222, 2)]
    return [(name, 28, 146, 4)]


def sources(demo, door, corridor):
    # Reject clips from mismatched ROMs or alternative input logs.
    sha = json.loads((demo / "capture.json").read_text())["rom_sha256"]
    for path in (door / "one-button.json", corridor / "capture.json"):
        assert json.loads(path.read_text())["rom_sha256"] == sha
    rows, pics, pcm = {}, {}, {}
    # The displayed rate comes from active gameplay in the complete
    # height route, excluding time on the map and the exit screen.
    assert round(json.loads((demo / "capture.json").read_text())["play_view_rate"], 1) == 16.9
    poll, pads = inputs()
    assert poll == 1154
    for name, folder in (("open", door), ("closed", door), ("tour", demo), ("corridor", corridor)):
        if folder == door:
            base = folder / (name + "-0")
            with base.with_suffix(".csv").open() as f:
                rows[name] = [
                    {k: int(v) for k, v in row.items() if not k.endswith("hash")}
                    for row in csv.DictReader(f)
                ]
            assert bytes(r["pad"] for r in rows[name]) == pads[name]
            raw = base.with_suffix(".rgb")
            audio = base.with_suffix(".s16")
        else:
            rows[name] = rows_for(folder)
            raw, audio = folder / "raw.rgb", folder / "sound.s16"
            hashes = json.loads((folder / "capture.json").read_text())["sha256"]
            for file in (raw, audio, folder / "trace.csv"):
                assert digest(file) == hashes[file.name]
        pics[name] = np.memmap(raw, dtype="u1", mode="r").reshape(len(rows[name]), 240, 256, 3)
        pcm[name] = np.memmap(audio, dtype="<i2", mode="r").reshape(-1, 2)
    for k in ("show_x", "show_y", "show_pitch", "show_yaw"):
        assert len(set(r[k] for r in rows["tour"][5927:6001])) == 1
    assert [
        (n, i) for n, i in samples() if n == "open" and rows[n][i]["pad"] & 64 and i > 1109
    ] == [("open", poll)]
    for n, i in samples():
        for s, *_ in windows(n):
            assert rows[s][i]["frame"] == i
    return sha, rows, pics, pcm


def soundtrack(pcm):
    parts = []
    for source, start, n in CUTS:
        i = round(start * 48000 / HZ)
        part = pcm[source][i : i + n * 1600].copy()
        assert len(part) == n * 1600
        # 16 ms fades keep the four cuts click-free. No added music.
        fade = np.linspace(0, 1, 768)[:, None]
        part[:768] = np.rint(part[:768] * fade)
        part[-768:] = np.rint(part[-768:] * fade[::-1])
        parts.append(part)
    return np.concatenate(parts)


def text(d, x, y, s, size=32, color=INK, face="bold", anchor="lt", limit=1024):
    f = font(face, size)
    assert f.getlength(s) <= limit, (s, f.getlength(s), limit)
    d.text((x, y), s, fill=color, font=f, anchor=anchor)


def title(d, headline):
    text(d, 30, 24, "NESDOOM  /  E1M1", 26, MINT, "label")
    text(d, 1050, 24, "NESTOPIA 2.0.0    NTSC    MMC3", 24, SUB, "label", "rt")
    text(d, 28, 70, headline, 56)


def caption(d, lines):
    for y, line in zip((1231, 1281), lines):
        text(d, 540, y, line, 37, INK, "body", "mt", 1018)


def counters(d, data):
    for x, (key, v, color) in zip((196, 540, 884), data):
        text(d, x, 1126, key, 23, SUB, "label", "mt", 315)
        text(d, x, 1161, str(v), 41, color, "bold", "mt", 325)
    for x in (367, 712):
        d.line((x, 1124, x, 1199), LINE, 2)


def signed(n):
    return (f"{n:+d}" if n else "0").replace("-", "−")


def door(d, rows, i):
    title(d, "One ROM, two outcomes")
    for name, x, ink, head in (
        ("closed", 20, AMBER, "Leave closed"),
        ("open", 548, MINT, "Press B once"),
    ):
        r = rows[name][i]
        d.rectangle((x, 152, x + 511, 220), PANEL)
        d.rectangle((x, 152, x + 6, 220), ink)
        text(d, x + 24, 170, head, 36, ink)
        if i >= 1154:
            text(
                d,
                x + 488,
                176,
                "1,155   " + ("0x00" if name == "closed" else "0x40"),
                25,
                ink,
                "label",
                "rt",
            )
        d.rectangle((x, 704, x + 511, 895), PANEL)
        for y, (field, k) in enumerate(
            (("DOOR GAP", "door_1"), ("BLOCKED MOVES", "blocks"), ("KILLS", "show_frags"))
        ):
            text(d, x + 22, 732 + y * 56, field, 27, SUB, "label")
            text(d, x + 486, 724 + y * 56, str(r[k]), 40, ink, "label", "rt")
    text(d, 28, 930, "CONTROLLER 1", 27, SUB, "label")
    text(d, 1052, 930, f"INPUT {i+1:,} / 1,661", 27, INK, "label", "rt")
    # Entire power-on trace, with the only differing input marked.
    x = round(34 + 1010 * i / 1660)
    mark = round(34 + 1010 * 1154 / 1660)
    d.line((34, 996, 1044, 996), TICKS, 8)
    d.line((34, 996, x, 996), MINT, 8)
    d.line((mark, 974, mark, 1019), AMBER, 6)
    d.ellipse((x - 11, 985, x + 11, 1007), INK)
    text(d, mark, 1037, "B AT 1,155", 26, AMBER, "label", "mt")
    d.line((28, 1092, 1052, 1092), LINE, 2)
    if i < 990:
        msg = "Both runs began at power-on."
        lines = (
            "The same ROM gets 1,661 controller inputs.",
            "These two windows show its actual output.",
        )
    elif i < 1154:
        msg = "The same inputs reach the door."
        lines = (
            "Watch the orange mark on the timeline.",
            "Only the right controller will press B.",
        )
    elif i < 1272:
        msg = "One input changes."
        lines = ("B raises the door on the right.", "All 506 later inputs match.")
    elif i < 1389:
        msg = "Both players push forward."
        lines = ("The door blocks one player.", "The other walks into the computer room.")
    else:
        msg = "Both players fire once."
        lines = (
            "Only the player inside the room hits a guard.",
            "The emulator replays inputs. The ROM draws the scene.",
        )
    text(d, 540, 1135, msg, 45, INK, "bold", "mt")
    caption(d, lines)


def panel(d, name, r, i):
    if name == "corridor":
        title(d, "A 6502 demake of DOOM’s Hangar")
        counters(
            d,
            [("NES CPU", "1.79 MHz", MINT), ("CPU RAM", "2 KiB", INK), ("CART RAM", "8 KiB", INK)],
        )
        caption(
            d,
            (
                "512 KiB program ROM  ·  16 KiB graphics ROM",
                "Standard clocks. No extra rendering processor.",
            ),
        )
        return
    if i >= 7447:
        title(d, "Try your own route")
        counters(
            d,
            [
                ("HEIGHT TOUR", "16.9 views/s", MINT),
                ("KILLS", r["show_frags"], INK),
                ("OPEN DOORS", r["show_doors"].bit_count(), INK),
            ],
        )
        caption(
            d,
            (
                "Tested in emulators. Physical NES test pending.",
                "github.com/RobVanProd/Nesdoom/tree/compact-hud",
            ),
        )
        return
    feet, eye = r["show_feet"], r["show_eye"]
    if i < 773:
        headline = "Climb the stairs"
        lines = (
            "The CPU projects 32 strips into 800 tile numbers.",
            "Watch the camera rise with the player.",
        )
    elif i < 1138:
        headline = "Look down from the third step"
        lines = (
            "The player stands at +40. The guards are at −8.",
            "Their feet are 48 map units lower.",
        )
    elif i < 1376:
        headline = "Look up the staircase"
        lines = (
            "Two guards are waiting on the landing.",
            "From step five they are 32 units above you.",
        )
    elif i < 1624:
        headline = "Reach the upper landing"
        lines = (
            "Seven steps lift the camera from +32 to +144.",
            "The armor sits on a higher platform.",
        )
    elif i < 1890:
        headline = "Turn and look back down"
        lines = ("On the landing the eye stays at +144.", "Select and Down shift the horizon.")
    elif i < 3000:
        headline = "Walk down the same seven steps"
        lines = ("Watch the floor and eye readings fall together.", "The lower floor is at −8.")
    elif i < 5732:
        headline = "Call the lift"
        lines = (
            "Crossing a trigger lowers the platform.",
            "The lift waits at the bottom for the player.",
        )
    elif i < 5902:
        headline = "Step aboard and face the guard"
        lines = (
            "The guard stays on the lower floor.",
            "Watch him move down the screen as we rise.",
        )
    else:
        headline = "Ride the lift up 152 units"
        lines = (
            "X, Y and aim stay fixed during the ride.",
            "The camera rises. The guard stays at −48.",
        )
    title(d, headline)
    metric = ("SECTOR", r["show_sector"], INK)
    if i >= 5400:
        metric = ("LIFT FLOOR", signed(r["lift"]), AMBER)
    elif 773 <= i < 1376:
        enemy = next((r["z" + k] for k in ("0", "1") if r["id" + k] < 29), None)
        metric = ("ENEMY FLOOR", "—" if enemy is None else signed(enemy), AMBER)
    elif 1624 <= i < 1890:
        metric = ("LOOK OFFSET", f"{r['show_pitch']*8} px", AMBER)
    counters(d, [("PLAYER FEET", signed(feet), INK), ("CAMERA", signed(eye), MINT), metric])
    caption(d, lines)


def draw(rows, pics, j, name, i):
    p = Image.new("RGB", (WIDTH, HEIGHT), BG)
    d = ImageDraw.Draw(p)
    if name == "open":
        door(d, rows, i)
    else:
        panel(d, name, rows[name][i], i)
    for src, x, y, s in windows(name):
        pic = Image.fromarray(pics[src][i]).resize((256 * s, 240 * s), Image.Resampling.NEAREST)
        p.paste(pic, (x, y))
    d.rectangle((0, 1343, WIDTH - 1, HEIGHT - 1), LINE)
    d.rectangle((0, 1343, round((WIDTH - 1) * (j + 1) / 1800), HEIGHT - 1), MINT)
    return p


def record(path, rows, pics, audio):
    sound = path.with_suffix(".s16")
    audio.tofile(sound)
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{WIDTH}x{HEIGHT}",
        "-framerate",
        str(RATE),
        "-i",
        "-",
        "-f",
        "s16le",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-i",
        str(sound),
        "-filter_threads",
        "1",
        "-vf",
        COLORS,
        "-c:v",
        "libx264",
        "-profile:v",
        "high",
        "-level:v",
        "4.0",
        "-preset",
        "veryfast",
        "-crf",
        "16",
        "-maxrate",
        "12M",
        "-bufsize",
        "20M",
        "-g",
        "60",
        "-color_primaries",
        "bt709",
        "-colorspace",
        "bt709",
        "-color_trc",
        "bt709",
        "-threads",
        "3",
        "-c:a",
        "aac",
        "-b:a",
        "160k",
        "-movflags",
        "+faststart",
        "-metadata",
        "title=Nesdoom | Hangar, a 6502 demake | Nestopia NTSC",
        str(path),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as writer:
        for j, (name, i) in enumerate(samples()):
            image = draw(rows, pics, j, name, i)
            if j == 45:
                image.save(path.with_suffix(".png"))
            if j % 300 == 0:
                print("Encoding", j, "of 1800", flush=True)
            writer.stdin.write(image.tobytes())
        writer.stdin.close()
        assert writer.wait() == 0


def verify(path, rom, pics, audio):
    metadata = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)]
        )
    )["streams"]
    video, sound = metadata
    assert (video["width"], video["height"], video["pix_fmt"]) == (WIDTH, HEIGHT, "yuv420p")
    assert (video["codec_name"], sound["codec_name"]) == ("h264", "aac")
    assert video["avg_frame_rate"] == "30/1" and float(video["duration"]) == 60
    assert int(video["nb_frames"]) == 1800 and len(audio) == 60 * 48000
    assert abs(float(sound["duration"]) - 60) < 0.01
    with path.open("rb") as f:
        header = f.read(256 * 1024)
        assert 0 < header.index(b"moov") < header.index(b"mdat")

    decode = ["ffmpeg", "-v", "error", "-xerror", "-threads", "2", "-i", str(path)]
    err = {key: [] for key in pics}
    cmd = decode + ["-an", "-pix_fmt", "rgb24", "-threads", "1", "-f", "rawvideo", "-"]
    # Recover the RGB value of every game pixel from the middle of
    # its enlarged block. Chroma subsampling makes edge pixels noisier.
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as reader:
        for j, (name, i) in enumerate(samples()):
            page = np.frombuffer(reader.stdout.read(WIDTH * HEIGHT * 3), dtype="u1").reshape(
                HEIGHT, WIDTH, 3
            )
            for src, x, y, s in windows(name):
                win = page[y : y + 240 * s, x : x + 256 * s].reshape(240, s, 256, s, 3)
                k = s // 2 - 1
                color = win[:, k, :, k].astype(np.int16)
                color += win[:, k + 1, :, k]
                color += win[:, k, :, k + 1]
                color += win[:, k + 1, :, k + 1]
                delta = np.abs(color - 4 * pics[src][i].astype(np.int16)).mean() / 4
                assert delta < 10, (j, src, i, delta)
                err[src].append(delta)
        assert not reader.stdout.read() and reader.wait() == 0
    audio_bytes = subprocess.check_output(decode + ["-vn", "-f", "s16le", "-"])
    real = np.frombuffer(audio_bytes, dtype="<i2")
    orig = audio.ravel()
    assert 0 <= len(real) - len(orig) <= 2048
    corr = np.corrcoef(orig[::8], real[: len(orig) : 8])[0, 1]
    assert corr > 0.975, corr
    evidence = dict(
        name=path.name,
        rom_sha256=rom,
        sha256=digest(path),
        seconds=60,
        hz=RATE,
        frames=1800,
        dimensions=[WIDTH, HEIGHT],
        cuts=[dict(source=n, first_refresh=i, output_frames=count) for n, i, count in CUTS],
        audio="Emulator PCM at 48 kHz, right window on the door test, 16 ms fades",
        audio_correlation=round(float(corr), 6),
        frames_per_source={k: len(v) for k, v in err.items()},
        worst_frame_mean_rgb_error={k: round(float(max(v)), 4) for k, v in err.items()},
    )
    path.with_suffix(".json").write_text(json.dumps(evidence, indent=2) + "\n")
    print(evidence)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for name in ("tour", "choice", "corridor", "output"):
        p.add_argument(name, type=Path)
    p.add_argument("--check-only", action="store_true")
    opt = p.parse_args()
    rom, rows, pics, pcm = sources(opt.tour, opt.choice, opt.corridor)
    track = soundtrack(pcm)
    if not opt.check_only:
        record(opt.output, rows, pics, track)
    verify(opt.output, rom, pics, track)
