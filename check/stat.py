"""Audit the CPU and PPU deadlines in a .trace + .csv pair.

Report foreground time for all submissions and separately for the submissions
that reached a visible, active play frame. A field is one NTSC refresh.
"""

import argparse
from collections import Counter
import json
from pathlib import Path
import sys
from profiler import read_trace, read_rows, desc, HZ
from circuit import require

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "verify"))
from sector_timing import analyze as audit


def stats(prefix):
    require(__debug__, "The video audit needs Python assertions enabled")
    path = Path(str(prefix) + ".trace")
    periods, ticks = read_trace(path)
    rows = read_rows(Path(str(prefix) + ".csv"))
    views = [
        b for a, b in zip(rows, rows[1:]) if b["pub"] > a["pub"] and a["frame"] >= 92
    ]
    require(
        1 < len(views) <= len(ticks) <= len(views) + 1,
        "mismatched submission and view totals",
    )
    require(
        all(
            v["pub"] == i + 1 and t["frame"] <= v["frame"]
            for i, (t, v) in enumerate(zip(ticks, views))
        ),
        "view sequence",
    )
    gaps = Counter(b["frame"] - a["frame"] for a, b in zip(views, views[1:]))
    play = [
        t for t, v in zip(ticks, views) if v["show_mode"] == 1 and not v["show_map"]
    ]
    require(play and all(t["active"] for t in play), "missing active view markers")
    peaks = {
        k: max(v[k] for v in rows[views[0]["frame"] :])
        for k in "late missed bad fault peak_oam line218 maxsteps blocks".split()
    }
    require(
        not any(peaks[k] for k in ("late", "missed", "bad", "fault", "line218")), peaks
    )
    require(peaks["peak_oam"] <= 8, peaks)
    # Absolute frame offsets are unneeded here. Those four markers tell
    # the same-frame PPU deadline reader when each half-transfer ends.
    video = audit(
        (
            f"MARK {v} {int(stamp)//12}"
            for line in path.read_text().splitlines()
            if line.startswith("M ")
            for _, v, stamp in [line.split()]
            if int(v) <= 8
        ),
        "NTSC",
    )
    require(
        video["completed_views"] == len(views) and video["submissions"] == len(ticks),
        video,
    )
    by_number = {p["frame"]: p for p in periods}
    interrupts = {}
    if "busy" in play[0]:
        # Count completed IRQ/NMI work from one HUD interrupt until the
        # next displayed page. The very first view has no previous page.
        for a, b in zip(views, views[1:]):
            if (
                a["show_mode"] != 1
                or b["show_mode"] != 1
                or a["show_map"]
                or b["show_map"]
            ):
                continue
            window = [by_number[x] for x in range(a["frame"], b["frame"])]
            require(
                sum(x["transfers"] for x in window) == 2
                and all(x["nmi"] == 1 for x in window),
                window,
            )
            interrupts.setdefault(len(window), []).append(
                sum(x["interrupt"] for x in window)
            )
    stages = (
        "sim",
        "geometry_actors",
        "paint_sprites",
        "draw",
        "total",
        "busy",
        "oam_wait",
        "pacing_wait",
        "queue",
        "grid",
        "walls",
        "color",
        "sprites",
    )

    def costs(data):
        return {k: desc([t[k] for t in data if k in t]) for k in stages if k in play[0]}

    return dict(
        refreshes=len(rows),
        intervals=gaps,
        hz=round(HZ * sum(gaps.values()) / sum(n * c for n, c in gaps.items()), 5),
        peaks=peaks,
        video=video,
        all_submissions=costs(ticks),
        playing=costs(play),
        interrupts_by_refreshes={k: desc(g) for k, g in interrupts.items()},
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prefix", type=Path)
    print(json.dumps(stats(**vars(parser.parse_args())), indent=2))
