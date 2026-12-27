"""Log phase markers with a second Nestopia build and cross-check a clean run.

Run after verify-detail. Pass the build directory and the frontend linked
against a separate copy of Nestopia with nestopia-cycle-observer.patch applied.
"""

from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PATTERN = (1, 2, 3, 5, 6, 7, 4, 5, 6, 7)
# NTSC has 20 lines of vblank. On PAL, reserve everything after the
# first 24 lines for hardware OAM refresh, even though vblank is longer.
BUDGETS = {"NTSC": (29780, 2273), "PAL": (33247, 2557)}


def analyze(lines, region):
    frame, deadline = BUDGETS[region]
    series = defaultdict(list)
    n = 0
    for line in lines:
        if not line.startswith("MARK "):
            continue
        _, phase, stamp = line.split()
        phase, stamp = int(phase), int(stamp)
        if not n and phase in (0, 7):  # reset and title
            continue
        assert phase == PATTERN[n % len(PATTERN)], (n, line)
        if phase == 5:
            series["wait"].append(stamp - series[PATTERN[n % len(PATTERN) - 1]][-1])
        if phase == 6:
            series["upload"].append(stamp - series[5][-1])
        series[phase].append(stamp)
        n += 1
    # The frontend normally stops after the last tail, just before the next NMI.
    assert n >= 10 and n % 10 in (0, 5, 6, 9), n
    assert max(series[6]) < frame and max(series[7]) < deadline
    assert min(series["wait"]) > 0 and min(series["upload"]) > 0
    return {
        "tails": len(series[6]),
        "completions": len(series[7]),
        "latest_left_ready": max(series[3]),
        "latest_right_ready": max(series[4]),
        "min_ready_to_blank": min(series["wait"]),
        "max_tail_duration": max(series["upload"]),
        "latest_tail": max(series[6]),
        "cycles_to_vblank": frame - max(series[6]),
        "latest_nmi_ppu_done": max(series[7]),
        "cycles_to_ppu_deadline": deadline - max(series[7]),
    }


def main(build, observer, tests, analyzer=analyze):
    rom = build / "Nesdoom.nes"
    sha = sha256(rom.read_bytes()).hexdigest()
    clean = json.loads((build / "result.json").read_text())
    assert sha == clean["rom_sha256"]
    assert next(iter(clean["cores"])).startswith("Nestopia")
    region = clean["region"]
    results = dict(
        rom_sha256=sha,
        cycle_reference=region + " vblank start",
        frame_cycles=BUDGETS[region][0],
        ppu_deadline=BUDGETS[region][1],
        routes={},
    )
    for name in tests:
        pad = build / (name + "-0.pad")
        assert sha256(pad.read_bytes()).hexdigest() == clean["input_sha256"][name]
        trace = build / (name + "-observer.csv")
        with (build / (name + ".marks")).open("w") as log:
            subprocess.run([observer, rom.resolve(), pad, trace, "no"], stderr=log, check=True)
        assert trace.read_bytes() == pad.with_suffix(".csv").read_bytes(), name
        stats = analyzer((build / (name + ".marks")).read_text().splitlines(), region)
        results["routes"][name] = dict(clean_trace_identical=True, **stats)
        print(name, stats, flush=True)
    (build / "timing.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    d = Path(sys.argv[1])
    defaults = ["clear", "sweeps"] if d.name == "lab" else ["tour", "stress", "showcase"]
    main(d, Path(sys.argv[2]).resolve(), sys.argv[3:] or defaults)
