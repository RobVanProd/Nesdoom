"""Check a classic, two-page NROM or MMC3 build. Optionally split it for a physical board."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import struct
import json


def labels(path):
    symbols = {}
    for line in path.read_text().splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[0] == "al":
            symbols[parts[2].lstrip(".")] = int(parts[1], 16)
    return symbols


def inspect(path, split=False):
    data = path.read_bytes()
    classic = b"NES\x1a\x02\x01" + bytes(10)
    ntsc = b"NES\x1a\x02\x01\x01" + bytes(9)
    pal = ntsc[:7] + bytes([8, 0, 0, 0, 0, 1, 0, 0, 1])
    mmc3 = b"NES\x1a\x20\x02\x41\x08\0\0\x07\0"
    sectors = data[:16] in (mmc3 + bytes([region, 0, 0, 1]) for region in (0, 1))
    if sectors:
        if len(data) != 540688:
            raise ValueError("Expected 512 KiB PRG + 16 KiB CHR")
        prg, chrdata = data[16:524304], data[524304:]
    else:
        if len(data) != 40976 or data[:16] not in (classic, ntsc, pal):
            raise ValueError("Unexpected header or cartridge size")
        prg, chrdata = data[16:32784], data[32784:]
    vectors = struct.unpack_from("<HHH", prg, len(prg) - 6)
    if not all(0x8000 <= v < 0xFFFA for v in vectors):
        raise ValueError("Bad interrupt vectors")
    two_pages = data[:16] != classic
    report = dict(
        rom_sha256=sha256(data).hexdigest(),
        region="PAL" if data[12] == 1 else "NTSC",
        board="MMC3 (mapper 4)" if sectors else "NROM-256",
        mirroring="vertical" if two_pages else "horizontal",
        prg_sha256=sha256(prg).hexdigest(),
        chr_sha256=sha256(chrdata).hexdigest(),
    )
    tall = sectors and prg[0x7FFF0:0x7FFF4] == b"VIEW"
    if tall:
        if prg[0x7FFF4:0x7FFF8] != bytes((8, 208, 217, 25)):
            raise ValueError("Inconsistent compact HUD descriptor")
        report.update(view_rows=25, playfield_scanlines=[8, 207])
    if sectors:
        assert min(vectors) >= 0xC000 and vectors[1] >= 0xE000
        report.update(prg_rom_kib=512, chr_rom_kib=16, cart_ram_kib=8)
    sym = path.with_name("game.lbl")
    addresses = labels(sym) if sym.is_file() else None
    if addresses is not None:
        names = ("nmi", "boot" if sectors else "reset", "irq")
        if vectors != tuple(addresses.get(k) for k in names):
            raise ValueError(f"{sym} does not match the interrupt vectors of {path}")
        if ("staticOam" in addresses) != two_pages:
            raise ValueError(f"Wrong mirroring or stale labels for {path}")

    if addresses is not None and two_pages:
        # Sprite 0 is in 8x16 mode. Confirm its only opaque pixel coincides
        # with a non-transparent tile pixel on the lower dashboard rule.
        def pixel(tile, u, v):
            i = tile * 16 + v
            return ((chrdata[i] | chrdata[i + 8]) >> (7 - u)) & 1

        if sectors:
            constants = dict(
                line.split("=$")
                for line in path.with_name("constants.inc").read_text().splitlines()
            )
            dashboard = 5 * 8192 + int(constants["dashboard"], 16) - 0xA000
            start = 0x7C000 + addresses["staticOam"] - 0xC000
        else:
            start = addresses["staticOam"] - 32768
            dashboard = addresses["dashboard"] - 32768
        y, id_, attr, x = prg[start : start + 4]
        assert attr == 32
        base = (id_ & 254) + (id_ % 2) * 256
        points = [
            (x + u, y + 1 + v)
            for u in range(8)
            for v in range(16)
            if pixel(base + v // 8, u, v % 8)
        ]
        assert points == [(80, 217 if tall else 221)], points
        u, v = points[0]
        tile = prg[dashboard + 32 * ((v - 192) // 8) + u // 8]
        if sectors and "HUD_BANK" in constants and tile >= 128:
            tile += 8 * 64  # R1 is switched from 2 to 10 for the dashboard.
        assert pixel(tile, u % 8, v % 8)
        report["sprite_zero_hit_xy"] = points[0]
    if split:
        path.with_suffix(".prg").write_bytes(prg)
        path.with_suffix(".chr").write_bytes(chrdata)
    return report


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("--split", action="store_true")
    args = parser.parse_args()
    print(json.dumps(inspect(args.rom, args.split), indent=2))
