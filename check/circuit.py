"""Audit a cold-boot Arc Fault movie from the read-only libretro trace."""

import argparse
from collections import Counter
from itertools import groupby
import json
from pathlib import Path
from profiler import read_rows, HZ


def require(condition, why):
    if not condition:
        raise ValueError(why)


def cycle(rows, pad, mode, route):
    require(len(rows) == len(pad) and len(pad) > 100, "incomplete input")
    require(
        all(
            q["frame"] == n and q["pad"] == key
            for n, (q, key) in enumerate(zip(rows, pad))
        ),
        "controller mismatch",
    )
    r = [q for q in rows[92:] if q["pub"]]
    require(92 <= r[0]["frame"] < 120 and r[0]["pub"] == 1, "unexpected boot")
    for a, b in zip(r, r[1:]):
        require(
            (b["irq"] - a["irq"]) % 256 == 1 and (b["nmi"] - a["nmi"]) % 65536 == 1,
            f"IRQ/NMI at {b['frame']}",
        )
    peak = {
        k: max(q[k] for q in r)
        for k in (
            "missed",
            "late",
            "fault",
            "bad",
            "line218",
            "line222",
            "peak_oam",
            "maxsteps",
        )
    }
    require(
        peak["peak_oam"] <= 8 and peak["maxsteps"] <= 3, "scanline or input overflow"
    )
    require(
        not any(
            peak[k] for k in ("missed", "late", "fault", "bad", "line218", "line222")
        ),
        f"fault flags {peak}",
    )
    schedule = {30: (2,), 25: (3, 2, 3, 2, 2), 20: (3,)}[mode]
    views = [next(g) for _, g in groupby(r, key=lambda q: q["pub"])]
    for k, v in enumerate(views):
        require(v["pub"] == 1 + k, f"view sequence at {v['frame']}")
        next_frame = v["frame"] + schedule[k % len(schedule)]
        if k + 1 < len(views):
            require(views[k + 1]["frame"] == next_frame, f"cadence after {v['frame']}")
        else:
            require(next_frame > r[-1]["frame"], "stalled on last view")
    game = [v for v in views if v["show_mode"] == 1 and not v["show_map"]]
    gaps = Counter(b["frame"] - a["frame"] for a, b in zip(game, game[1:]))
    facts = []
    stages = {1, 5, 9}
    lifts = {3, 7, 11}
    elevated = 0
    for bay, group in groupby(game, key=lambda q: q["show_sector"]):
        scene = list(group)
        for q in scene:
            y = q["show_y"] // 256
            if bay in (3, 5, 11):
                y = 95 - y
            h = 0
            if bay in stages:
                h = 32 * min(3, max(0, 4 - y // 8))
            if bay in lifts and y < 24:
                h = q["lift"] + 256
            require(
                q["show_feet"] == h
                and q["show_eye"] == h + 112
                and h in (0, 32, 64, 96),
                f"camera at {q['frame']}",
            )
            elevated += any(q[f"id{i}"] == i and q[f"z{i}"] > h for i in (0, 1))
        heights = sorted({q["show_feet"] // 8 for q in scene})
        gates = sorted({q["door_1"] // 8 + 32 for q in scene})
        if route == "tour":
            require(
                heights == ([0, 4, 8, 12] if bay in stages | lifts else [0]),
                f"elevations in bay {bay}",
            )
            require(
                gates[0] == 0 and gates[-1] == 16 and len(gates) >= 4,
                f"door in bay {bay}",
            )
            if bay in lifts:
                require(
                    {q["lift_stage"] for q in scene} == set(range(4)),
                    f"lift in bay {bay}",
                )
        facts.append(
            dict(
                bay=bay,
                begin=scene[0]["frame"],
                end=scene[-1]["frame"],
                frags=scene[-1]["show_frags"],
                height=heights,
                door=gates,
            )
        )
    if route == "tour":
        require([s["bay"] for s in facts] == list(range(1, 13)), "incomplete circuit")
        require(
            [s["frags"] for s in facts]
            == [4, 8, 14, 18, 24, 30, 36, 42, 50, 56, 64, 72],
            "wave counts",
        )
        require(
            elevated and len(game) == game[-1]["pub"] and views[-1]["show_mode"] == 2,
            "interrupted gameplay or no victory",
        )
        require(views[-1]["games"] == 1 and game[-1]["show_hp"] > 0, "respawn")
    elif route in ("hold", "wag"):
        poses = [
            q for q in game if q["show_sector"] == 9 and q["show_pitch"] in (-3, 3)
        ]
        require(
            len(poses) > 160 and game[-1]["show_hp"] > 0,
            "turn test did not reach the long views",
        )
        if route == "wag":
            require(len({q["show_yaw"] for q in poses}) >= 8, "insufficient turning")
    length = game[-1]["frame"] - game[0]["frame"]
    return dict(
        mode=mode,
        route=route,
        refreshes=len(rows),
        all_views=len(views),
        playing_views=len(game),
        intervals=dict(gaps),
        elapsed=round(length / HZ, 4),
        rate=round((len(game) - 1) * HZ / length, 5),
        elevated=elevated,
        peaks=peak,
        bays=facts,
    )


def compare(base, other, mode=30):
    """Core palettes and startup values in unwritten memory can differ."""
    require(len(base) == len(other), "different replay lengths")
    offset = (other[93]["nmi"] - base[93]["nmi"]) % 65536
    # The 25 Hz schedule periodically holds a finished view. At the CPU
    # sampling boundary two cores can be on adjacent sides of an in-flight
    # drawing marker ($4A). Still compare ALL displayed and gameplay data,
    # including the exact page, IRQ sequence, positions, heights and OAM.
    keep = [k for k in base[0] if k != "nmi" and not k.endswith("hash")]
    markers = Counter()
    order = [3, 13, 12, 9]  # surfaces, walls, color, waiting for OAM
    for x, y in zip(base[93:], other[93:]):
        require((y["nmi"] - x["nmi"]) % 65536 == offset, "NMI drift")
        for k in keep:
            if y[k] != x[k]:
                if (
                    mode == 25
                    and k == "phase"
                    and x[k] in order
                    and y[k] in order
                    and abs(order.index(x[k]) - order.index(y[k])) == 1
                ):
                    markers[f"{x[k]} vs {y[k]}"] += 1
                    continue
                raise ValueError(f"{k} at {x['frame']}: {x[k]} vs {y[k]}")
    return dict(
        compared=len(base) - 93,
        fields=len(keep),
        matching_fields=len(keep) - int(bool(markers)),
        adjacent_draw_marker_differences=dict(markers),
        nmi_offset=(offset + 32768) % 65536 - 32768,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pad", type=Path)
    p.add_argument("files", type=Path, nargs="+")
    p.add_argument("--mode", type=int, choices=(20, 25, 30), default=30)
    p.add_argument("--route", choices=("tour", "hold", "wag"), default="tour")
    a = p.parse_args()
    base = read_rows(a.files[0])
    stats = cycle(base, a.pad.read_bytes(), a.mode, a.route)
    stats["comparisons"] = {
        path.name: compare(base, read_rows(path), a.mode) for path in a.files[1:]
    }
    print(json.dumps(stats, indent=2))
