"""Decode the two upload halves of every displayed Hangar page from bus writes.

The register reader sees no ROM or game RAM. Only after decoding do we
compare with the separate timing run, including controller and page state.
"""

import argparse
from hashlib import sha256
import gzip
import json
from pathlib import Path
import subprocess

from circuit import require
from hangar import ROOT, ROUTES
from profiler import rates, read_rows, window
from registers import pages, crosscheck


def measure(rom, capture, out, observer):
    out.mkdir(parents=True, exist_ok=True)
    digest = sha256(rom.read_bytes()).hexdigest()
    board = json.loads((capture / "board.json").read_text())
    require(board["rom_sha256"] == digest and board["region"] == "NTSC", "wrong capture")
    results = {}
    for name in ROUTES:
        pad = ROOT / "check/inputs" / (name + ".pad")
        csv = out / (name + ".csv")
        log = out / (name + ".log")
        trace = out / (name + ".writes.gz")
        reference = capture / (name + ".csv")
        with log.open("wb") as f:
            subprocess.run([observer, rom, pad, csv, "no"], check=True, stderr=f)
        with log.open("rb") as f, gzip.GzipFile(trace, "wb", mtime=0) as dest:
            dest.writelines(row for row in f if row.startswith(b"W "))
        # Looking only for HUD PPUCTRL markers, MMC3 reloads and PPUDATA
        # counts excludes the additional page-bit changes from fine panning.
        display, summary = pages(trace, anchored=True)
        require(summary["ppudata_counts"], "missing writes to $2007")
        first = int(summary["first_marker_cycle"] / 29780.5)
        flips = [first + i for i, row in enumerate(display) if row["flip"]]
        require(summary["verified_transfers"] == len(flips), "incomplete flip")
        crosscheck(display, reference, first)
        require(csv.read_bytes() == reference.read_bytes(), "observer altered execution")
        rows = read_rows(reference)
        require(bytes(r["pad"] for r in rows) == pad.read_bytes(), "controller mismatch")
        gaps = []
        for lo, hi in window(rows, name):
            inside = [i for i in flips if lo <= i < hi]
            gaps.extend(
                b - a
                for a, b in zip(inside, inside[1:])
                if rows[a]["show_mode"] == 1 and not rows[a]["show_map"]
            )
        results[name] = dict(**summary, first_hud=first, comparison_passed=True, active=rates(gaps))
    return dict(
        rom_sha256=digest,
        routes=results,
        total_flips=sum(v["verified_transfers"] for v in results.values()),
        total_bytes=sum(v["verified_ppudata_bytes"] for v in results.values()),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("rom", type=Path)
    p.add_argument(
        "capture", type=Path, help="profile output holding board.json and route CSV files"
    )
    p.add_argument("out", type=Path)
    p.add_argument("--observer", type=Path, default=Path("build/tools/bus-observer"))
    print(json.dumps(measure(**vars(p.parse_args())), indent=2))
