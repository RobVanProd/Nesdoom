"""Independent geometric checks for the Hangar Lights shadow projector.

The host supplies a lamp, camera and actor. The CPU selects the scale,
computes the shadow center and stops at the first stamp instruction.
These synthetic records test the projector, not complete game timing.
"""

import argparse
from collections import Counter
import json
from math import ceil, log2
from pathlib import Path
from random import Random
import subprocess


def expected(height, clearance, depth, center, scale, pixel, foot, pitch):
    x, y = pixel // 8, (foot - 7) // 8
    if not depth or height < 2:
        return x, y

    # Convert grid samples to six map units. A map sample for an actor
    # is eight units. Its stored value is log2(samples * 2.56) * 10.
    near = (depth + 1) // 2
    z = near if clearance < 7 else depth if clearance < 12 else 2 * depth
    log_distance = round(10 * log2(2.56 * (6 * z / 8)))
    ratio = 2 ** (max(-32, min(31, log_distance - scale)) / 10)
    height = min(height, 31)
    dx = pixel // 4 - center
    dy = foot - (104 + pitch * 8)

    # In view space the ray from the light through a point on the
    # actor is extended one height unit to the deck. Perspective divides
    # by the new depth. The thresholds below account for integer pixels,
    # half-tile lamp coordinates and the clamped patch size.
    step = max(1, ceil(height / ratio - 1))
    if abs(dx) >= step:
        count = 2 if scale < 60 and abs(dx) >= 3 * step else 1
        x += count if dx > 0 else -count
    if ratio != 1 and dy and abs(dy) * abs(ratio - 1) >= 4 * (height - ratio):
        y += 1 if dy * (ratio - 1) > 0 else -1
    return x, y


def verify(build, binary):
    rng = Random(0x2A03)
    records = []
    for h in (1, 2, 3, 5, 7, 8, 13, 16, 22, 31, 36):
        for c in (1, 6, 7, 11, 12, 23):
            for d in (0, 5, 6, 11, 21, 33, 43, 53):
                for q in (12, 42, 59, 60, 69, 70, 83):
                    for a, b in [(0, 16), (63, 240), (0, 240), (63, 16), (32, 128)]:
                        records.append(
                            (h, c, d, a, q, b, rng.randint(16, 159), rng.randint(-10, 10))
                        )
    for _ in range(16384):
        records.append(
            tuple(
                rng.randint(lo, hi)
                for lo, hi in [
                    (1, 36),
                    (1, 23),
                    (5, 53),
                    (0, 63),
                    (0, 85),
                    (16, 240),
                    (16, 159),
                    (-10, 10),
                ]
            )
        )
    numeric = "".join(" ".join(map(str, r)) + "\n" for r in records)
    result = subprocess.run(
        [binary, "--cast-probes", build / "Nesdoom.nes", build / "game.lbl"],
        text=True,
        input=numeric,
        stdout=subprocess.PIPE,
        check=True,
    )
    horizontal, vertical = Counter(), Counter()
    for data, coords in zip(records, result.stdout.splitlines(), strict=True):
        x, y = map(int, coords.split())
        ref = expected(*data)
        if ref != (x, y):
            raise ValueError(f"Unexpected center for {data}, saw {(x,y)}, expected {ref}")
        horizontal[x - data[5] // 8] += 1
        vertical[y - (data[6] - 7) // 8] += 1
    if set(horizontal) != set(range(-2, 3)) or set(vertical) != {-1, 0, 1}:
        raise ValueError("incomplete directional coverage")
    return dict(
        probes=len(records), mismatches=0, dx_tiles=dict(horizontal), dy_tiles=dict(vertical)
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("build", type=Path)
    p.add_argument("--binary", type=Path, default=Path("build/tools/arc-equivalence"))
    args = p.parse_args()
    print(json.dumps(verify(args.build, args.binary), indent=2, sort_keys=True))
