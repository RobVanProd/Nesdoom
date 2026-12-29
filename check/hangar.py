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

    # The controller polls are fixed. Page flips can straddle takeoff,
    # landing and camera settling as the cost of a view changes. Bound the
    # two flights by the actual route through the armor gallery.
    def entry(sector, after):
        for r in rows[after:]:
            if r["show_sector"] == sector:
                return r["frame"]
        raise ValueError(f"missing sector {sector} after refresh {after}")

    flight = list(zip((24, 42, 43, 25, 26, 27, 36, 35), range(-8, 105, 16)))

    def grounded(start, stop, steps):
        view = rows[start:stop]
        # A display page can catch a falling player halfway through a
        # 16-unit drop, or still standing at the previous height. Require
        # a monotone move between the adjacent floors and a settled eye
        # on *every* tread. An ascent steps up immediately.
        previous = steps[0][1]
        for sector, z in steps:
            entry_feet = [r["show_feet"] for r in view if r["show_sector"] == sector]
            require(
                all(h == z or (z < h <= previous and (h - z) % 8 == 0) for h in entry_feet)
                and all(a >= b for a, b in zip(entry_feet, entry_feet[1:])),
                f"feet on sector {sector}: {entry_feet}",
            )
            previous = z
        require(
            [s for s, _ in groupby(r["show_sector"] for r in view)]
            == [s for s, _ in steps],
            "skipped or reversed a stair sector",
        )
        result = []
        for sector, z in steps:
            for r in view:
                if (r["show_sector"], r["show_feet"], r["show_eye"]) == (
                    sector,
                    z,
                    z + 40,
                ):
                    result.append([r["frame"], z])
                    break
            else:
                raise ValueError(f"camera never settled on sector {sector} at {z}")
        return result

    lower = entry(24, 93)
    gallery = entry(29, lower)
    pedestal = entry(32, gallery)
    landing = entry(35, pedestal)
    lobby = entry(41, landing)
    ascent = grounded(lower, gallery, flight)
    descent = grounded(landing, lobby, flight[::-1])
    guard = next(
        r
        for r in rows[lower:gallery]
        if r["show_feet"] < 104
        and any(r[f"id{i}"] < 29 and r[f"z{i}"] == 104 for i in (0, 1))
    )
    aim = [
        r
        for r in rows[landing:lobby]
        if r["show_sector"] == 35
        and r["show_yaw"] == 0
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
        releases = {
            "a69c56534ea8077d24ded252562a765b0be8c43420f88f02ea595a3c2f68f5ed": "compact_hud",
            "81bda49f17d2597b5179f3de8392acb4b2ca586373d7bb22a3d9a88fbcc960ca": "renderer_lab",
        }
        release = releases.get(old["board"]["rom_sha256"])
        require(release, "expected the NTSC compact HUD or renderer lab baseline")
        result[release] = old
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
