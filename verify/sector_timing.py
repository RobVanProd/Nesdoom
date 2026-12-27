"""Audit the MMC3's overlapping CPU and PPU work against clean replay traces."""

from collections import defaultdict
from pathlib import Path
import sys

from detail_timing import BUDGETS, main


def analyze(lines, region):
    # Work on the next view is interruptible, transfer to the PPU isn't.
    # A complete 5,6 pair must finish in the lower border. Then the
    # corresponding 7 in NMI marks the end of PPU access for that half.
    frame, deadline = BUDGETS[region]
    CPU = {0: (1,), 1: (2, 4), 2: (3,), 3: (4,), 4: (8,), 8: (1,)}
    prev = 0
    phase = 0
    pending = 0
    series = defaultdict(list)
    halves = []
    duration = []
    complete = 0
    for line in lines:
        if not line.startswith("MARK "):
            continue
        _, mark, stamp = line.split()
        mark, stamp = int(mark), int(stamp)
        if not mark:
            assert not prev  # reset
            continue
        if phase:
            assert mark == phase + 1, (phase, line)
        if mark in (1, 2, 3, 4, 8):
            assert mark in CPU[prev], (prev, line)
            if mark == 8:
                assert pending == 0
                pending = 2
            prev = mark
        elif mark == 5:
            assert pending and not phase
            phase = 5
        elif mark == 6:
            assert phase == 5 and stamp < frame
            elapsed = stamp - series[5][-1]
            assert elapsed > 0
            duration.append(elapsed)
            phase = 6
        elif mark == 7:
            assert stamp < deadline
            if phase == 6:
                pending -= 1
                if not pending:
                    complete += 1
                halves.append(stamp)
                phase = 0
        else:
            raise AssertionError(line)
        series[mark].append(stamp)
    assert complete > 0 and phase in (0, 6)
    assert len(series[8]) == complete + bool(pending)
    assert len(halves) == 2 * complete + (pending == 1)
    return dict(
        submissions=len(series[8]),
        completed_views=complete,
        video_interrupts=len(series[7]),
        tails=len(duration),
        completed_halves=len(halves),
        earliest_blank_marker=min(series[5]),
        latest_blank_marker=max(series[5]),
        max_tail_duration=max(duration),
        latest_tail=max(series[6]),
        cycles_to_vblank=frame - max(series[6]),
        latest_nmi_ppu_done=max(series[7]),
        cycles_to_ppu_deadline=deadline - max(series[7]),
    )


if __name__ == "__main__":
    tests = sys.argv[3:] or ["demo", "sweep", "rotate", "pause", "restart", "again"]
    main(Path(sys.argv[1]), Path(sys.argv[2]).resolve(), tests, analyze)
