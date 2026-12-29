"""Cross-check an FM2 with FCEUX 2.6.5 and a clean Nestopia CSV.

Pass --run /path/to/fceux to make the Lua trace, or supply an existing trace.
The Lua script reads RAM and never controls the game. Use xvfb-run on a headless PC.
"""

import argparse
import base64
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "verify"))
from sector_verify import moving_geometry, published, stairs, values
from circuit import require


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compare(rom, movie, native, trace, run=None):
    require(__debug__, "Enable Python assertions for the Hangar checks")
    require(
        native.resolve() != trace.resolve(), "Use a separate file for the FCEUX trace"
    )
    with native.open() as f:
        ref = list(csv.DictReader(f))
    data = rom.read_bytes()
    arc = data[5] == 16
    require(
        data[:5] == b"NES\x1a\x20" and data[5] in (2, 16) and data[12] == 0,
        "Use an NTSC release",
    )
    lines = movie.read_text().splitlines()
    checksum = base64.b64encode(hashlib.md5(data[16:]).digest()).decode("ascii")
    require(
        "romChecksum base64:" + checksum in lines
        and "NewPPU 1" in lines
        and "palFlag 0" in lines,
        "ROM header or hash",
    )
    expected = [
        "|0|"
        + "".join(c if n & (1 << i) else "." for i, c in enumerate("RLDUTSBA"))
        + "|........||"
        for n in (int(r["pad"]) for r in ref)
    ]
    require(expected == [s for s in lines if s.startswith("|")], "FM2 buttons")
    if run:
        trace.parent.mkdir(parents=True, exist_ok=True)
        env = dict(
            os.environ,
            NESDOOM_TRACE=str(trace.resolve()),
            NESDOOM_INPUTS=str(len(ref)),
            NESDOOM_SECTORS="1",
        )
        with trace.with_suffix(".log").open("w") as log:
            subprocess.run(
                [
                    str(run),
                    "--no-config",
                    "1",
                    "--sound",
                    "0",
                    "--frameskip",
                    "0",
                    "--newppu",
                    "1",
                    "--playmov",
                    movie.resolve(),
                    "--loadlua",
                    ROOT / "verify" / "fceux.lua",
                    rom.resolve(),
                ],
                check=True,
                stdout=log,
                stderr=log,
                env=env,
                timeout=600,
            )
    with trace.open() as f:
        data = {int(r["frame"]): r for r in csv.DictReader(f)}
    begin = next(k for k, r in enumerate(ref) if k >= 92 and int(r["pub"]))
    observed = [{k: int(s) for k, s in data[i].items()} for i in range(8, len(ref))]
    last = observed[-1]
    require(
        len(last) == 39
        and all(
            not any(t[k] for k in ("late", "missed", "bad", "fault")) for t in observed
        ),
        "fault",
    )
    views = published(observed)
    require(
        all(
            t["pub"] == i and t["front"] == 160 + (i & 1)
            for i, t in enumerate(views, 1)
        ),
        "page order",
    )
    require(
        min(b["frame"] - a["frame"] for a, b in zip(views, views[1:])) >= 2, "page gap"
    )
    result = dict(
        rom=digest(rom),
        fm2=digest(movie),
        inputs=len(ref),
        first_view=begin,
        pages=len(views),
        nestopia_pages=int(ref[-1]["pub"]),
        frags=last["frags"],
        final_mode=last["mode"],
        final_hp=last["hp"],
    )
    if arc:
        for i in range(begin, len(ref)):
            for key, value in data[i].items():
                require(ref[i][key] == value, f"{key} at {i}")
        result.update(
            match="all fields from first view",
            fields=len(last),
            samples=len(ref) - begin,
        )
    else:
        # Individual page flips can fall on different refreshes across
        # cores. Compare the outcomes and the sequence of displayed geometry.
        keys = [key for key in last if key not in ("pub", "busy", "front")]
        for key in keys:
            require(str(last[key]) == ref[-1][key], "final " + key)
        result.update(match="endpoint and displayed geometry", fields=len(keys))
        if last["mode"] == 2:
            require(values(views, "show_mode") == [1, 2], "win")
            result.update(
                stairs=stairs(views, pixels=False),
                geometry=moving_geometry(views, last["frags"] == 19, pixels=False),
            )
        elif bytes(int(r["pad"]) for r in ref) == (ROOT / "check/inputs/corridor.pad").read_bytes():
            require(
                values(views, "show_mode") == [1]
                and last["show_sector"] == 60
                and last["show_feet"] == -24
                and last["door_1"] == 72
                and last["shots"] == last["frags"] == 13,
                "corridor replay",
            )
            result.update(route="corridor")
        elif len(ref) == 1721:
            from gallery import NAMES, buttons

            pad = bytes(int(r["pad"]) for r in ref)
            landing = next((k for k in NAMES if pad == buttons(k)), None)
            require(
                landing and values(views, "show_mode") == [1]
                and last["show_sector"] == 35
                and last["show_feet"] == 104
                and last["show_eye"] == 144
                and last["frags"] == (3 if landing == "pacifist" else 4),
                "landing replay",
            )
            result.update(landing=landing)
        else:
            require(
                values(views, "show_mode") == [1]
                and last["show_sector"] == 29
                and last["show_feet"] == 104,
                "overlook",
            )
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("rom", "movie", "native", "trace"):
        p.add_argument(k, type=Path)
    p.add_argument("--run", type=Path)
    print(json.dumps(compare(**vars(p.parse_args())), indent=2))
