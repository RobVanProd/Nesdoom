"""Walk from power-on to a chosen stair and viewing angle, using only controller 1."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

from cartridge import inspect
from detail import replay
from fm2 import export
from play.inputs import read_movie
from sector_route import Run, SELECT, UP, DOWN
from sector_verify import scroll_check

# X in eight-unit samples. The camera rises 16 map units for each step.
STAIRS = [(141, 24), (133, 42), (130, 43), (126, 25), (122, 26), (119, 27), (114, 36), (106, 35)]


def walk(step, facing, look):
    """Predict the settled camera and produce the buttons independently of the browser."""
    if not (0 <= step <= 7 and 0 <= facing <= 255 and -10 <= look <= 10):
        raise ValueError("Use a step from 0 to 7, a facing from 0 to 255 and look from -10 to 10")
    x, sector = STAIRS[step]
    r = Run()
    r.walk(228, 148)
    r.walk(x, 148)
    r.turn(facing)
    if look:
        r.hold(abs(look) * 4, SELECT | (UP if look > 0 else DOWN))
    r.hold(42, SELECT if look else 0)
    expected = dict(
        show_x=x * 64,
        show_y=148 * 64,
        show_sector=sector,
        show_eye=32 + step * 16,
        show_yaw=facing,
        show_pitch=look,
    )
    return bytes(r.keys), expected


def check(rows, buttons, expected):
    assert bytes(r["pad"] for r in rows) == buttons
    first = next(r["frame"] for r in rows[93:] if r["pub"] == 1)
    play = rows[first:]
    for k in ("late", "missed", "bad", "fault", "line218", "line222", "blocks"):
        assert not any(r[k] for r in play), k
    assert max(r["peak_oam"] for r in play) <= 8
    assert max(r["maxsteps"] for r in play) < 32
    scroll_check(play)
    # Require every reading to be stable through the last eight refreshes.
    for row in play[-8:]:
        assert row["show_mode"] == 1 and row["show_map"] == 0 and row["scroll_x"] == 0
        for k, value in expected.items():
            assert row[k] == value, (row["frame"], k, row[k], value)
    return dict(views=play[-1]["pub"], last_rgb_hash=play[-1]["full_hash"], matched=True)


def run(build, step, facing, look, cores, saved=None):
    rom = build / "Nesdoom.nes"
    board = inspect(rom)
    assert board["board"].startswith("MMC3")
    buttons, expected = walk(step, facing, look)
    stem = f"walks/step{step}-yaw{facing}-look{look}"
    path = build / (stem + ".fm2")
    path.parent.mkdir(parents=True, exist_ok=True)
    if saved and path.resolve() == saved.resolve():
        raise ValueError("Choose a saved movie outside the generated output path")
    export(rom, path, "Nesdoom-Sectors", buttons, stem)
    if saved and read_movie(saved) != read_movie(path):
        raise ValueError("Region, ROM checksum or controller input differs from the chosen walk")
    report = dict(
        rom_sha256=board["rom_sha256"],
        region=board["region"],
        step=step,
        inputs=len(buttons),
        input_sha256=sha256(buttons).hexdigest(),
        expected=expected,
        saved_movie_checked=bool(saved),
        cores={},
    )
    for index, core in enumerate(cores):
        rows, name = replay(build, core, f"{stem}-{index}", buttons)
        report["cores"][name] = check(rows, buttons, expected)
    (build / (stem + ".json")).write_text(json.dumps(report, indent=2) + "\n")
    print(path, len(buttons), "inputs", len(cores), "cores checked", flush=True)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("build", type=Path, help="directory containing the playable Nesdoom.nes")
    p.add_argument("step", type=int, help="0 at the bottom, 7 at the top")
    p.add_argument("facing", type=int, help="0 to 255 clockwise from east")
    p.add_argument("look", type=int, help="-10 down to +10 up")
    p.add_argument("cores", type=Path, nargs="*", help="optional native test frontends")
    p.add_argument("--saved", type=Path, help="compare a saved browser FM2")
    args = p.parse_args()
    try:
        run(args.build, args.step, args.facing, args.look, args.cores, args.saved)
    except ValueError as e:
        p.error(str(e))
