"""Separate camera motion, new display pages and RGB changes in a Vault tour."""

import argparse
from itertools import groupby
import json
from pathlib import Path
from circuit import require, cycle
from profiler import read_rows


def motion(csv):
    rows = read_rows(csv)
    pad = Path(__file__).resolve().parent / "inputs/arc/lit30.pad"
    tour = cycle(rows, pad.read_bytes(), 30, "tour")
    active = [
        q for q in rows[92:] if q["pub"] and q["show_mode"] == 1 and not q["show_map"]
    ]
    pages = [next(g) for k, g in groupby(active, lambda v: v["pub"])]
    require(
        len(pages) == tour["playing_views"]
        and len(active) == 1 + active[-1]["frame"] - active[0]["frame"],
        "noncontiguous input",
    )

    def changed(data, fields):
        return sum(any(a[k] != b[k] for k in fields) for a, b in zip(data, data[1:]))

    fields = ["show_x", "show_y", "show_yaw", "show_pitch", "show_eye"]
    # The game increments an 8-bit shot counter, once per round. It wraps
    # once on this route. Reject restarts or jumps disguised as shots.
    deltas = [b["shots"] - a["shots"] for a, b in zip(active, active[1:])]
    require(
        active[0]["shots"] == 0 and set(deltas) == {0, 1, -255},
        "shot counter discontinuity",
    )
    shots = sum(d % 256 for d in deltas)
    require(shots == 483 and deltas.count(-255) == 1, "unexpected tour shot count")
    return dict(
        first_refresh=active[0]["frame"],
        last_refresh=active[-1]["frame"],
        refreshes=len(active),
        refreshes_with_direction=sum(bool(v["pad"] & 15) for v in active),
        refreshes_with_fire=sum(bool(v["pad"] & 128) for v in active),
        refresh_gaps=len(active) - 1,
        refresh_gaps_with_rgb_change=changed(active, ["view_hash"]),
        page_gaps=len(pages) - 1,
        page_gaps_with_camera_change=changed(pages, fields),
        page_gaps_with_position_change=changed(pages, fields[:2]),
        page_gaps_with_turn=changed(pages, ["show_yaw"]),
        page_gaps_with_rgb_change=changed(pages, ["view_hash"]),
        page_gaps_with_camera_and_shot_counter_change=sum(
            b["shots"] != a["shots"] and any(a[k] != b[k] for k in fields)
            for a, b in zip(pages, pages[1:])
        ),
        shots=shots,
        shot_counter_end=active[-1]["shots"],
        shot_wraps=deltas.count(-255),
        defeated=active[-1]["show_frags"],
        lowest_hp=min(q["show_hp"] for q in active),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv", type=Path)
    print(json.dumps(motion(p.parse_args().csv), indent=2))
