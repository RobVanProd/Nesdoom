"""Verify the visible 24-line dashboard against CHR, PRG and the displayed camera.

Use raw Nestopia RGB from verify/headless.c. Learn each subpalette's RGB
values from the first published frame so the test needs no host color chart.
"""

import argparse
import json
from pathlib import Path
import numpy as np
from profiler import read_rows
from circuit import require


def check(rom, csv, rgb):
    rows = read_rows(csv)
    raw = np.memmap(rgb, np.uint8, "r")
    require(len(raw) == len(rows) * 240 * 256 * 3, "invalid RGB length")
    video = raw.reshape(len(rows), 240, 256, 3)
    data = rom.read_bytes()
    address = next(
        int(line.split()[1], 16)
        for line in rom.with_suffix(".lbl").read_text().splitlines()
        if line.endswith(" .dashboard")
    )
    off = 16 + 8192 * 59 + address - 0xA000
    require(
        data[16 + 0x7FFF0 : 16 + 0x7FFF8] == b"VIEW\x08\xc0\xd9\x17", "wrong layout"
    )
    ids = np.frombuffer(data, np.uint8, 96, off).reshape(3, 32).copy()
    tile = np.frombuffer(data, np.uint8, 2048, 16 + 512 * 1024 + 12 * 1024).reshape(
        128, 2, 8, 1
    )
    ink = np.unpackbits(tile, axis=3)
    ink = ink[:, 0] + 2 * ink[:, 1]
    cache = {}

    def pattern(counters):
        if counters not in cache:
            for x, n in zip((4, 12, 20, 28), counters):
                require(0 <= n <= 99, "counter overflow")
                ids[1, x : x + 2] = [218 + n // 10, 218 + n % 10]
                ids[2, x : x + 2] = ids[1, x : x + 2] + 16
            require(
                bool(np.all((ids == 0) | (ids >= 128))), "unexpected low CHR pattern"
            )
            glyph = (
                ink[np.maximum(ids, 128) - 128].transpose(0, 2, 1, 3).reshape(24, 256)
            )
            glyph[np.repeat(np.repeat(ids == 0, 8, 0), 8, 1)] = 0
            # The thirteen fixed edge sprites hide the wrapping column
            # from y=8 through y=215, see staticOam in arc/sound.inc.
            glyph[:, 248:] = 0
            # Each half of a module is two attribute quadrants.
            cache[counters] = glyph + np.repeat(
                np.array([2, 0, 1, 0, 3, 0, 0, 1], np.uint8) * 4, 32
            )
        return cache[counters]

    count = 0
    colors = np.zeros((16, 3), np.uint8)
    known = set()
    values = [set() for _ in range(4)]
    last = None
    for i, r in enumerate(rows):
        if i < 92 or not r["pub"]:
            continue
        visible = video[i, 192:216]
        counters = tuple(
            r[k] for k in ("show_hp", "show_ammo", "show_sector", "show_frags")
        )
        # The game keeps the last live readout while the map is open.
        if r["show_map"] or r["show_mode"] != 1:
            counters = last or counters
        last = counters
        if counters not in cache:
            for s, v in zip(values, counters):
                s.add(v)
        target = pattern(counters)
        if not count:
            for n in np.unique(target):
                known.add(int(n))
                colors[n] = visible[target == n][0]
            for p in range(4):
                require(
                    len(np.unique(colors[4 * p : 4 * p + 4], axis=0)) == 4,
                    f"incomplete palette {p}",
                )
        expected = colors[target]
        if not np.array_equal(visible, expected):
            y, x, _ = np.argwhere(visible != expected)[0]
            raise ValueError(
                f"HUD mismatch at refresh {i}, pixel {x},{y+192} for {counters} ({visible[y,x]} vs {expected[y,x]})"
            )
        count += 1
    require(count > 0 and len(known) == 16, "no complete display")
    return dict(
        refreshes=count,
        pixels=count * 256 * 24,
        combinations=len(cache),
        distinct_values=list(map(len, values)),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("rom", "csv", "rgb"):
        p.add_argument(name, type=Path)
    print(json.dumps(check(**vars(p.parse_args())), indent=2))
