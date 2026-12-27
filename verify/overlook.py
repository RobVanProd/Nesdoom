"""Reach expensive viewpoints found by the CPU probe using only controller 1."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from cartridge import inspect
from detail import replay
from sector_route import Run, run, UP, DOWN, SELECT, LEFT, RIGHT
from sector_verify import published, values
from sector_timing import analyze


def overlook():
    demo = run()
    i, x, y, d, _ = next(event for event in demo.events if event[4] == "armor")
    r = Run()
    r.keys = demo.keys[: i + 1]
    r.x, r.y, r.yaw = x, y, d
    r.walk(57.5, 148)
    r.wait(35)
    r.walk(57.5, 150.5)
    r.wait()
    r.turn(11)
    r.wait(48)
    sweeps = []
    for y in (150.5, 145.5):
        if y != r.y:
            r.walk(57.5, y)
        for tilt in (0, UP, DOWN):
            r.turn(-16)
            if tilt:
                r.hold(42, SELECT | tilt)
            start = len(r.keys)
            # Vary the arc so repeating the turn cannot lock to the upload cadence.
            for arc in (33, 30, 37, 34, 29, 32, 31, 36, 35, 32, 34):
                r.hold(arc, RIGHT | (SELECT if tilt else 0))
                r.hold(arc, LEFT | (SELECT if tilt else 0))
            sweeps.append((start, len(r.keys), y, {UP: 10, DOWN: -10, 0: 0}[tilt]))
            r.wait(45)
    return r.keys, sweeps


def check(rows, sweeps, region):
    play = rows[150:]
    for key in ("missed", "late", "bad", "fault", "line222"):
        assert not any(v[key] for v in play), key
    assert max(v["peak_oam"] for v in play) <= 8
    assert max(v["maxsteps"] for v in play) < 32
    for a, b in zip(play, play[1:]):
        if a["pub"] == b["pub"]:
            assert a["full_hash"] == b["full_hash"]
        else:
            assert b["pub"] == a["pub"] + 1
    views = published(play)
    assert all(v["show_mode"] == 1 and not v["show_map"] and v["blocks"] == 0 for v in views)
    assert any(
        r["show_x"] == 3680 and r["show_y"] == 9632 and r["show_yaw"] == 11 and r["show_pitch"] == 0
        for r in views
    )
    hz = 60.0988139 if region == "NTSC" else 50.00698
    slots = []
    gaps = []
    # Leave 20 polls at each end for the input and picture queues.
    for first, end, y, pitch in sweeps:
        selected = [v for v in views if first + 20 <= v["frame"] < end - 20]
        assert values(selected, "show_x") == [57.5 * 64]
        assert values(selected, "show_y") == [y * 64]
        assert values(selected, "show_pitch") == [pitch]
        assert values(selected, "show_feet") == [104]
        assert values(selected, "show_eye") == [144]
        assert len(set(v["show_yaw"] for v in selected)) >= 15
        delta = [b["frame"] - a["frame"] for a, b in zip(selected, selected[1:])]
        assert min(delta) >= 2 and max(delta) < 32
        gaps.extend(delta)
        slots.append(
            dict(
                sample=[57.5, y],
                pitch=pitch,
                views=len(selected),
                view_rate=round(hz * len(delta) / sum(delta), 3),
                gap_histogram=dict(sorted(Counter(delta).items())),
            )
        )
    return dict(
        sweeps=slots,
        view_rate_during_sweeps=round(hz * len(gaps) / sum(gaps), 3),
        largest_sweep_gap=max(gaps),
        largest_input_backlog=max(v["maxsteps"] for v in play),
        peak_sprites_per_line=max(v["peak_oam"] for v in play),
        peak_pieces=max(v["visits"] for v in play),
        peak_spans=max(v["spans"] for v in play),
        late=0,
        missed=0,
        fault=0,
        bad=0,
    )


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path)
    parser.add_argument("cores", nargs="+", type=Path)
    parser.add_argument("--observer", type=Path)
    args = parser.parse_args()
    rom = args.build / "Nesdoom.nes"
    meta = inspect(rom)
    keys, sweeps = overlook()
    report = dict(
        rom_sha256=meta["rom_sha256"],
        region=meta["region"],
        input_sha256=sha256(keys).hexdigest(),
        refreshes=len(keys),
        cores={},
    )
    for i, core in enumerate(args.cores):
        rows, ident = replay(args.build, core.resolve(), f"overlook-{i}", keys)
        result = check(rows, sweeps, meta["region"])
        report["cores"][ident] = result
        print(
            report["region"],
            ident,
            result["view_rate_during_sweeps"],
            result["largest_sweep_gap"],
            flush=True,
        )
    if args.observer:
        assert next(iter(report["cores"])).startswith("Nestopia")
        trace = args.build / "overlook-observer.csv"
        pad = args.build / "overlook-0.pad"
        p = subprocess.run(
            [args.observer.resolve(), rom.resolve(), pad, trace, "no"],
            check=True,
            stderr=subprocess.PIPE,
            text=True,
        )
        assert trace.read_bytes() == pad.with_suffix(".csv").read_bytes()
        report["timing"] = dict(
            clean_trace_identical=True, **analyze(p.stderr.splitlines(), meta["region"])
        )
    (args.build / "overlook.json").write_text(json.dumps(report, indent=2) + "\n")
