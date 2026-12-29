"""Measure NESDOOM display pages from CPU writes alone, with an optional CSV check."""

from argparse import ArgumentParser
from collections import Counter
import csv
import gzip
import json
from pathlib import Path

HZ = 60.09881390


def require(condition, message):
    if not condition:
        raise ValueError(message)


def stream(path):
    """Input W cpu_cycle address_hex data_hex [count_of_2007_writes]."""
    openlog = gzip.open if path.suffix == ".gz" else open
    prev = -1
    with openlog(path, "rt", encoding="ascii") as src:
        for i, line in enumerate(src, 1):
            if not line.strip() or line.startswith("#"):
                continue
            parts = line.split()
            require(len(parts) in (4, 5) and parts[0] == "W", f"Malformed line {i}")
            tick, addr, data = int(parts[1]), int(parts[2], 16), int(parts[3], 16)
            require(addr in (0x2000, 0xC000), f"Unexpected address on line {i}")
            require(
                tick > prev and 0 <= data <= 255, f"Invalid cycle or data on line {i}"
            )
            prev = tick
            count = int(parts[4]) if len(parts) == 5 else None
            require(count is None or count >= 0, f"Bad PPUDATA count on line {i}")
            yield tick, addr, data, count


def pages(path, anchored=False, instruments=False):
    # The first IRQ writes the unscrolled display page to PPUCTRL. The next
    # two instructions set the MMC3 IRQ interval. NMI can write an inverted
    # bit for negative scroll, so those PPUCTRL writes are not page tags.
    reload = 22 if instruments else 6
    burst = [368, 36] if instruments else [400, 32]
    snapshots = []
    tail = []
    last = None
    sync = anchored
    halves = 0
    checked = 0
    has_bytes = None
    for wr in stream(path):
        tick, addr, data, count = wr
        if has_bytes is None:
            has_bytes = count is not None
        require(has_bytes == (count is not None), "Inconsistent PPUDATA column")
        if addr == 0xC000 and data == reload:
            require(
                last
                and last[1] == 0x2000
                and last[2] in (0xA0, 0xA1)
                and tick - last[0] == 6,
                f"Missing display page marker at cycle {tick}",
            )
            front = last[2] & 1
            if snapshots:
                dt = tick - snapshots[-1]["cycle"]
                require(
                    abs(dt - 29780.5) < 180,
                    f"Missing or mistimed HUD interrupt at cycle {tick} (gap {dt})",
                )
                flip = front != snapshots[-1]["page"]
                sends = sum(addr == 0x2000 and val == 0xA4 for _, addr, val, _ in tail)
                require(sends in (0, 1), f"Extra half transfer at cycle {tick}")
                if has_bytes:
                    bursts = [v for *_, v in tail + [wr] if v]
                    require(
                        bursts == (burst if sends else []),
                        f"Unexpected PPUDATA pattern {bursts} at cycle {tick}",
                    )
                if sync:
                    halves += sends
                    require(
                        halves <= 2 and (halves == 2) == flip,
                        f"Page changed at wrong time near cycle {tick}",
                    )
                    if flip:
                        halves = 0
                        checked += 1
                elif flip:
                    sync = True
            else:
                flip = False
                sends = 0
            snapshots.append(
                dict(cycle=tick, page=front, flip=int(flip), uploaded_half=sends)
            )
            tail = []
        else:
            tail.append(wr)
        last = wr
    require(len(snapshots) > 1, "No complete HUD intervals")
    return snapshots, dict(
        hud_samples=len(snapshots),
        first_marker_cycle=snapshots[0]["cycle"],
        ppudata_counts=has_bytes,
        verified_transfers=checked,
        verified_ppudata_bytes=checked * 2 * sum(burst) if has_bytes else None,
        max_marker_jitter_cycles=max(
            abs(b["cycle"] - a["cycle"] - 29780.5)
            for a, b in zip(snapshots, snapshots[1:])
        ),
    )


def interval_summary(rows, start=0, end=None):
    if end is None:
        end = len(rows) - 1
    require(0 <= start < end < len(rows), "Window exceeds the captured HUD samples")
    flips = [i for i in range(start, end + 1) if rows[i]["flip"]]
    require(len(flips) > 1, "At least two flips are needed to measure intervals")
    gaps = [j - i for i, j in zip(flips, flips[1:])]
    return dict(
        first_flip=flips[0],
        last_flip=flips[-1],
        flips=len(flips),
        intervals=len(gaps),
        gap_counts=dict(sorted(Counter(gaps).items())),
        nominal_ntsc_rate=round(HZ * len(gaps) / sum(gaps), 5),
    )


def crosscheck(rows, trace, first_hud=94):
    # Independent cross-check. No game or controller data are used by pages().
    with trace.open() as f:
        data = list(csv.DictReader(f))
    require(len(rows) == len(data) - first_hud, "Mismatch in HUD sample count since cold boot")
    for i, v in enumerate(rows, first_hud):
        s = data[i]
        require(
            int(s["front"]) == 0xA0 + v["page"], f"Page disagreement at refresh {i}"
        )
        require(
            int(s["pub"]) - int(data[i - 1]["pub"]) == v["flip"],
            f"Flip disagreement at refresh {i}",
        )


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("writes", type=Path)
    p.add_argument(
        "--cold",
        action="store_true",
        help="Include the first pair of transfers from game startup",
    )
    p.add_argument(
        "--compare",
        type=Path,
        help="Optional clean Nestopia trace for these power-on inputs",
    )
    p.add_argument(
        "--first-hud", type=int, default=94,
        help="Zero-based first HUD IRQ in the power-on trace (varies with ROM and reset phase)",
    )
    p.add_argument(
        "--instruments",
        action="store_true",
        help="Arc Fault 23-row view and double-height counter transfer",
    )
    p.add_argument("--output", type=Path, help="Save one line per HUD interrupt")
    p.add_argument(
        "--first",
        type=int,
        default=0,
        help="First HUD sample in the interval, inclusive",
    )
    p.add_argument("--last", type=int, help="Last HUD sample, inclusive")
    args = p.parse_args()
    rows, report = pages(args.writes, args.cold, args.instruments)
    report["window"] = interval_summary(rows, args.first, args.last)
    if args.compare:
        crosscheck(rows, args.compare, args.first_hud)
        report["comparison_passed"] = True
    if args.output:
        with args.output.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=rows[0].keys())
            w.writeheader()
            w.writerows(rows)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
