"""Cold-boot the ordinary Hangar ROM twice. Change a single bit on controller 1."""

import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from cartridge import inspect
from fm2 import export
from sector_route import B, Run
from sector_verify import info, scroll_check, values


def inputs(delay=0):
    r = Run()
    for point in (
        (228, 148),
        (192, 148),
        (192, 115),
        (258, 115),
        (258, 64),
        (266, 64),
        (266, 56),
        (274, 56),
    ):
        r.walk(*point)
    r.wait(45 + delay)
    poll = len(r.keys)
    r.wait(1)
    r.wait(90)
    r.walk(328, 56)
    r.wait(16)
    r.shoot(380, 58)
    r.wait(30)
    r.turn(226)
    r.wait(24)
    r.turn(26)
    r.wait(40)
    r.turn(0)
    r.wait(45)
    closed = bytes(r.keys)
    r.keys[poll] = B
    opened = bytes(r.keys)
    assert [(i, x ^ y) for i, (x, y) in enumerate(zip(closed, opened)) if x != y] == [(poll, 64)]
    return poll, {"closed": closed, "open": opened}


def compare(traces, poll):
    a, b = traces["closed"], traces["open"]
    assert len(a) == len(b)
    # The RAM and panel must be identical up to the one changed input.
    assert a[:poll] == b[:poll]
    assert all(x["pad"] == y["pad"] for x, y in zip(a[poll + 1 :], b[poll + 1 :]))
    first = next(x["frame"] for x, y in zip(a, b) if x["full_hash"] != y["full_hash"])
    assert poll < first <= poll + 20
    assert a[first]["door_1"] == 0 < b[first]["door_1"]
    for v in (a, b):
        play = v[next(r["frame"] for r in v if r["frame"] > 92 and r["pub"] == 1) :]
        scroll_check(play)
        for k in ("missed", "late", "bad", "fault", "line218", "line222"):
            assert not any(r[k] for r in play)
        assert max(r["peak_oam"] for r in play) <= 8
        assert v[-1]["shots"] == 1 and v[-1]["ammo"] == 39
        assert v[-1]["show_yaw"] == 0 and v[-1]["show_y"] == 56 * 64
    assert values(a[poll:], "door_1") == [0]
    levels = values(b[poll:], "door_1")
    assert levels == sorted(set(levels)) and len(levels) >= 7 and levels[-1] == 72
    assert a[-1]["show_x"] == 288 * 64 - 32 and a[-1]["blocks"] == 81
    assert b[-1]["show_x"] == 328 * 64 and b[-1]["blocks"] == 0
    assert (a[-1]["show_frags"], b[-1]["show_frags"]) == (0, 1)
    assert (a[-1]["show_sector"], b[-1]["show_sector"]) == (3, 7)
    keys = "door_1 show_x show_y show_sector blocks shots show_frags show_ammo"
    return dict(
        first_different_picture=first,
        opening_heights=levels,
        closed=info(a[-1], keys),
        open=info(b[-1], keys),
    )


def test(rom, cores, dest, delay=0, video=False):
    board = inspect(rom)
    assert board["board"].startswith("MMC3")
    poll, pads = inputs(delay)
    dest.mkdir(exist_ok=True, parents=True)
    for label, pad in pads.items():
        (dest / (label + ".pad")).write_bytes(pad)
        export(rom, dest / (label + ".fm2"), "Nesdoom-Sectors", pad, label)
    results = dict(
        rom_sha256=board["rom_sha256"],
        region=board["region"],
        polls=len(pads["open"]),
        changed_poll_zero_based=poll,
        xor=64,
        pad_sha256={k: sha256(v).hexdigest() for k, v in pads.items()},
        cores={},
    )
    for i, core in enumerate(cores):
        traces = {}
        for label, pad in pads.items():
            stem = dest / (label + "-" + str(i))
            trace = stem.with_suffix(".csv")
            cmd = [core.resolve(), rom.resolve(), dest / (label + ".pad"), trace]
            if video and i == 0:
                cmd += [stem.with_suffix(".rgb"), stem.with_suffix(".s16")]
            else:
                cmd.append("no")
            log = subprocess.run(cmd, check=True, stderr=subprocess.PIPE, text=True).stderr
            ident = next(line for line in log.splitlines() if line.startswith("core="))
            with trace.open() as f:
                rows = [
                    {k: v if k.endswith("hash") else int(v) for k, v in r.items()}
                    for r in csv.DictReader(f)
                ]
            assert bytes(r["pad"] for r in rows) == pad
            traces[label] = rows
        name = ident.split(" audio=")[0][5:]
        results["cores"][name] = compare(traces, poll)
        print(board["region"], name, len(pads["open"]), "polls, only B at", poll, flush=True)
    (dest / "one-button.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("rom", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("frontends", type=Path, nargs="+")
    p.add_argument("--delay", type=int, default=0, help="extra polls to wait outside the door")
    p.add_argument(
        "--video", action="store_true", help="also save the first core's raw RGB and PCM"
    )
    a = p.parse_args()
    if a.delay < 0:
        p.error("delay must be nonnegative")
    test(a.rom, a.frontends, a.out, a.delay, a.video)
