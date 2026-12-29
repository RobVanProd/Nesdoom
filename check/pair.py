"""Export the two README screenshots directly from unmodified Nestopia RGB.

The recording index starts at zero. Check every rendered picture against its
counterpart and verify the two uploads when the lamp is switched off.
"""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from PIL import Image
import numpy as np
from circuit import require
from profiler import read_rows


def pair(left, right, traces, out):
    shape = 1311, 240, 256, 3
    out.mkdir(exist_ok=True, parents=True)
    shots = {}
    hashes = {}
    for path, name in ((left, "dark"), (right, "light")):
        require(
            path.stat().st_size == int(np.prod(shape)), f"wrong capture size in {name}"
        )
        shot = np.memmap(path, "uint8", "r", shape=shape)
        hashes[name] = sha256(shot[180].tobytes()).hexdigest()
        shots[name] = shot
        Image.fromarray(shot[180]).resize((768, 720), Image.Resampling.NEAREST).save(
            out / f"{name}.png"
        )
    dark, light = [read_rows(traces / f"{name}.csv") for name in ("dark", "light")]
    require(len(dark) == len(light) == shape[0], "truncated trace")
    changes = []
    for i, (a, b) in enumerate(zip(dark, light)):
        changes.append(
            int(np.count_nonzero(np.any(shots["dark"][i] != shots["light"][i], axis=2)))
        )
        require(
            bool(changes[-1]) == (a["full_hash"] != b["full_hash"]),
            f"RGB disagrees with log at {i}",
        )
    require(
        changes[180] == 2328 and not any(changes[328:400]), "unexpected lamp comparison"
    )
    return dict(
        index=180,
        pixels=240 * 256,
        different=changes[180],
        raw_rgb_sha256=hashes,
        changed_refreshes=sum(n > 0 for n in changes),
        compared=len(changes),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("left", "right", "traces", "out"):
        p.add_argument(arg, type=Path)
    print(json.dumps(pair(**vars(p.parse_args())), indent=2))
