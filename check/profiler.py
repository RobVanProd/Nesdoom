"""Inspect timing at each NTSC refresh of Nesdoom. Count interrupts exactly once."""

from pathlib import Path
import numpy as np
import csv
from collections import Counter

BASE = Path(__file__).resolve().parent
HZ = 60.09881390


def read_trace(file):
    offset = interrupt = outer = last = 0
    depth = fno = 0
    sample = None
    ticks = []
    periods = []
    snap = []
    frames = []
    for ln in file.read_text().splitlines():
        if ln[:2] not in ("F ", "I ", "R ", "M "):
            continue
        k, val, stamp = ln.split()
        v = int(val)
        if k == "F":
            assert v == 12
            offset += int(stamp)
            fno += 1
            continue
        t = offset + int(stamp)
        assert last <= t and not t % 12, (last, t)
        last = t
        if k == "I":
            if not depth:
                outer = t
            depth += 1
            # The first MMC3 IRQ selects the short or tall panel. The
            # transfer IRQ remains near 321600 master ticks in either case.
            if v == 0 and (
                288000 < int(stamp) < 292000 or 300000 < int(stamp) < 317000
            ):
                assert depth == 1
                if sample:
                    sample["interrupt"] = (interrupt - sample.pop("start")) // 12
                    periods.append(sample)
                sample = dict(frame=fno, start=interrupt, transfers=0, nmi=0)
            elif sample and v:
                sample["nmi"] += 1
        if k == "R":
            depth -= 1
            assert depth >= 0
            if not depth:
                interrupt += t - outer
        if k == "M":
            if v == 5:
                assert sample is not None, "transfer before HUD IRQ"
                sample["transfers"] += 1
            if v in [1, 2, 3, 4, 8, 9, 10, 11, 12, 13]:
                assert not depth
                if v == 1:
                    snap = {}
                snap[v] = (t - interrupt) // 12
                if v == 8:
                    row = dict(frame=fno, active=(2 in snap))
                    if row["active"]:
                        row.update(
                            sim=snap[2] - snap[1],
                            geometry_actors=snap[3] - snap[2],
                            paint_sprites=snap[4] - snap[3],
                            submit=snap[8] - snap[4],
                            total=snap[8] - snap[1],
                            draw=snap[4] - snap[2],
                        )
                    if 9 in snap and 11 in snap:
                        row.update(
                            grid=snap[13] - snap[3],
                            walls=snap[12] - snap[13],
                            color=snap[9] - snap[12],
                            sprites=snap[4] - snap[10],
                            oam_wait=snap[10] - snap[9],
                            pacing_wait=snap[11] - snap[4],
                            queue=snap[8] - snap[11],
                        )
                        row["draw"] -= row["oam_wait"]
                        row["busy"] = row["draw"] + row["queue"] + row["sim"]
                    ticks.append(row)
    return periods, ticks


def read_rows(path):
    return [
        {k: int(v) if not k.endswith("hash") else v for k, v in r.items()}
        for r in csv.DictReader(path.open())
    ]


def window(rows, name):
    if name == "overlook":
        from overlook import overlook

        keys, sweeps = overlook()
        assert bytes(r["pad"] for r in rows) == keys
        return [(l + 20, h - 20) for l, h, y, pitch in sweeps]
    if name == "corridor":
        return [(108, 2195)]
    return [(93, len(rows))]


def desc(a):
    if not len(a):
        return {}
    return dict(
        n=len(a),
        mean=round(float(np.mean(a)), 2),
        median=round(float(np.median(a)), 2),
        p95=round(float(np.percentile(a, 95)), 2),
        max=int(max(a)),
        min=int(min(a)),
    )


def rates(gaps):
    return dict(
        n=len(gaps),
        delta_refresh=sorted(Counter(gaps).items()),
        rate=round(HZ * len(gaps) / sum(gaps), 4),
        over3=sum(g > 3 for g in gaps),
        pct_slow=round(100 * np.mean(np.array(gaps) > 3), 2),
        longest_ms=round(1000 * max(gaps) / HZ, 2),
    )


def analyze(name, base=BASE):
    rows = read_rows(base / (name + ".csv"))
    views = [
        r
        for a, r in zip(rows, rows[1:])
        if r["frame"] > 92 and r["pub"] and a["pub"] != r["pub"]
    ]
    per, ticks = read_trace(base / (name + ".trace"))
    assert len(views) <= len(ticks) <= len(views) + 1 and all(
        t["active"] == (not v["show_map"]) for t, v in zip(ticks, views)
    )
    spans = window(rows, name)
    gaps = []
    budget = []
    all_v = []
    wi3 = []
    for lo, hi in spans:
        chosen = [(v, t) for v, t in zip(views, ticks) if lo <= v["frame"] < hi]
        for (v, t), (u, y) in zip(chosen, chosen[1:]):
            if v["show_mode"] == 1 and not v["show_map"]:
                dt = u["frame"] - v["frame"]
                gaps.append(dt)
                all_v.append(t)
                if dt == 3:
                    wi3.append(t)
        for j, x in enumerate(per[:-2]):
            if x["frame"] < lo or x["frame"] + 3 >= hi:
                continue
            if not rows[x["frame"]]["pub"] or not all(
                r["show_mode"] == 1 and not r["show_map"]
                for r in rows[x["frame"] : x["frame"] + 3]
            ):
                continue
            w = per[j : j + 3]
            if w[-1]["frame"] != x["frame"] + 2:
                continue
            if sum(r["nmi"] for r in w) == 3 and sum(r["transfers"] for r in w) == 2:
                budget.append(sum(r["interrupt"] for r in w))
    metrics = dict(
        coverage=spans,
        new_views=rates(gaps),
        irq_nmi_three=desc(budget),
        costs={
            k: desc([r[k] for r in all_v])
            for k in (
                "sim",
                "geometry_actors",
                "paint_sprites",
                "draw",
                "submit",
                "total",
            )
        },
        sim3=desc([r["sim"] for r in wi3]),
    )
    return metrics
