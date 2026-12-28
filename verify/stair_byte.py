"""Change one floor byte in two test copies. Feed all three the same controller stream."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from cartridge import inspect
from detail import replay
from fm2 import export
from sector_route import A
from sector_verify import info, scroll_check
from stair_walk import walk

RISES = (16, 24, 32)
APPROACH = 564  # zero-based, final refresh of the browser's step 5, facing 128, look 0
TRIGGER = 656


def buttons():
    route, _ = walk(5, 128, 0)
    assert len(route) == APPROACH + 1
    return route + bytes(TRIGGER - len(route)) + bytes([A]) + bytes(244)


def check(rows, rise):
    assert bytes(r["pad"] for r in rows) == buttons()
    start = next(r["frame"] for r in rows[93:] if r["pub"] == 1)
    play = rows[start:]
    for key in ("late", "missed", "bad", "fault", "line218", "line222"):
        assert all(r[key] == 0 for r in play), key
    assert max(r["peak_oam"] for r in play) <= 8
    assert max(r["maxsteps"] for r in play) < 32
    scroll_check(play)
    allowed = rise <= 24
    z = 56 + rise if allowed else 56
    # Stay on the same tread and at the same heading throughout the shot.
    for row in rows[APPROACH:]:
        assert row["show_feet"] == z and row["show_eye"] == z + 40
        assert row["show_x"] == (119 if allowed else 120) * 64
        assert row["show_y"] == 148 * 64 and row["show_yaw"] == 128
        assert row["show_sector"] == (27 if allowed else 26)
        assert row["show_pitch"] == row["scroll_x"] == 0
        assert row["blocks"] == (0 if allowed else 2)
    before = rows[APPROACH]
    assert before["shots"] == before["show_frags"] == 0
    assert rows[TRIGGER - 1]["shots"] == 0
    last = rows[-1]
    assert last["shots"] == 1 and last["show_ammo"] == 39
    assert last["show_frags"] == int(allowed)
    if allowed:
        assert (before["id0"], before["id1"]) == (3, 15)
        assert before["z0"] == before["z1"] == 104
        assert before["sy0"] == before["sy1"] == (75 if rise == 16 else 79)
    else:
        assert before["id0"] == before["id1"] == 255
    result = info(before, "show_x show_y show_sector show_yaw show_pitch show_feet show_eye blocks")
    result["guards"] = [
        dict(id=before["id" + n], floor=before["z" + n], sprite_y=before["sy" + n])
        for n in "01"
        if before["id" + n] != 255
    ]
    result.update(shots=last["shots"], kills=last["show_frags"])
    return result


def test(build, out, cores, video):
    source = build / "Nesdoom.nes"
    original = source.read_bytes()
    board = inspect(source)
    assert board["board"].startswith("MMC3") and board["view_rows"] == 25
    assert not video or board["region"] == "NTSC"
    constants = dict(
        line.split("=$") for line in (build / "constants.inc").read_text().splitlines()
    )
    # Bank 5 is mapped at $A000. The header precedes the PRG payload.
    table = 16 + 5 * 8192 + int(constants["sectorFloor"], 16) - 0xA000
    index = table + 27
    assert original[table + 26] == 39 and original[index] == 41
    keys = buttons()
    report = dict(
        rom_sha256=board["rom_sha256"],
        region=board["region"],
        chr_sha256=board["chr_sha256"],
        file_offset=index,
        sector=27,
        previous_floor=56,
        controller_samples=len(keys),
        input_sha256=sha256(keys).hexdigest(),
        settled_sample=APPROACH + 1,
        fire_sample=TRIGGER + 1,
        runs=[],
    )
    for delta, rise in enumerate(RISES):
        path = out / f"rise{rise}"
        path.mkdir(parents=True, exist_ok=True)
        rom = path / "Nesdoom.nes"
        if rom.resolve() == source.resolve() or (rom.exists() and source.samefile(rom)):
            raise ValueError("Keep test copies separate from the input ROM")
        data = bytearray(original)
        data[index] += delta
        rom.write_bytes(data)
        trial = inspect(rom)
        assert trial["chr_sha256"] == board["chr_sha256"]
        diffs = [
            i for i, (a, b) in enumerate(zip(original, rom.read_bytes(), strict=True)) if a != b
        ]
        assert diffs == ([index] if delta else [])
        result = dict(
            rise=rise,
            floor=(data[index] - 32) * 8,
            value=data[index],
            rom_sha256=trial["rom_sha256"],
            byte_differences=diffs,
            cores={},
        )
        export(rom, path / "Walk.fm2", "Nesdoom-Sectors", keys, f"rise{rise}")
        for n, core in enumerate(cores):
            rows, name = replay(path, core, f"walk-{n}", keys)
            result["cores"][name] = check(rows, rise)
            if video and n == 0:
                assert name.startswith("Nestopia 2.0")
                subprocess.run(
                    [
                        core,
                        rom,
                        path / "walk-0.pad",
                        path / "video.csv",
                        path / "raw.rgb",
                        path / "sound.s16",
                    ],
                    check=True,
                    stderr=subprocess.PIPE,
                )
                assert (path / "video.csv").read_bytes() == (path / "walk-0.csv").read_bytes()
        outcomes = list(result["cores"].values())
        assert all(item == outcomes[0] for item in outcomes)
        report["runs"].append(result)
        print(board["region"], rise, "unit rise", len(cores), "cores", outcomes[0], flush=True)
    assert source.read_bytes() == original
    (out / "stair-byte.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("build", type=Path, help="playable build including constants.inc")
    p.add_argument("out", type=Path, help="directory for the three test copies and reports")
    p.add_argument("cores", type=Path, nargs="+")
    p.add_argument("--video", action="store_true", help="capture NTSC Nestopia RGB and sound")
    a = p.parse_args()
    test(a.build, a.out, a.cores, a.video)
