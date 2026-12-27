"""Capture and audit real Nestopia callbacks for the two sector input movies."""

from argparse import ArgumentParser
import csv
from pathlib import Path
import subprocess
import json

import numpy as np

from capture import COLORS, SCALE, digest, encode, inputs
from cartridge import inspect
from sector_route import run
from sector_verify import check, published

HZ = 60.0988139


def rows_for(dest):
    with (dest / "trace.csv").open() as f:
        return [
            {k: v if k.endswith("hash") else int(v) for k, v in r.items()}
            for r in csv.DictReader(f)
        ]


def record(build, frontend, dest, full):
    dest.mkdir(exist_ok=True, parents=True)
    pad = dest / "replay.pad"
    pad.write_bytes(run(full).keys)
    args = [
        frontend.resolve(),
        (build / "Nesdoom.nes").resolve(),
        pad,
        dest / "trace.csv",
        dest / "raw.rgb",
        dest / "sound.s16",
    ]
    result = subprocess.run(args, check=True, stderr=subprocess.PIPE, text=True)
    (dest / "capture.log").write_text(result.stderr)


def locate(build, views):
    # Independently locate each displayed player position in the ROM.
    rom = (build / "Nesdoom.nes").read_bytes()
    bank5 = rom[16 + 5 * 8192 : 16 + 6 * 8192]
    const = dict(line.split("=$") for line in (build / "constants.inc").read_text().splitlines())

    def table(key, i):
        return bank5[int(const[key], 16) - 0xA000 + i]

    for r in views:
        x, y = r["show_x"] // 64, r["show_y"] // 64
        cell = rom[16 + 6 * 8192 + y * 576 + x]
        assert cell == r["show_cell"] < 178
        z = r["show_sector"]
        assert table("sectorCell", cell) == z
        floor = {70: r["lift"], 59: r["secret"]}.get(z, (table("sectorFloor", z) - 32) * 8)
        assert r["show_feet"] >= floor, (r["frame"], z, floor, r["show_feet"])
        assert abs(r["show_pitch"]) <= 10


def image_check(pictures, views, stats):
    """Detect the moving edges in the *unannotated* 256x240 frames.

    The reference core uses the default Nestopia palette. Ignore HUD,
    weapon, and the side wall. Search for full-width bands of warm slashes
    in the first door, then for the red soldier opposite the lift.
    """

    def red_rows(i, l, r):
        area = pictures[i, :, l:r, :].astype(np.int16)
        return (area[:, :, 0] > area[:, :, 1] + 30).sum(axis=1)

    a, b = stats["movers"]["door_1"]["intermediate"]
    door = [v for v in views if a - 10 <= v["frame"] <= b + 12]
    striped = {}
    for v in door:
        y = v["door_1"]
        if y in striped:
            continue
        # Six scanlines of diagonal hazard pattern per 8-pixel tile.
        mask = red_rows(v["frame"], 80, 176)[16:160] >= 32
        edge = np.diff(np.pad(mask.astype(int), (1, 1)))
        blocks = [
            int(e) + 15
            for s, e in zip(np.where(edge == 1)[0], np.where(edge == -1)[0])
            if e - s >= 5
        ]
        assert blocks, (v["frame"], y)
        striped[y] = blocks[-1]
    assert list(striped) == list(range(0, 73, 8))
    ys = list(striped.values())
    assert all(a > b for a, b in zip(ys, ys[1:])) and ys[0] - ys[-1] >= 90, striped

    start, stop = stats["movers"]["lift"]["stationary"]
    soldier = {}
    for v in views:
        if start <= v["frame"] <= stop:
            red = np.where(red_rows(v["frame"], 73, 130)[:142] >= 5)[0]
            slot = next((s for s in "01" if v["id" + s] == 2), None)
            if slot is None:
                assert not len(red)
                continue
            assert len(red) and v["z" + slot] == -48
            assert int(red[0]) == v["sy" + slot] + 1
            soldier[v["lift"]] = int(red[0])
    ys = list(soldier.values())
    assert len(ys) >= 9 and ys[-1] - ys[0] >= 40 and all(b > a for a, b in zip(ys, ys[1:])), soldier
    return dict(door_last_stripe_row_by_ceiling=striped, guard_first_red_row_by_lift_floor=soldier)


def audit(build, dest, full):
    meta = inspect(build / "Nesdoom.nes")
    assert meta["region"] == "NTSC" and meta["board"].startswith("MMC3")
    route = "sweep" if full else "demo"
    log = (dest / "capture.log").read_text()
    assert "core=Nestopia " in log and "MARK " not in log
    assert "NTSC=1 60.0988" in log and "audio=48000.0 Hz" in log and "256x240" in log
    rows = rows_for(dest)
    count = len(rows)
    assert bytes(r["pad"] for r in rows) == (dest / "replay.pad").read_bytes() == run(full).keys
    assert (dest / "trace.csv").read_bytes() == (build / (route + "-0.csv")).read_bytes()
    assert (dest / "raw.rgb").stat().st_size == count * 256 * 240 * 3
    pics = np.memmap(dest / "raw.rgb", dtype="u1", mode="r", shape=(count, 240, 256, 3))
    pcm = np.memmap(dest / "sound.s16", dtype="<i2", mode="r")
    assert abs(len(pcm) / 96000 - count / HZ) < 0.01
    assert -32768 < pcm.min() < -500 and 500 < pcm.max() < 32767
    views = published(rows)
    locate(build, views)
    stats = check(route, rows, "NTSC", None)
    if not full:
        stats["rgb_measurements"] = image_check(pics, views, stats)
    active = [v for v in views if not v["show_map"] and v["show_mode"] == 1]
    intervals = [
        (v["frame"] - u["frame"])
        for u, v in zip(views, views[1:])
        if not u["show_map"] and u["show_mode"] == 1
    ]
    stats.update(meta)
    stats.update(
        core=log.splitlines()[1],
        fps=HZ,
        seconds=round(count / HZ, 5),
        rgb_size=[256, 240],
        audio_peak=[int(pcm.min()), int(pcm.max())],
        play_views=len(active),
        play_view_rate=round(HZ * len(intervals) / sum(intervals), 3),
    )
    stats["sha256"] = {
        k: digest(dest / k) for k in ("replay.pad", "trace.csv", "raw.rgb", "sound.s16")
    }
    (dest / "capture.json").write_text(json.dumps(stats, indent=2) + "\n")
    print(
        route,
        count,
        "refreshes,",
        len(views),
        "published views,",
        stats["play_view_rate"],
        "play views/s",
        flush=True,
    )
    return stats


def clean(dest, full):
    name = "Hangar-29" if full else "Hangar-uncut"
    args = inputs(dest) + ["-vf", SCALE + "," + COLORS]
    args += encode(
        "Nesdoom | E1M1 Hangar | " + ("29 enemies" if full else "Heights") + " | NTSC Nestopia",
        dest / (name + ".mp4"),
    )
    subprocess.run(args, check=True)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("build", type=Path)
    p.add_argument("frontend", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--reuse", action="store_true", help="audit existing raw capture")
    p.add_argument("--raw-only", action="store_true")
    p.add_argument("--full", action="store_true", help="use the 29-kill route")
    a = p.parse_args()
    if not a.reuse:
        record(a.build, a.frontend, a.output, a.full)
    audit(a.build, a.output, a.full)
    if not a.raw_only:
        clean(a.output, a.full)
