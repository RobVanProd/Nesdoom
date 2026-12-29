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

    # Check the packed directory against the complete walk mask, including
    # blocked positions outside the path taken in this movie.
    blocks = np.frombuffer(rom, dtype="u1", count=32768, offset=16 + 8 * 8192).reshape(-1, 4, 8)
    pairs = np.frombuffer(rom, dtype="u1", count=16384, offset=16 + 6 * 8192).reshape(2, 2, 4096)
    offsets = pairs[:, 0, :3168] + 256 * pairs[:, 1, :3168].astype(np.int32)
    assert np.all(offsets % 32 == 0)
    grid = blocks[(offsets // 32).reshape(88, 72)].transpose(0, 2, 1, 3).reshape(352, 576)
    assert grid.tobytes() == (build / "walk.bin").read_bytes()
    for r in views:
        x, y = r["show_x"] // 64, r["show_y"] // 64
        cell = int(grid[y, x])
        assert cell == r["show_cell"] < 178
        z = r["show_sector"]
        assert table("sectorCell", cell) == z
        floor = {70: r["lift"], 59: r["secret"]}.get(z, (table("sectorFloor", z) - 32) * 8)
        assert r["show_feet"] >= floor, (r["frame"], z, floor, r["show_feet"])
        assert abs(r["show_pitch"]) <= 10


def uniform_masks(build):
    """The two medium-distance strides of the guard across from lift 70."""
    chr_rom = (build / "Nesdoom.nes").read_bytes()[16 + 512 * 1024 :]

    def cells(bank, tile, width):
        # Consecutive tile pairs hold the top and bottom of each 8x16 cell.
        data = np.frombuffer(chr_rom, np.uint8, width * 32, 1024 * bank + 16 * tile)
        bits = np.unpackbits(data.reshape(width, 2, 2, 8)[..., None], axis=-1)
        pixels = bits[:, :, 0] + 2 * bits[:, :, 1]
        return np.hstack(pixels.reshape(width, 16, 8))

    # OAM chooses palette 1 on the shoulders. The Lights cartridge
    # assigns the head its own palette in the middle sprite.
    costume = "costumes=" in (build / "constants.inc").read_text()
    masks = [cells(bank, 4, 3) == 2 for bank in (6, 7)]
    if costume:
        for mask in masks:
            mask[:, 8:16] = False
    sight = np.zeros((240, 256), dtype=bool)
    # The sight is earlier in OAM and hides a few shirt pixels.
    sight[100:116, 124:132] = cells(4, 36, 1) != 0
    return masks, sight


def image_check(pictures, views, stats, build):
    """Detect the moving edges in the *unannotated* 256x240 frames.

    The reference core uses the default Nestopia palette. Ignore HUD,
    weapon, and the side wall. Search for full-width bands of warm slashes
    in the first door, then for the green soldier opposite the lift.
    """

    # A hazard tile is four ochre pixels followed by four black pixels,
    # rotated left by one pixel on each scanline. Check its phase in all
    # twelve columns, allowing for the pistol in the middle of the screen.
    dy, dx = np.indices((8, 96))

    a, b = stats["movers"]["door_1"]["intermediate"]
    door = [v for v in views if a - 10 <= v["frame"] <= b + 12]
    striped = {}
    for v in door:
        y = v["door_1"]
        if y in striped:
            continue
        area = pictures[v["frame"], 16:160, 80:176].astype(np.int16)
        warm = (area[:, :, 0] > 176) & (area[:, :, 1] > 100) & (area[:, :, 2] < 60)
        black = (area < 16).all(axis=2)
        hazard = (dx + dy + v["scroll_x"]) % 8 < 4
        pattern = np.where(hazard, warm.reshape(-1, 8, 96), black.reshape(-1, 8, 96))
        bands = np.where(pattern.sum(axis=(1, 2)) >= 8 * 72)[0]
        assert len(bands) == 1, (v["frame"], y, bands)
        striped[y] = int(bands[0]) * 8 + 23
    assert list(striped) == list(range(0, 73, 8))
    ys = list(striped.values())
    assert all(a > b for a, b in zip(ys, ys[1:])) and ys[0] - ys[-1] >= 90, striped

    start, stop = stats["movers"]["lift"]["stationary"]
    soldier = {}
    masks, sight = uniform_masks(build)
    matched = [0, 0]
    for v in views:
        if start <= v["frame"] <= stop:
            area = pictures[v["frame"], :142, 73:130].astype(np.int16)
            green = (area[:, :, 1] > 135) & (area[:, :, 1] > area[:, :, 0] + 110)
            uniform = np.where(green.sum(axis=1) >= 4)[0]
            slot = next((s for s in "01" if v["id" + s] == 2), None)
            if slot is None:
                assert not len(uniform)
                continue
            assert len(uniform) and v["z" + slot] == -48
            y, x = v["sy" + slot] + 1, v["sx" + slot] - 12 - v["scroll_x"]
            patch = pictures[v["frame"], y : y + 16, x : x + 24].astype(np.int16)
            shirt = (patch[:, :, 1] > 135) & (patch[:, :, 1] > patch[:, :, 0] + 110)
            hidden = sight[y : y + 16, x : x + 24]
            matches = [
                i for i, mask in enumerate(masks) if np.array_equal(shirt, mask & ~hidden)
            ]
            assert len(matches) == 1, (v["frame"], x, y, matches)
            matched[matches[0]] += 1
            first = np.where(shirt.sum(axis=1) >= 4)[0]
            assert len(first) and uniform[0] == y + first[0]
            soldier[v["lift"]] = int(uniform[0])
    assert all(matched), matched
    ys = list(soldier.values())
    assert len(ys) >= 9 and ys[-1] - ys[0] >= 40 and all(b > a for a, b in zip(ys, ys[1:])), soldier
    return dict(
        door_last_stripe_row_by_ceiling=striped,
        guard_first_green_row_by_lift_floor=soldier,
        matching_guard_poses=matched,
    )


def motion_check(pictures, rows):
    """Audit every unchanged page and every pan using the actual RGB frames."""
    active = [r for r in rows if r["frame"] > 92 and r["pub"]]
    pans = 0
    for a, b in zip(active, active[1:]):
        i, j = a["frame"], b["frame"]
        p, q = pictures[i], pictures[j]
        if not b["show_map"]:
            for edge in (q[8:208, :8], q[8:208, -8:]):
                assert (edge == q[8, 0]).all(), (j, "uncovered edge")
        if a["pub"] != b["pub"]:
            continue
        if a["scroll_x"] == b["scroll_x"]:
            assert np.array_equal(p, q), (j, "changed during upload")
            continue
        pans += 1
        assert not b["show_map"]
        assert np.array_equal(p[:8], q[:8]) and np.array_equal(p[208:], q[208:])
        # Compare the entire shared area except where the fixed sight,
        # pistol or muzzle flash can cover the moving picture.
        dx = b["scroll_x"] - a["scroll_x"]
        left, right = 8 + max(0, dx), 248 + min(0, dx)
        diff = (p[:, left:right] != q[:, left - dx : right - dx]).any(axis=2)
        diff[100:116, 124 + min(dx, 0) - left : 132 + max(dx, 0) - left] = False
        diff[160:208, 100 + min(dx, 0) - left : 156 + max(dx, 0) - left] = False
        assert not diff[8:208].any(), (i, j, dx)
    return pans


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
    assert motion_check(pics, rows) == stats["fine_scroll_steps"]
    if not full:
        stats["rgb_measurements"] = image_check(pics, views, stats, build)
    active = [v for v in views if not v["show_map"] and v["show_mode"] == 1]
    intervals = [
        (v["frame"] - u["frame"])
        for u, v in zip(views, views[1:])
        if not u["show_map"] and u["show_mode"] == 1
    ]
    refreshes = [
        (a, b)
        for a, b in zip(rows, rows[1:])
        if a["frame"] >= stats["first_view"] and a["show_mode"] == 1 and not a["show_map"]
    ]
    assert len(refreshes) == sum(intervals)
    changes = sum(a["view_hash"] != b["view_hash"] for a, b in refreshes)
    scroll_changes = sum(
        a["pub"] == b["pub"] and a["view_hash"] != b["view_hash"] for a, b in refreshes
    )
    stats.update(meta)
    stats.update(
        core=log.splitlines()[1],
        fps=HZ,
        seconds=round(count / HZ, 5),
        rgb_size=[256, 240],
        audio_peak=[int(pcm.min()), int(pcm.max())],
        play_views=len(active),
        play_refreshes=len(refreshes),
        play_picture_changes=changes,
        play_scroll_changes=scroll_changes,
        play_picture_change_rate=round(HZ * changes / len(refreshes), 3),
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
