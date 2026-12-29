"""Recount published pages from saved register writes. Standard Python only.

Run python3 check/recount.py build/check after a live test, or from the
unpacked proof folder. The input logs precede the summary reports.
"""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "verify"))
from registers import pages, interval_summary, require, HZ


def check(folder, variant):
    path = folder / variant
    # The page decoder only sees writes. Its first reference is a HUD IRQ.
    raw, ppu = pages(path / "writes.log.gz", True, variant in ("meter", "vault"))
    ppu["window"] = interval_summary(raw)
    start = int(ppu["first_marker_cycle"] // 29780.5)
    pad = (
        ROOT
        / "check/inputs/arc"
        / ((variant if variant in ("lit20", "lit25") else "lit30") + ".pad")
    )
    buttons = pad.read_bytes()
    count = 0
    active = []
    prior = 0
    with (path / "nestopia.csv").open() as f:
        for n, row in enumerate(csv.DictReader(f)):
            count += 1
            require(
                n == int(row["frame"])
                and n < len(buttons)
                and buttons[n] == int(row["pad"]),
                f"input at {n}",
            )
            if n < start:
                continue
            require(n - start < len(raw), f"register log ends before {n}")
            change = raw[n - start]
            page = int(row["pub"])
            require(
                page - prior == change["flip"]
                and int(row["front"]) == 160 + change["page"],
                f"page at {n}",
            )
            prior = page
            if change["flip"] and row["show_mode"] == "1" and row["show_map"] == "0":
                active.append(n)
    require(count == len(buttons) == start + len(raw), "incomplete logs")
    ppu["comparison_passed"] = True
    printed = ROOT / "evidence/lab" / variant
    require(
        json.loads(json.dumps(ppu)) == json.loads((printed / "ppu.json").read_text()),
        f"{variant} PPU evidence differs",
    )
    gaps = Counter(y - x for x, y in zip(active, active[1:]))
    rate = round(HZ * sum(gaps.values()) / (active[-1] - active[0]), 5)
    summary = json.loads((printed / "tour.json").read_text())
    require(
        {str(k): v for k, v in gaps.items()} == summary["intervals"]
        and rate == summary["rate"]
        and len(active) == summary["playing_views"],
        f"{variant} play counts differ",
    )
    print(
        f"{variant} · {prior:,} published pages · {len(active):,} during play · {rate:.5f}/s"
    )
    for dt, n in sorted(gaps.items()):
        print(f"  {n:,} intervals of {dt} refreshes")
    print(f"  {ppu['verified_ppudata_bytes']:,} PPUDATA writes checked")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path, nargs="?", default=ROOT / "build/check")
    p.add_argument(
        "--all", action="store_true", help="Also verify all four alternatives."
    )
    a = p.parse_args()
    for name in ("vault", "meter", "lit30", "lit25", "lit20") if a.all else ("vault",):
        check(a.folder, name)
