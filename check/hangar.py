"""Measure NTSC page changes and verify each Hangar height demonstration.

Give a directory containing CSV and TRACE pairs from build/tools/profile.
The movie and the cartridge run first. This reader can only inspect their output.
"""

import argparse
from hashlib import sha256
from itertools import groupby
import json
from pathlib import Path
import sys

from circuit import require
from profiler import analyze, read_rows

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "verify"))
ROUTES = ("demo", "sweep", "corridor", "overlook")


def staircase(rows):
    def sequence(start, stop, field, expected):
        values = []
        for key, same in groupby(rows[start:stop], key=lambda r: r[field]):
            values.append([next(same)["frame"], key])
        require(
            [v for _, v in values] == list(expected), f"{field} from {start}: {values}"
        )
        return values

    flight = list(range(-8, 105, 16))
    ascent = sequence(465, 1510, "show_feet", flight)
    descent = sequence(1690, 2110, "show_feet", reversed(flight))
    for frame, feet in ascent + descent:
        require(rows[frame]["show_eye"] == feet + 40, "camera did not ride the stair")
    guard = next(
        r
        for r in rows[1180:1524]
        if r["show_feet"] < 104
        and any(r[f"id{i}"] < 128 and r[f"z{i}"] == 104 for i in (0, 1))
    )
    aim = [
        r
        for r in rows[1690:1910]
        if r["show_yaw"] == 0
        and r["show_pitch"] == -10
        and r["show_feet"] == 104
        and r["show_eye"] == 144
    ]
    require(aim and rows[ascent[-1][0]]["show_yaw"] == 128, "missing view back down")
    door = sequence(2955, 3350, "door_1", range(0, 73, 8))
    require(
        any(r["show_sector"] == 4 for r in rows[door[-1][0] : 3350]),
        "missed door crossing",
    )
    lift = [r for r in rows[5860:6250] if r["show_sector"] == 70]
    require(
        lift and len(lift) == lift[-1]["frame"] - lift[0]["frame"] + 1,
        "interrupted ride",
    )
    height = sequence(
        lift[0]["frame"], lift[-1]["frame"] + 1, "show_feet", range(-48, 105, 8)
    )
    require(all(r["show_eye"] == r["show_feet"] + 40 for r in lift), "camera lost lift")
    require(rows[-1]["show_mode"] == 2, "missing exit")
    return dict(
        units="Map units. Each pair is a zero-based refresh and a value.",
        player_ascent=ascent,
        player_descent=descent,
        guard=dict(frame=guard["frame"], feet=guard["show_feet"], guard=104),
        look_down=dict(frame=aim[0]["frame"], eye=144, feet=104, yaw=0, tilt=-10),
        door_sector_4=door,
        player_on_sector_70=height,
        exit_frags=rows[-1]["show_frags"],
    )


def read(folder, validate):
    out = dict(board=json.loads((folder / "board.json").read_text()), routes={})
    for name in ROUTES:
        pad = (ROOT / "check" / "inputs" / (name + ".pad")).read_bytes()
        rows = read_rows(folder / (name + ".csv"))
        require(
            len(pad) == len(rows)
            and all(
                r["frame"] == i and r["pad"] == b
                for i, (r, b) in enumerate(zip(rows, pad))
            ),
            f"input disagreement in {name}",
        )
        out["routes"][name] = dict(
            input_sha256=sha256(pad).hexdigest(), **analyze(name, folder)
        )
        if name == "demo" and validate:
            out["heights"] = staircase(rows)
    return out


def report(current, baseline=None):
    result = dict(installed=read(current, True))
    if baseline:
        old = read(baseline, False)
        require(
            old["board"]["rom_sha256"]
            == "a69c56534ea8077d24ded252562a765b0be8c43420f88f02ea595a3c2f68f5ed",
            "baseline is not NTSC compact-hud",
        )
        result["compact_hud"] = old
        result["rates"] = {
            route: [
                src["routes"][route]["new_views"]["rate"]
                for src in (old, result["installed"])
            ]
            for route in ROUTES
        }
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("current", type=Path)
    p.add_argument("--baseline", type=Path)
    print(json.dumps(report(**vars(p.parse_args())), indent=2))
