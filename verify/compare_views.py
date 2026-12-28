"""Compare the first MMC3 release and this one with identical corridor inputs."""

from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image, ImageDraw
from button_film import (
    BG,
    SUB,
    INK,
    AMBER,
    MINT,
    LINE,
    LEFT,
    RIGHT,
    TOP,
    WIDTH,
    HEIGHT,
    encode_windows,
    label,
)
from capture import digest
from corridor import buttons, START_VIEW, END_VIEW
from sector_capture import HZ, rows_for

ORIGINAL = "31e7502f6a577af9be014ac4bf97a1733e2d9e4e2df66252620d6758c1bb0408"


def explain(i):
    return next(
        s
        for t, s in (
            (312, "The ceiling lights and floor seams move with the camera."),
            (531, "Watch the copper panels as the camera turns."),
            (650, "A tap of B raises the door in both games."),
            (960, "The two builds get the same movement and fire commands."),
            (1345, "The monitors now have individual frames, graphs and meters."),
            (1660, "The NES scrolls the picture while it draws the next view."),
            (1847, "Both cartridges use the same memory and mapper."),
            (2050, "Four tile patterns animate the green waste."),
            (END_VIEW, "Both runs finish with 13 hits at the same position."),
        )
        if t > i
    )


def draw(i, pictures, hashes):
    page = Image.new("RGB", (WIDTH, HEIGHT), BG)
    d = ImageDraw.Draw(page)
    label(d, LEFT, 27, "NESDOOM    /    E1M1    +    HANGAR", 20, MINT, "label")
    label(d, WIDTH - LEFT, 27, "NTSC   /   MMC3   /   NESTOPIA 2.0", 20, SUB, "label", "rt")
    label(d, LEFT - 2, 65, "One route, two builds", 46)
    label(d, WIDTH - LEFT, 80, f"POLL  {i+1:>4} / 2254", 21, INK, "label", "rt")
    for j, (x, color, name) in enumerate(
        ((LEFT, AMBER, "First MMC3 build"), (RIGHT, MINT, "Fidelity build"))
    ):
        d.rectangle((x, 132, x + 5, 155), fill=color)
        label(d, x + 18, 133, name, 26, color)
        label(d, x + 512, 137, hashes[j][:12], 19, SUB, "mono", "rt")
        d.rectangle((x - 1, TOP - 1, x + 512, TOP + 480), outline=LINE)
        page.paste(
            Image.fromarray(pictures[j][i]).resize((512, 480), Image.Resampling.NEAREST), (x, TOP)
        )
    label(d, LEFT, 690, explain(i), 29)
    d.rectangle((LEFT, 753, WIDTH - LEFT, 757), fill=LINE)
    d.rectangle(
        (
            LEFT,
            753,
            LEFT + round((WIDTH - 2 * LEFT) * (i - START_VIEW) / (END_VIEW - START_VIEW)),
            757,
        ),
        fill=MINT,
    )
    label(d, LEFT, 804, "IDENTICAL CONTROLLER INPUT FROM POWER-ON", 19, SUB, "label")
    label(d, WIDTH - LEFT, 804, "AUDIO FROM THE RIGHT", 19, SUB, "label", "rt")
    return page


def render(original, frontend, dest, reuse):
    d = dest / "earlier"
    d.mkdir(exist_ok=True)
    assert digest(original) == ORIGINAL
    assert (dest / "replay.pad").read_bytes() == buttons()
    if not reuse:
        result = subprocess.run(
            [
                frontend.resolve(),
                original.resolve(),
                dest / "replay.pad",
                d / "trace.csv",
                d / "raw.rgb",
            ],
            check=True,
            stderr=subprocess.PIPE,
            text=True,
        )
        (d / "capture.log").write_text(result.stderr)
    meta = json.loads((dest / "capture.json").read_text())
    assert meta["sha256"]["raw.rgb"] == digest(dest / "raw.rgb")
    hashes = [ORIGINAL, meta["rom_sha256"]]
    stats = []
    pictures = []
    start, end = START_VIEW, END_VIEW
    for t in (d, dest):
        log = (t / "capture.log").read_text()
        assert "core=Nestopia 2.0.0" in log and "MARK " not in log and "NTSC=1 60.0988" in log
        rows = rows_for(t)
        assert bytes(r["pad"] for r in rows) == buttons()
        assert all(
            not r[k] for r in rows[start:] for k in ("late", "missed", "bad", "fault", "blocks")
        )
        assert all(r["peak_oam"] <= 8 for r in rows[start:])
        last = rows[end - 1]
        assert (last["show_x"], last["show_y"], last["show_yaw"]) == (30087, 9302, 86)
        assert last["show_frags"] == last["shots"] == 13
        pics = np.memmap(t / "raw.rgb", mode="r", dtype="u1").reshape(len(rows), 240, 256, 3)
        pictures.append(pics)
        views = last["pub"] - rows[start]["pub"]
        changes = sum(
            a["view_hash"] != b["view_hash"]
            for a, b in zip(rows[start : end - 1], rows[start + 1 : end])
        )
        stats.append(
            dict(
                new_views=views,
                view_rate=round(views * HZ / (end - start), 3),
                picture_changes=changes,
                raw_sha256=digest(t / "raw.rgb"),
            )
        )
    ids = [start + int((i + 0.5) * HZ / 30) for i in range(round((end - start) * 30 / HZ))]
    path = dest / "Before-and-after.mp4"
    audio = np.memmap(dest / "sound.s16", dtype="<i2", mode="r").reshape(-1, 2)
    worst = encode_windows(
        path,
        "Nesdoom | One route, two builds",
        ids,
        pictures,
        lambda i: draw(i, pictures, hashes),
        audio,
        start,
        d / "excerpt.s16",
    )
    report = dict(
        name=path.name,
        sha256=digest(path),
        rom_sha256=hashes,
        controller_sha256=digest(dest / "replay.pad"),
        frames_per_window=len(ids),
        hz=30,
        source_range=[ids[0], ids[-1]],
        builds=stats,
        worst_frame_mean_rgb_error=[round(v, 4) for v in worst],
    )
    path.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
    print(report)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("original", type=Path)
    p.add_argument("frontend", type=Path)
    p.add_argument("corridor", type=Path)
    p.add_argument("--reuse", action="store_true")
    a = p.parse_args()
    render(a.original, a.frontend, a.corridor, a.reuse)
