"""Visit every reachable cell using only a cold-boot controller recording.

By default test all 256 headings in every cell after all doors are open
and every guard is dead. Use --stride 32 for a shorter smoke test.
"""

from argparse import ArgumentParser
import csv
from hashlib import sha256
from heapq import heappop, heappush
import json
from pathlib import Path
import subprocess

from showcase import clear_rooms, leave
from detail_timing import analyze


def cells(build):
    return {
        (x, y)
        for y, row in enumerate((build / "map.txt").read_text().splitlines())
        for x, ch in enumerate(row)
        if ch != "#"
    }


def nearest(start, axis, targets, world):
    # A right-angle turn takes 64 samples, compared with ~15 for a step.
    # Walking backwards saves a half-turn when backing out of a dead end.
    queue = [(0, start, axis, [])]
    done = set()
    while queue:
        cost, here, vertical, path = heappop(queue)
        if here in targets:
            return path
        if (here, vertical) in done:
            continue
        done.add((here, vertical))
        for dx, dy in ((1, 0), (-1, 0), (0, -1), (0, 1)):
            dest = here[0] + dx, here[1] + dy
            if dest in world:
                v = abs(dy)
                heappush(queue, (cost + 15 + 64 * (v != vertical), dest, v, path + [dest]))
    raise ValueError("unreachable map cell")


def move(c, dest):
    x, y = dest
    dx, dy = x - c.x // 256, y - c.y // 256
    heading = {(1, 0): 0, (0, 1): 64, (-1, 0): 128, (0, -1): 192}[dx, dy]
    if abs(heading - c.yaw) != 128:
        c.turn(heading)
    distance = (256 * x + 128 - c.x) * dx + (256 * y + 128 - c.y) * dy
    ticks = round(distance / 17)
    c.hold(ticks, 8 if heading == c.yaw else 4)
    c.x += dx * 17 * ticks
    c.y += dy * 17 * ticks


def generate(world, stride):
    c = clear_rooms(True)
    home = c.x // 256, c.y // 256
    todo = world.copy()
    turns = set()
    while todo:
        here = c.x // 256, c.y // 256
        for pos in nearest(here, c.yaw // 64 % 2, todo, world):
            move(c, pos)
        here = c.x // 256, c.y // 256
        if (len(world) - len(todo)) % stride == 0:
            turns.add(here)
            # A view consumes two input samples. An odd pause switches
            # from even headings to odd ones on the second revolution.
            c.hold(2)
            c.hold(256, 1)
            c.hold(1)
            c.hold(256, 1)
            c.hold(3)
        todo.remove(here)
    for pos in nearest((c.x // 256, c.y // 256), c.yaw // 64 % 2, {home}, world):
        move(c, pos)
    return leave(c), turns


def verify(trace, buttons, world, turns):
    history = {p: set() for p in world}
    start = None
    pairs = 0
    peak = 0
    active = 0
    with trace.open() as stream:
        for i, row in enumerate(csv.DictReader(stream)):
            assert int(row["frame"]) == i and int(row["pad"]) == buttons[i]
            if start is None:
                if row["mode"] == "1":
                    start = i + 1
                continue
            delta = i - start
            assert (
                int(row["sim"]) == (1 + delta // 2) & 65535
                and int(row["pub"]) == (delta // 2) & 65535
            ), (i, row)
            assert row["busy"] == "2" and row["late"] == row["missed"] == "0", (i, row)
            assert int(row["front"]) == 160 + ((delta // 2) & 1)
            assert not int(row["line222"])
            peak = max(peak, int(row["peak_oam"]))
            assert int(row["rays"]) == (0 if int(row["paused"]) else 32 if delta % 2 else 17)
            if delta:
                assert int(row["nmi"]) == (int(prev["nmi"]) + 1) & 65535
            if delta % 2:
                assert row["full_hash"] == prev["full_hash"], (i, row)
                pairs += 1
                if row["doors"] == "15" and row["mode"] == "1":
                    assert row["frags"] == "12" and row["blocks"] == "0", (i, row)
                    history[int(row["x"]) // 256, int(row["y"]) // 256].add(int(row["yaw"]))
                    active += 1
            prev = row
    assert i + 1 == len(buttons) and row["mode"] == "2" and peak <= 8
    assert all(history.values()), [k for k, v in history.items() if not v][:12]
    complete = {p for p, v in history.items() if len(v) == 256}
    assert turns <= complete, (len(complete), list(turns - complete)[:12])
    return dict(
        refreshes=len(buttons),
        stable_pairs=pairs,
        peak_sprites_per_line=peak,
        active_views_after_last_door=active,
        cells_visited=len(history),
        cells_with_every_heading=len(complete),
        cell_heading_pairs=sum(map(len, history.values())),
        missed=0,
        late=0,
        exit=True,
    )


def main(args):
    d = args.build
    world = cells(d)
    buttons, turns = generate(world, args.stride)
    name = "traverse-" + str(args.stride)
    rom = d / "Nesdoom.nes"
    pad = d / (name + ".pad")
    trace = d / (name + ".csv")
    markers = d / (name + ".log")
    pad.write_bytes(buttons)
    print(len(buttons), "refreshes,", len(turns), "double turns", flush=True)
    if args.frontend:
        with markers.open("w") as log:
            subprocess.run(
                [args.frontend.resolve(), rom.resolve(), pad, trace, "no"], stderr=log, check=True
            )
    result = verify(trace, buttons, world, turns)
    result["rom_sha256"] = sha256(rom.read_bytes()).hexdigest()
    result["input_sha256"] = sha256(buttons).hexdigest()
    result["csv_sha256"] = sha256(trace.read_bytes()).hexdigest()
    with markers.open() as log:
        result["core"] = next(line.strip() for line in log if line.startswith("core="))
        if any(line.startswith("MARK ") for line in log):
            log.seek(0)
            result["observer"] = analyze(log, "PAL" if d.name == "pal" else "NTSC")
    text = json.dumps(result, indent=2)
    (d / (name + ".json")).write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("build", type=Path)
    p.add_argument("frontend", type=Path, nargs="?", help="Omit to recheck an existing trace")
    p.add_argument("--stride", type=int, default=1)
    main(p.parse_args())
