"""Optional sprite priority check using the read-only RAM copy from check/driver.c.

python check/overlap.py build/driver.so build/arc --out build/padcheck
"""

import argparse
import ctypes as ct
from pathlib import Path

from padcheck import B, L, R, U, hold, movies


def replay(host, rom, movie):
    memory = (ct.c_ubyte * 2048)()
    if host.open_cart(bytes(rom)) != 0:
        raise RuntimeError(f"Cannot load {rom}")
    aligned, covered = [], []
    try:
        for frame, buttons in enumerate(movie):
            host.sample(buttons, memory)
            if frame < 1000:
                continue
            v = 0x640 + 32 * (memory[0x57] & 1)
            if memory[v + 17] != 0 or memory[v + 18] != 0 or memory[v + 22] != 1:
                continue
            if memory[v + 20 : v + 22] != memory[v + 24 : v + 26]:
                continue
            aligned.append(frame)
            base = memory[0xFE] * 256 + 128
            # Slot 0 uses tile numbers 81..bf, slot 1 c1..ff. Lower OAM indices win.
            first = memory[base + 1] >> 6 & 1
            if first != memory[v + 17]:
                covered.append(frame)
    finally:
        host.close_cart()
    print(
        rom.name,
        len(aligned),
        "aligned target frames,",
        len(covered),
        "priority violations",
        ("starting at " + str(covered[0])) if covered else "",
    )
    return bool(aligned) and not covered


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("driver", type=Path)
    parser.add_argument("rom_dir", type=Path)
    parser.add_argument("--out", type=Path, default=Path("build/padcheck"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    movie = movies()["tap"][:697] + hold(
        (B, 2), (0, 24), (U, 200), (B | L, 40), (R, 103), (0, 130)
    )
    (args.out / "overlap.pad").write_bytes(movie)
    host = ct.CDLL(str(args.driver.resolve()))
    ok = [
        replay(host, args.rom_dir / (rom + ".nes"), movie) for rom in ("fast", "paced")
    ]
    raise SystemExit(0 if all(ok) else 1)
