"""Export the same cold-boot button stream to a text-mode FCEUX movie."""

import base64
import csv
import json
import os
import subprocess
from argparse import ArgumentParser
import hashlib
from pathlib import Path
import uuid

from showcase import play
from sector_route import run
from cartridge import inspect


def select(rom, full):
    board = inspect(rom)
    if board["mirroring"] == "horizontal":
        raise ValueError("Use verify-classic for the original, single-page Hangar route")
    if board["board"].startswith("MMC3"):
        return "Nesdoom-Sectors", run(full).keys, "sweep" if full else "demo"
    if full:
        raise ValueError("The extended route requires the sector build")
    return "Nesdoom-Hangar", play(True), "showcase"


def write_movie(rom, dest, full=False):
    export(rom, dest, *select(rom, full))


def export(rom, dest, name, buttons, route):
    data = rom.read_bytes()
    pal = int(data[12] == 1)
    checksum = base64.b64encode(hashlib.md5(data[16:]).digest()).decode("ascii")
    guid = uuid.uuid5(uuid.NAMESPACE_URL, "https://github.com/Robvanprod/nesdoom#" + checksum)
    if route not in ("demo", "showcase"):
        guid = uuid.uuid5(guid, route)
    with dest.open("w", encoding="ascii", newline="\n") as f:
        f.write(f"""version 3
emuVersion 20605
rerecordCount 0
palFlag {pal}
romFilename {name}{'-PAL' if pal else ''}
romChecksum base64:{checksum}
guid {guid}
fourscore 0
microphone 0
port0 1
port1 1
port2 0
FDS 0
NewPPU 1
binary 0
""")
        for b in buttons:
            pad = "".join(key if b & (1 << i) else "." for i, key in enumerate("RLDUTSBA"))
            f.write(f"|0|{pad}|........||\n")


def check_movie(executable, rom, movie, full=False, source=None):
    """Compare FCEUX RAM with the first clean libretro replay."""
    if source:
        # Additional power-on recordings (door experiment or corridor).
        # Use the same controller-only checks as the two complete routes.
        assert inspect(rom)["board"].startswith("MMC3")
        route = "excerpt"
        with source.open() as f:
            reference = list(csv.DictReader(f))
        buttons = bytes(int(r["pad"]) for r in reference)
        records = [r for r in movie.read_text().splitlines() if r.startswith("|")]
        assert records == [
            "|0|"
            + "".join(key if b & (1 << i) else "." for i, key in enumerate("RLDUTSBA"))
            + "|........||"
            for b in buttons
        ]
    else:
        _, buttons, route = select(rom, full)
        with (rom.parent / (route + "-0.csv")).open() as f:
            reference = list(csv.DictReader(f))
    trace = movie.with_suffix(".csv")
    assert not source or source.resolve() != trace.resolve()
    environment = dict(
        os.environ,
        NESDOOM_TRACE=str(trace.resolve()),
        NESDOOM_INPUTS=str(len(buttons)),
        NESDOOM_SECTORS=str(int(route != "showcase")),
    )
    args = [
        executable,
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
        Path(__file__).with_name("fceux.lua").resolve(),
        rom.resolve(),
    ]
    subprocess.run(args, env=environment, check=True)
    assert bytes(int(r["pad"]) for r in reference) == buttons
    with trace.open() as f:
        data = {int(r["frame"]): r for r in csv.DictReader(f)}
    observed = [data[i] for i in range(8, len(reference))]
    if route == "showcase":
        for i, r in enumerate(reference[8:], 8):
            assert all(r[k] == value for k, value in data[i].items()), (r, data[i])
    else:
        # Emulators disagree slightly on CPU/PPU phase, so individual
        # page flips can fall on adjoining input samples. Check the actual
        # sequence of visible heights and outcomes in the second emulator.
        from sector_verify import values, stairs, moving_geometry, published

        rows = [{k: int(v) for k, v in r.items()} for r in observed]
        for key in "mode x y yaw ammo frags doors shots blocks late missed paused".split():
            assert observed[-1][key] == reference[-1][key], (key, observed[-1], reference[-1])
        views = published(rows)
        assert values(views, "show_mode") == ([1] if source else [1, 2])
        assert all(not (r["late"] or r["missed"] or r["fault"] or r["bad"]) for r in rows)
        assert all(r["front"] == 160 + (r["pub"] & 1) for r in views)
        assert all(r["pub"] == i for i, r in enumerate(views, 1))
        assert min(b["frame"] - a["frame"] for a, b in zip(views, views[1:])) >= 2
        if source:
            visible = "show_x show_y show_yaw show_sector show_feet show_eye show_pitch door_1"
            for k in visible.split():
                assert rows[-1][k] == int(reference[-1][k]), k
            assert values(views, "door_1")[0] == 0
        else:
            stairs(views, pixels=False)
            moving_geometry(views, not full, pixels=False)
    report = dict(
        frames_checked=len(reference) - 8,
        rom_sha256=hashlib.sha256(rom.read_bytes()).hexdigest(),
        fm2_sha256=hashlib.sha256(movie.read_bytes()).hexdigest(),
        comparison=(
            "page order, door and final game state"
            if source
            else "every state" if route == "showcase" else "displayed heights, page order and exit"
        ),
        state_matches=True,
        final={k: int(v) for k, v in data[len(reference) - 1].items()},
    )
    movie.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
    print(report)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("--full", action="store_true", help="29-kill run for the sector cartridge")
    parser.add_argument("out", type=Path)
    parser.add_argument(
        "--check", metavar="FCEUX", help="Play and compare against the corresponding -0.csv trace"
    )
    parser.add_argument(
        "--trace",
        type=Path,
        help="Check an existing one-button or corridor FM2 against this capture",
    )
    args = parser.parse_args()
    if args.trace and (not args.check or args.full):
        parser.error("--trace requires --check and cannot be used with --full")
    if not args.trace:
        write_movie(args.rom, args.out, args.full)
    if args.check:
        check_movie(args.check, args.rom, args.out, args.full, args.trace)
