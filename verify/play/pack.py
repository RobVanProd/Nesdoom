"""Pack an offline Nestopia page. The default build asks for a local ROM."""

# SPDX-License-Identifier: GPL-2.0-or-later
import argparse
import base64
from hashlib import sha256, md5
import json
from pathlib import Path

from inputs import read_movie

HERE = Path(__file__).parent


def pack(core, rom_path, movies, out, embed):
    rom = rom_path.read_bytes()
    assert len(rom) == 540688 and rom[:8] == b"NES\x1a \x02A\x08" and rom[12] == 0

    def b64(data):
        return base64.b64encode(data).decode("ascii")

    # The movie file specifies the MD5 of the cartridge payload in base64.
    checksum = b64(md5(rom[16:]).digest())

    def movie(stem):
        pal, expected, records = read_movie(movies / (stem + "-NTSC.fm2"))
        if pal or expected != checksum:
            raise ValueError(f"{stem} needs the matching NTSC cartridge")
        assert not any(records[:92]) and records[92] == 16
        return records

    closed, opened = movie("Door-closed"), movie("Door-open")
    assert len(closed) == len(opened) == 1661
    assert [(j, a, b) for j, (a, b) in enumerate(zip(closed, opened)) if a != b] == [(1154, 0, 64)]
    config = dict(
        sha256=sha256(rom).hexdigest(),
        checksum=checksum,
        rom=b64(rom) if embed else None,
        door=b64(closed),
        corridor=b64(movie("Corridor")),
        tour=b64(movie("Hangar")),
    )
    page = (HERE / "player.html").read_text()
    engine = core.read_text()
    assert "</script" not in engine.lower() and "\x00" not in engine
    page = page.replace("/*ENGINE*/", engine)
    page = page.replace("/*CONFIG*/", json.dumps(config, separators=(",", ":")))
    page = page.replace("/*PLAYER*/", (HERE / "player.js").read_text())
    out.write_text(page, encoding="utf-8", newline="\n")
    print(out, "with embedded ROM" if embed else "with file picker", config["sha256"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("rom", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--core", type=Path, default=Path("build/play/nestopia.js"))
    p.add_argument("--movies", type=Path, default=Path("replays"))
    p.add_argument("--include-rom", action="store_true", help="embed your copy for private use")
    a = p.parse_args()
    pack(a.core, a.rom, a.movies, a.output, a.include_rom)
