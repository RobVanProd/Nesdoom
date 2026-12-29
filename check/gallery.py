"""Verify Hangar Lights from power-on input, a frame at a time.

The camera stops on the upper landing. No RAM writes, save states or
emulator cheats are used. The last two runs differ by a single A press.
"""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from circuit import require
from profiler import read_rows

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "verify"))
from fm2 import export
from one_button import inputs
from sector_route import B, LEFT, RIGHT, SELECT

TAPS = (1422, 1463, 1526, 1579)
SHOT = 1635
NAMES = ("control", "off", "hold", "lead", "tap", "pacifist")
LENGTH = 1721


def buttons(name):
    route = (HERE / "inputs/demo.pad").read_bytes()[:1391]
    pad = bytearray(route.ljust(LENGTH, b"\0"))
    require(name in NAMES, "unknown gallery route")
    if name != "pacifist":
        pad[SHOT] = 128
    presses = {"control": (), "off": TAPS[:1]}.get(name, TAPS)
    for frame in presses:
        hold = 5 if name in ("hold", "lead") else 1
        if name == "lead":
            pad[frame - 2 : frame] = bytes([32, 32])
            pad[frame + hold] = 32
        pad[frame : frame + hold] = bytes([96]) * hold
    return bytes(pad)


def door_controls(frontend, rom, dest):
    # Stop at the first use prompt. Confirm that the lamp chord cannot
    # operate it, even if B outlasts Select. A fast turn must not count
    # as a solo Select release. Then exercise each solo action in turn.
    poll, pair = inputs()
    pad = bytearray(pair["closed"][:poll]) + bytearray(150)
    pad[poll : poll + 4] = bytes([SELECT, SELECT | B, B, B])
    pad[poll + 20] = SELECT | B | RIGHT
    pad[poll + 21] = SELECT | B | LEFT
    pad[poll + 45] = SELECT
    pad[poll + 70] = B
    name = dest / "controls"
    name.with_suffix(".pad").write_bytes(pad)
    with name.with_suffix(".log").open("wb") as log:
        subprocess.run(
            [frontend, rom, name.with_suffix(".pad"), name.with_suffix(".csv"), "no"],
            check=True,
            stderr=log,
        )
    rows = read_rows(name.with_suffix(".csv"))
    require(bytes(r["pad"] for r in rows) == pad, "lost door test inputs")
    after = rows[poll:]
    require(after[0]["use"] == 1 and after[0]["show_yaw"] == 0, "missing use prompt")
    require(
        not any(r["door_1"] or r["show_doors"] for r in after[:71]),
        "lamp switch opened the door",
    )
    require(
        not any(r["only_fx"] or r["muted"] for r in after[:46]),
        "chord toggled audio",
    )
    require(
        all(r["only_fx"] and not r["muted"] for r in after[60:]),
        "solo Select did not cycle audio",
    )
    require(after[-1]["door_1"] == 72 and after[-1]["show_yaw"] == 0, "B failed")
    return dict(
        chord_at=poll + 1,
        turn_at=poll + 20,
        audio_at=poll + 45,
        use_at=poll + 70,
        first_rise=next(r["frame"] for r in after if r["door_1"]),
        last_height=after[-1]["door_1"],
    )


def capture(frontend, rom, dest, raw, keep=False):
    dest.mkdir(parents=True, exist_ok=True)
    for name in NAMES:
        pad = buttons(name)
        control = dest / f"{name}.pad"
        control.write_bytes(pad)
        export(rom, dest / f"{name}.fm2", "Hangar-Lights", pad, "gallery-" + name)
        video = keep or name in ("control", "off")
        with (dest / f"{name}.log").open("wb") as log:
            subprocess.run(
                [
                    frontend,
                    rom,
                    control,
                    dest / f"{name}.csv",
                    raw / f"{name}.rgb" if video else os.devnull,
                    raw / f"{name}.s16" if keep else os.devnull,
                ],
                stderr=log,
                check=True,
            )


def verify(dest, raw):
    runs = {name: read_rows(dest / f"{name}.csv") for name in NAMES}
    for name, rows in runs.items():
        require(len(rows) == LENGTH and bytes(r["pad"] for r in rows) == buttons(name), name)
        require(all(r["frame"] == i for i, r in enumerate(rows)), "lost video callback")
        for r in rows[100:]:
            require(
                not any(r[k] for k in ("late", "missed", "bad", "fault", "line218", "line222")),
                f"{name} video fault at {r['frame']}",
            )
            require(r["peak_oam"] <= 8, "sprite overflow")
            require(not (r["only_fx"] or r["muted"]), "unintended sound toggle")
    tap, control, off, spared = (runs[n] for n in ("tap", "control", "off", "pacifist"))
    for name in ("hold", "lead"):
        require(
            all(a["full_hash"] == b["full_hash"] for a, b in zip(tap, runs[name])),
            f"{name} changed the picture",
        )
    still = ("show_x", "show_y", "show_yaw", "show_feet", "show_eye", "show_pitch", "show_doors")
    pose = tuple(tap[1410][k] for k in still)
    require(
        all(tuple(r[k] for k in still) == pose for rows in runs.values() for r in rows[1410:]),
        "camera or door changed on the landing",
    )
    require(tap[1410]["show_feet"] == 104, "wrong landing")
    # Leave time to build the page. Different costs can shift the refresh
    # of a step, animation or hit. Compare the stable parts of each interval.
    matches = []
    for i, (start, stop) in enumerate(zip(TAPS, TAPS[1:] + (SHOT,))):
        ref = off if i % 2 == 0 else control
        other = control if i % 2 == 0 else off
        sample = range(start + 12, stop)
        hits = sum(tap[t]["full_hash"] == ref[t]["full_hash"] for t in sample)
        require(
            hits >= len(sample) * 0.6
            and all(tap[t]["full_hash"] != other[t]["full_hash"] for t in sample),
            f"lamp interval {i}",
        )
        matches.append(dict(start=start, lit=bool(i % 2), identical=hits, checked=len(sample)))
    a, b = buttons("tap"), buttons("pacifist")
    require([i for i, (x, y) in enumerate(zip(a, b)) if x != y] == [SHOT], "branch inputs")
    require(
        all(a["full_hash"] == b["full_hash"] for a, b in zip(tap[:SHOT], spared[:SHOT])),
        "branches diverged before firing",
    )
    require(
        tap[-1]["show_frags"] == spared[-1]["show_frags"] + 1 == 4
        and tap[-1]["show_ammo"] + 1 == spared[-1]["show_ammo"]
        and tap[-1]["show_hp"] > spared[-1]["show_hp"],
        "branch did not change combat",
    )

    def frames(name):
        return np.memmap(raw / f"{name}.rgb", np.uint8, "r").reshape(LENGTH, 240, 256, 3)

    on, dark = frames("control"), frames("off")

    def difference(frame, alive):
        diff = on[frame].astype(np.int16) - dark[frame]
        changed = np.any(diff, axis=-1)
        require(not changed[42:115].any() and not changed[208:].any(), "wall or HUD changed")
        require(
            changed[:42].sum() > 200 and changed[160:208].sum() > 200, "missing fixture or pool"
        )
        y, x = np.where(changed[115:160])
        result = dict(
            frame=frame,
            fixture_pixels=int(changed[:42].sum()),
            pool_pixels=int(changed[160:208].sum()),
            contact_pixels=len(x),
        )
        if alive:
            require(
                len(x) > 100 and int((diff[115:160].mean(axis=-1) < 0).sum()) > len(x) * 0.9,
                "expected darkening under the guard",
            )
            center = control[frame]["sx0"]
            require(control[frame]["id0"] == 15 and abs(x.mean() - center) < 16, "detached shadow")
            result.update(
                actor_x=center,
                left=int(x.min()),
                right=int(x.max()),
                top=int(y.min() + 115),
                bottom=int(y.max() + 115),
            )
        else:
            require(not len(x), "contact patch survived the guard")
        return result

    samples = [difference(i, i < SHOT) for i in (1440, 1500, 1555, 1700)]
    require(samples[0]["left"] - samples[1]["left"] == 8, "shadow did not follow the guard")
    for name, frameset in (("on", on), ("off", dark)):
        Image.fromarray(frameset[1500]).resize((768, 720), 0).save(dest / f"gallery-{name}.png")

    def stats(run):
        return {key: run[-1]["show_" + key] for key in ("hp", "ammo", "frags")}

    return dict(
        refreshes=LENGTH,
        taps=matches,
        identical_tap_hold_select_first=LENGTH,
        branch=dict(changed_sample=SHOT, button="A", fired=stats(tap), spared=stats(spared)),
        differences=samples,
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("rom", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--frontend", type=Path, default=Path("build/tools/nestopia"))
    p.add_argument(
        "--keep", action="store_true", help="retain all raw RGB and audio captures for a cut"
    )
    args = p.parse_args()
    rom = args.rom
    with TemporaryDirectory() as tmp:
        raw = args.out if args.keep else Path(tmp)
        capture(args.frontend, rom, args.out, raw, args.keep)
        report = verify(args.out, raw)
        report["controls"] = door_controls(args.frontend, rom, args.out)
        report["rom_sha256"] = sha256(rom.read_bytes()).hexdigest()
        report["emulator"] = (args.out / "tap.log").read_text().splitlines()[:2]
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
