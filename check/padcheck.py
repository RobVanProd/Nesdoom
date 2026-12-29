"""Power-on controller regressions. Supply the directory with the compiled Arc Fault cartridges.

  python check/padcheck.py build/arc --core observer --out build/padcheck

Uses the unmodified verify/headless.c host. Every movie is a raw byte per NTSC
refresh. No live feedback, memory writes, savestates or host timing required.
"""

import argparse
import csv
import random
import subprocess
from itertools import groupby
from pathlib import Path
from types import SimpleNamespace

R, L, D, U, START, LOOK, B, A = [1 << n for n in range(8)]


def hold(*steps):
    return b"".join(bytes([buttons]) * n for buttons, n in steps)


def movies():
    start = hold((0, 92), (START, 1), (0, 47))
    hard = hold((0, 92), (B | START, 1), (0, 47))
    # Shoot both sentries, climb to the relay, come back down, approach gate.
    bay = start + hold((A, 32), (L, 29), (A, 62), (R, 29), (U, 79), (B | L, 92))
    bay += hold((0, 8), (B, 3), (0, 5), (B | R, 92), (U, 118), (0, 8))
    climb = hold((U | A, 57), (L | B, 101), (A, 8), (LOOK | U, 12), (LOOK, 6), (0, 12))
    tilt = hold((LOOK | D, 12), (LOOK, 6), (START, 1), (0, 15), (A, 1), (B | R, 15))
    resume = hold((A, 1), (U, 14), (START, 1), (0, 14), (R, 64), (U | A, 60))
    run = hold((B | R, 205), (L | A, 72), (D | A, 80), (0, 18))
    enter = hold((B, 2), (0, 24), (U, 23), (0, 20), (A, 54), (D, 21))
    again = hold((0, 30), (U, 21), (A, 54), (D, 21), (0, 20), (U, 25), (0, 20))
    respawn = hold((0, 1800), (START, 1), (0, 25), (A, 120))
    pan = hold((LOOK | L | D, 30), (LOOK | R | U, 21), (0, 10))
    # Alternate crossings at the jamb, then deliberately reopen the western gate.
    door = bay + hold((B, 2), (0, 24))
    jamb = hold(
        (U, 16),
        (B | R, 46),
        (D | R, 12),
        (B | L, 50),
        (B | R, 50),
        (B | L, 27),
        (U, 20),
        (B | R, 44),
    )
    jamb += hold(
        (0, 24),
        (B | L, 42),
        (0, 8),
        (L, 12),
        (B, 3),
        (0, 25),
        (D, 72),
        (U, 96),
        (D, 96),
    )
    jamb += hold((U, 190), (B | R, 72), (B | L, 144), (R, 128), (0, 18))
    # Open the entrance to bay 3, once retreating mid-hit and once testing the lift.
    third = door + hold(
        (U, 11), (0, 14), (A, 60), (R, 14), (A, 60), (L, 14), (U, 118), (B | R, 34)
    )
    third += hold((0, 5), (B, 3), (0, 6), (B | L, 34), (U, 60), (0, 5), (B, 2), (0, 24))
    ride = hold(
        (U, 188), (B | R, 111), (LOOK | U, 16), (START, 1), (0, 18), (START, 1), (0, 18)
    )
    ride += hold(
        (B, 2),
        (0, 5),
        (R | LOOK | D, 127),
        (B | R | A, 155),
        (0, 65),
        (L | LOOK | U, 126),
    )
    ride += hold(
        (B | L | A, 210),
        (B | R, 161),
        (B | L, 192),
        (R | A, 135),
        (L | A, 135),
        (0, 40),
    )
    retry = hold(
        (A, 50),
        (L, 29),
        (A, 85),
        (R, 29),
        (0, 1750),
        (START, 1),
        (0, 20),
        (A, 60),
        (0, 24),
    )
    rng = random.Random(110454)
    noise = hold(
        *[
            (
                rng.choice((U, D, 0))
                | rng.choice((L, R, 0))
                | rng.choices([A, A | B, B, LOOK, 0, START], [3, 2, 3, 1, 1, 0.2])[0],
                rng.choice([1, 1, 2, 3, 4, 9, 10, 18, 24, 38]),
            )
            for _ in range(480)
        ]
    )
    return dict(
        abuse=start + climb + tilt + resume + run,
        tap=bay + hold((0, 1), (B | R, 1), (0, 38)),
        retreat=bay + enter + again,
        strobe=start + hold((U | START, 1), (U, 2)) * 154 + bytes(120),
        hard=hard + respawn + pan,
        stress=hard + noise,
        near=door + jamb,
        again=hard + retry,
        flash3=third + hold((U, 11), (0, 10), (A, 4), (A | D, 14), (0, 15)),
        lift=third + ride,
    )


def require(condition, why):
    if not condition:
        raise ValueError(why)


def changes(values):
    return [k for k, _ in groupby(values)]


def check(path, pad, rom, case):
    with path.open() as f:
        rows = [
            SimpleNamespace(**{k: int(v) for k, v in r.items() if "hash" not in k})
            for r in csv.DictReader(f)
        ]
    require(
        len(rows) == len(pad)
        and all(x.pad == k and x.frame == i for i, (x, k) in enumerate(zip(rows, pad))),
        "incomplete replay",
    )
    # Host encodes camera fields 10..15 as signed heights, including door bytes.
    active = [x for x in rows if x.frame >= 92 and x.pub]
    require(
        active and active[0].pub == 1 and active[0].frame < 120, "game did not start"
    )
    views = []
    prev = None
    speed = {
        "vault": "free",
        "meter": "free",
        "lit30": "free",
        "lit25": "fast",
        "lit20": "paced",
    }.get(rom, rom)
    cadence = {"fast": (3, 2, 3, 2, 2), "paced": (3,), "compact": (3,), "free": (2,)}[
        speed
    ]
    for x in active:
        where = f"at frame {x.frame}"
        require(
            x.peak_oam <= 8 and not x.line218 and not x.line222, "OAM overflow " + where
        )
        require(
            not (x.bad | x.fault | x.late | x.missed) and x.maxsteps <= 3,
            "renderer fault " + where,
        )
        if prev:
            require(
                (x.irq - prev.irq) % 256 == 1 and (x.nmi - prev.nmi) % 65536 == 1,
                "IRQ or NMI count " + where,
            )
        prev = x
        if views and x.pub == views[-1].pub:
            continue
        if views:
            old = views[-1]
            require(
                old.pub + 1 == x.pub
                and x.frame - old.frame == cadence[(len(views) - 1) % len(cadence)],
                "incorrect display cadence " + where,
            )
        views.append(x)
        x.gate = x.door_1 // 8 + 32
        x.edge = x.door_2 // 8 + 32
        x.relay = x.door_3 // 8 + 32
        x.clock = x.secret // 8 + 32
        require(
            x.show_mode in (1, 3) and x.show_sector in (1, 2, 3),
            "unexpected scene " + where,
        )
        require(
            0 <= x.show_hp <= 99 and 0 <= x.show_ammo <= 60 and abs(x.show_pitch) <= 3,
            "state out of bounds " + where,
        )
        if x.show_mode != 1 or x.show_map:
            continue
        width, north, south = ((96, 4, 92), (72, 22, 70), (120, 14, 92))[
            x.show_sector - 1
        ]
        px, py = x.show_x // 256, x.show_y // 256
        require(
            0 <= px < width and north <= py < south,
            "walked through wall " + where,
        )
        if px < 4 or px >= width - 4:
            require(
                40 <= py < 56 and x.gate >= 14 and x.edge == (2 if px < 4 else 1),
                "outside open doorway " + where,
            )
        h = 0
        if x.show_sector == 1:
            h = max(0, min(3, 4 - py // 8)) * 32
        if x.show_sector == 3 and py >= 72:
            h = x.lift + 256
            require(h in (0, 32, 64, 96), "invalid lift height " + where)
        require(
            x.show_feet == h and x.show_eye == h + 112,
            "floor or camera mismatch " + where,
        )
        for i in (0, 1):
            slot = getattr(x, f"id{i}")
            require(slot in (i, 255), "invalid sprite id " + where)
            if slot == i:
                require(
                    8 <= getattr(x, f"sx{i}") <= 248
                    and 31 <= getattr(x, f"sy{i}") <= 139,
                    "sprite off screen " + where,
                )
        t = x.show_target
        require(
            t == 255
            or (
                t in (0, 1)
                and getattr(x, f"id{t}") == t
                and abs(getattr(x, f"sx{t}") - 128) <= 28
            ),
            "invisible or off-axis target " + where,
        )
    require(
        active[-1].frame - views[-1].frame < cadence[(len(views) - 1) % len(cadence)],
        "publication stalled",
    )
    print(
        f"{len(rows)} refreshes, {len(views)} views, peak {max(x.peak_oam for x in active)} sprites, "
        f"{len(active)-1} IRQ intervals",
        end=" ",
    )
    last = views[-1]
    if case == "abuse":
        paused = [x for x in views if x.show_map]
        require(
            changes(x.show_map for x in views) == [0, 1, 0]
            and changes(x.muted for x in active) == [0, 1, 0],
            "pause, mute or resume",
        )
        require(
            len(
                {
                    (x.show_x, x.show_y, x.show_yaw, x.show_hp, x.show_ammo, x.clock)
                    for x in paused
                }
            )
            == 1,
            "simulation changed on map",
        )
        require(
            last.show_frags == 1
            and 0 < last.show_hp < 99
            and last.show_pitch == 0
            and {x.show_pitch for x in views} == set(range(-3, 4))
            and {x.show_feet for x in views} == {0, 32, 64, 96}
            and last.show_yaw == 248
            and last.show_x // 256 == 4,
            "combat, strafe, tilt or turn",
        )
    if case in ("tap", "retreat"):
        require(
            last.show_frags >= 2
            and any(x.relay for x in views)
            and any(x.show_cell == 61 and x.show_x // 256 == 91 for x in views),
            "gate not reached",
        )
    if case == "tap":
        require(
            last.show_y == 48 * 256 + 104 and not last.show_doors and not last.edge,
            "one-frame B+Right tap at 698 activated gate",
        )
    if case == "retreat":
        require(
            changes(x.show_sector for x in views) == [1, 2, 1, 2, 1, 2]
            and last.show_doors == 1
            and all(x.relay for x in views if x.show_sector == 1 and x.show_doors),
            "door crossing, contact hold or saved relay",
        )
        require(
            last.show_frags <= 3,
            "duplicate score from killing the same bay 2 guard twice",
        )
    if case == "strobe":
        a = next(x for x in views if x.frame >= 140)
        b = next(x for x in views if x.frame >= 606)
        # One sample moves 104/256 of a world unit. One game tick covers three samples.
        require(
            abs(b.show_x - a.show_x) <= 104 * (3 * ((b.clock - a.clock) % 256) + 6),
            f"pause pulsing gained {(b.show_x-a.show_x)/256:.1f} units in "
            f"{(b.clock-a.clock)%256} game ticks",
        )
    if case == "hard":
        require(
            changes(x.show_mode for x in views) == [1, 3, 1]
            and last.games == 2
            and all(x.show_hp == 0 for x in views if x.show_mode == 3)
            and last.show_hp == 99
            and last.show_frags == 1
            and last.show_ammo < 60,
            "death, respawn or weapon",
        )
    if case == "near":
        require(
            changes(x.show_sector for x in views) == [1, 2] * 5
            and last.show_doors == 2,
            "failed to clear the jamb or reopen the gate",
        )
    if case == "again":
        require(
            changes(x.show_mode for x in views) == [1, 3, 1]
            and last.games == 2
            and changes(x.door_4 // 8 + 32 for x in views) == [1, 2],
            "respawn reset cleared wave",
        )
    if case == "flash3":
        require(
            changes(x.show_sector for x in views) == [1, 2, 3, 2]
            and last.show_frags == 4
            and last.show_ammo < 60,
            "hit and retreat not completed",
        )
        require(
            all(x.id0 == x.id1 == 255 for x in views if x.show_sector == 2 and x.relay),
            "phantom sprite in cleared bay after retreat",
        )
    if case == "lift":
        require(
            changes(x.lift_stage for x in views) == [0, 1, 2, 3, 0, 1, 2, 3, 0]
            and any(x.show_map and x.show_feet == 96 for x in views)
            and last.show_sector == 3
            and last.show_feet == 0
            and last.show_hp > 0,
            "lift travel, pause at height or descent",
        )
    if case == "stress":
        require(
            len({x.show_yaw for x in views}) > 64
            and any(x.show_map for x in views)
            and last.shots >= 10,
            "insufficient stress coverage",
        )


def main():
    options = movies()
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("rom_dir", type=Path)
    p.add_argument("--out", type=Path, default=Path("build/padcheck"))
    p.add_argument("--core", default="observer")
    p.add_argument("--cases", choices=options.keys(), nargs="+", default=list(options))
    p.add_argument(
        "--roms",
        choices=(
            "fast",
            "paced",
            "free",
            "compact",
            "lit30",
            "lit25",
            "lit20",
            "meter",
            "vault",
        ),
        nargs="+",
        default=["fast", "paced", "free"],
    )
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    failed = 0
    for case in a.cases:
        movie = a.out / f"{case}.pad"
        movie.write_bytes(options[case])
        for rom in a.roms:
            name = f"{rom}.{case}"
            path = a.out / f"{name}.csv"
            print(name, end=" ", flush=True)
            with (a.out / f"{name}.trace").open("w") as trace:
                subprocess.run(
                    [a.core, a.rom_dir / f"{rom}.nes", movie, path, "no"],
                    stderr=trace,
                    check=True,
                )
            try:
                check(path, options[case], rom, case)
            except ValueError as e:
                print("FAIL", e, flush=True)
                failed += 1
            else:
                print("OK", flush=True)
    raise SystemExit(int(bool(failed)))


if __name__ == "__main__":
    main()
