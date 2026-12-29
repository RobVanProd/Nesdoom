"""Build a self-contained, offline player with cold-boot controller streams."""

# SPDX-License-Identifier: GPL-2.0-or-later
import argparse
import base64
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

WEB = Path(__file__).resolve().parent


def b64(data):
    return base64.b64encode(data).decode("ascii")


def include_sources(core):
    # Include a complete rebuildable copy of the distributed Nestopia core,
    # including the libretro port, our host and this frontend.
    dest = io.BytesIO()
    with ZipFile(dest, "w") as archive:
        for name in (
            "COPYING",
            "host.c",
            "player.html",
            "player.js",
            "pack.py",
            "check.cjs",
            "replay.cjs",
            "build.sh",
            "README.md",
            "Nestopia-f7f5868.tar.gz",
        ):
            fn = core.parent / name if name.endswith("gz") else WEB / name
            entry = ZipInfo("web/" + name)
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, fn.read_bytes(), compress_type=ZIP_DEFLATED)
    return b64(dest.getvalue())


def image(rom, name):
    data = rom.read_bytes()
    assert data[:5] == b"NES\x1a " and data[5] in (2, 8, 16)
    assert data[6:16] == bytes([0x41, 8, 0, 0, 7, 0, 0, 0, 0, 1])
    assert len(data) == 16 + 512 * 1024 + 8192 * data[5]
    return dict(
        name=name,
        sha=hashlib.sha256(data).hexdigest(),
        checksum=b64(hashlib.md5(data[16:]).digest()),
        chr=data[5] * 8,
        rom=b64(data),
    )


def route(path, cue):
    pad = path.read_bytes()
    assert len(pad) > 100 and 80 <= next(i for i, b in enumerate(pad) if b & 16) <= 100
    chapters = []
    for i, (label, frame) in enumerate(cue):
        frame = frame if frame >= 0 else len(pad) + frame
        assert 0 <= frame < len(pad) and (i == 0 or frame > chapters[-1][1])
        chapters.append([label, frame])
    return dict(keys=b64(pad), chapters=chapters)


def landing(targets, runs, folder):
    """Pack actual power-on controller tests from check/gallery.py."""
    rom = folder / "Nesdoom.nes"
    targets["illuminated"] = image(rom, "Hangar-Lights")
    pads = {}
    for name in ["control", "off", "tap", "pacifist"]:
        path = folder / "gallery" / (name + ".pad")
        pads[name] = path.read_bytes()
        runs[name] = route(
            path,
            [
                ("Stair climb", 565),
                ("Upper landing", 1280),
                ("Before lamp switch", 1400),
                ("Before shot", 1600),
            ],
        )
    assert {len(p) for p in pads.values()} == {1721}
    for left, right, tick, mask in [
        ("control", "off", 1422, 96),
        ("tap", "pacifist", 1635, 128),
    ]:
        diff = [(i, a ^ b) for i, (a, b) in enumerate(zip(pads[left], pads[right])) if a != b]
        assert diff == [(tick, mask)], (left, right, diff[:3])


def pack(output, core, arc, hangar, inputs, prefix, lights=None):
    targets, runs = {}, {}
    for variant, rate, stairs, door, lift in (
        ("fast", "25", 735, 1840, 4110),
        ("paced", "20", 690, 1780, 3870),
        ("free", "30", 730, 1820, 4110),
    ):
        targets[variant] = image(arc / ("lit" + rate + ".nes"), "ArcFault-" + rate + "-Lit")
        runs[variant] = route(
            prefix / ("lit" + rate + ".pad"),
            [
                ("Opening fight", 108),
                ("Climb the stairs", stairs),
                ("View from above", stairs + 195),
                ("Rising door", door),
                ("Freight lift", lift),
                ("Last bay", -1140),
            ],
        )
    for name in ("Vault", "Meter"):
        targets[name.lower()] = image(arc / (name.lower() + ".nes"), "ArcFault-" + name)
    for name in ("light", "dark"):
        runs[name] = route(
            prefix / (name + ".pad"),
            [
                ("Switch lamps" if name == "light" else "No lighting", 120),
                ("Turn and fire", 460),
                ("Climb the stairs", 710),
                ("View from above", 940),
            ],
        )
    targets["hangar"] = image(hangar, "Nesdoom-Hangar")
    for name, stairs, door, lift in (
        ("demo", 565, 3000, 5810),
        ("sweep", 465, 2800, 6970),
    ):
        runs[name] = route(
            inputs / (name + ".pad"),
            [
                ("Start room", 115),
                ("Stairs", stairs),
                ("Upper landing", stairs + 790),
                *([("Look down", 1750), ("Descent", 1870)] if name == "demo" else []),
                ("Rising door", door),
                ("Lift", lift),
                ("Exit", -560),
            ],
        )
    runs["overlook"] = route(
        inputs / "overlook.pad",
        [
            ("Start room", 115),
            ("Stairs", 565),
            ("Upper landing", 1460),
            ("Turn test", 2660),
        ],
    )
    if (inputs / "corridor.pad").is_file():
        runs["corridor"] = route(
            inputs / "corridor.pad",
            [
                ("Reference comparison starts", 108),
                ("Copper corridor", 267),
                ("Doorway", 550),
                ("Monitor wall", 910),
                ("Slime walkway", 1810),
            ],
        )
    if lights:
        landing(targets, runs, lights)
    config = dict(targets=targets, runs=runs, source=include_sources(core))
    html = (WEB / "player.html").read_text()
    for token, body in [
        ("ENGINE", core.read_text()),
        ("CONFIG", json.dumps(config, separators=(",", ":"))),
        ("PLAYER", (WEB / "player.js").read_text()),
    ]:
        assert "</script" not in body.lower()
        tag = "/*" + token + "*/"
        assert html.count(tag) == 1
        html = html.replace(tag, body)
    output.write_text(html, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("output", "core", "arc", "hangar", "inputs", "prefix"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--lights", type=Path, help="Hangar Lights build folder with gallery/")
    pack(**vars(parser.parse_args()))
