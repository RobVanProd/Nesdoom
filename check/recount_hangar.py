"""Recount both Hangar editions from the published PPU/MMC3 logs.

Only the Python standard library is needed. The display is reconstructed
before the separate controller and page trace is read. Use --pack to
regenerate the compact data files after running check/hangar_bus.py.
"""

from argparse import ArgumentParser
from collections import Counter
import csv
import gzip
from hashlib import sha256
from io import TextIOWrapper
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "verify"))
from registers import HZ, pages, require

FIELDS = (
    "frame pad pub front show_mode show_map show_x show_y show_sector show_yaw "
    "show_feet show_eye show_pitch door_1 lift show_hp show_ammo show_frags"
).split()


def pack(source, folder, name):
    """Keep actual bus writes and only the useful columns of the capture."""
    folder.mkdir(exist_ok=True, parents=True)
    log = source / (name + ".writes.gz")
    shutil.copyfile(log, folder / log.name)
    with (source / (name + ".csv")).open(newline="") as src, (folder / (name + ".csv.gz")).open(
        "wb"
    ) as dest:
        with gzip.GzipFile(filename="", mode="wb", fileobj=dest, mtime=0) as gz:
            with TextIOWrapper(gz, encoding="ascii", newline="") as f:
                w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore", lineterminator="\n")
                w.writeheader()
                w.writerows(csv.DictReader(src))


def recount(folder, name, info, expected):
    display, summary = pages(folder / (name + ".writes.gz"), anchored=True)
    require(summary["ppudata_counts"], "Missing PPUDATA counts")
    first = int(summary["first_marker_cycle"] / 29780.5)
    flips = [i for i, sample in enumerate(display, first) if sample["flip"]]
    require(len(flips) == summary["verified_transfers"], "Incomplete page transfer")
    require(first == expected["first_hud"], "First interrupt moved")
    require(all(expected[k] == v for k, v in summary.items()), "Transfer report mismatch")

    with gzip.open(folder / (name + ".csv.gz"), "rt", encoding="ascii") as f:
        data = [{k: int(v) for k, v in row.items()} for row in csv.DictReader(f)]
    require(len(data) == len(display) + first, "Different numbers of refreshes")
    pad = (ROOT / "check/inputs" / (name + ".pad")).read_bytes()
    require(sha256(pad).hexdigest() == info["input_sha256"], "Controller checksum")
    require(bytes(row["pad"] for row in data) == pad, "Controller sequence")
    require(all(r["frame"] == i for i, r in enumerate(data)), "Missing callback")
    for i, d in enumerate(display, first):
        require(data[i]["front"] == 0xA0 + d["page"], f"Page mismatch at {i}")
        require(data[i]["pub"] - data[i - 1]["pub"] == d["flip"], f"Flip mismatch at {i}")

    # The trace establishes when the map is open or play has ended.
    # Measure only gaps bounded by flips inside the same test window.
    gaps = []
    end = 0
    for lo, hi in info["coverage"]:
        require(end <= lo < hi <= len(data), "Invalid test windows")
        end = hi
        inside = [i for i in flips if lo <= i < hi]
        gaps.extend(
            b - a
            for a, b in zip(inside, inside[1:])
            if data[a]["show_mode"] == 1 and not data[a]["show_map"]
        )
    require(gaps, "No active intervals")
    measured = dict(
        n=len(gaps),
        delta_refresh=[list(k) for k in sorted(Counter(gaps).items())],
        rate=round(HZ * len(gaps) / sum(gaps), 4),
        over3=sum(x > 3 for x in gaps),
        pct_slow=round(100 * sum(x > 3 for x in gaps) / len(gaps), 2),
        longest_ms=round(1000 * max(gaps) / HZ, 2),
    )
    require(measured == expected["active"] == info["new_views"], "Active intervals differ")
    print(
        f"  {name:<9} {len(flips):4} flips   {measured['rate']:7.4f} views/s   "
        f"{measured['over3']:3}/{len(gaps)} gaps above 3 refreshes   max {max(gaps)}"
    )
    return len(flips), summary["verified_ppudata_bytes"]


def audit(edition, source):
    home = ROOT / "evidence/flight" / edition
    official = json.loads((home / "routes.json").read_text())["installed"]
    bus = json.loads((home / "bus.json").read_text())
    require(official["board"]["rom_sha256"] == bus["rom_sha256"], "Different cartridges")
    print(edition, bus["rom_sha256"])
    count = total = 0
    for name in ("demo", "sweep", "corridor", "overlook"):
        if source:
            pack(source, home / "traces", name)
        n, size = recount(home / "traces", name, official["routes"][name], bus["routes"][name])
        count += n
        total += size
    require(
        count == bus["total_flips"] and total == bus["total_bytes"] == 864 * count, "Totals differ"
    )
    print(f"  {count:,} flips and {total:,} PPUDATA bytes verified.")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--edition", choices=("standard", "lights"))
    parser.add_argument(
        "--pack", type=Path, help="Regenerate the chosen edition from an observer directory"
    )
    args = parser.parse_args()
    if args.pack and not args.edition:
        parser.error("Choose --edition to regenerate a trace set")
    for edition in ([args.edition] if args.edition else ["lights", "standard"]):
        audit(edition, args.pack)
