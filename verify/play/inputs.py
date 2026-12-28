"""Read this project's power-on FM2 files with the Python standard library."""

# SPDX-License-Identifier: GPL-2.0-or-later
import argparse
import base64
from hashlib import sha256
from pathlib import Path
import uuid

KEYS = "RLDUTSBA"


def read_movie(path):
    """Accept only the narrow text format written by the player and verify/fm2.py."""
    lines = path.read_text(encoding="ascii").splitlines()
    header = lines[:15]
    if len(header) != 15 or header[3] not in ("palFlag 0", "palFlag 1"):
        raise ValueError("Expected a regional power-on FM2 file")
    pal = header[3] == "palFlag 1"
    checksum = header[5].removeprefix("romChecksum base64:")
    if len(base64.b64decode(checksum, validate=True)) != 16:
        raise ValueError("Invalid movie checksum field")
    ident = uuid.UUID(header[6].removeprefix("guid "))
    if header != [
        "version 3",
        "emuVersion 20605",
        "rerecordCount 0",
        f"palFlag {int(pal)}",
        "romFilename Nesdoom-Sectors" + ("-PAL" if pal else ""),
        "romChecksum base64:" + checksum,
        "guid " + str(ident),
        "fourscore 0",
        "microphone 0",
        "port0 1",
        "port1 1",
        "port2 0",
        "FDS 0",
        "NewPPU 1",
        "binary 0",
    ]:
        raise ValueError("Unexpected movie header")
    pads = bytearray()
    for n, line in enumerate(lines[15:], 1):
        buttons = line[3:11]
        if (
            line != "|0|" + buttons + "|........||"
            or len(buttons) != 8
            or any(k not in (".", want) for k, want in zip(buttons, KEYS))
        ):
            raise ValueError(f"Unexpected input on sample {n}")
        pads.append(sum((ch != ".") << j for j, ch in enumerate(buttons)))
    if not pads:
        raise ValueError("No controller inputs")
    return pal, checksum, bytes(pads)


def label(pad):
    return "".join(k if pad & (1 << i) else "." for i, k in enumerate(KEYS))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("first", type=Path)
    p.add_argument("second", type=Path, nargs="?", help="compare two equal-length runs")
    p.add_argument(
        "--pad", type=Path, help="extract first run into a new file at one byte per input"
    )
    a = p.parse_args()
    pal, checksum, first = read_movie(a.first)
    print("PAL" if pal else "NTSC", len(first), "inputs")
    print("First controller stream SHA-256", sha256(first).hexdigest())
    if a.second:
        pal2, checksum2, second = read_movie(a.second)
        if (pal, checksum, len(first)) != (pal2, checksum2, len(second)):
            p.error("Region, ROM checksum and number of inputs must match")
        print("Second controller stream SHA-256", sha256(second).hexdigest())
        count = 0
        for n, (x, y) in enumerate(zip(first, second), 1):
            if x != y:
                print(f"Input {n}   {label(x)} -> {label(y)}   XOR 0x{x ^ y:02X}")
                count += 1
        print(count, "changed input" if count == 1 else "changed inputs")
    if a.pad:
        with a.pad.open("xb") as f:
            f.write(first)
