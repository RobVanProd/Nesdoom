"""Verify the ray diagram against a read-only NES memory trace.

Every recorded ray must agree in both wall ID and quantized depth before
the diagram can be made. Only the companion diagram uses this code. The
game picture is always the unmodified emulator video callback.
"""

from dataclasses import dataclass
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys


@dataclass
class Cast:
    camera: tuple
    ends: list
    live: bytes
    state: dict


class Inspector:
    def __init__(self, build):
        self.rom = (build / "Nesdoom.nes").read_bytes()
        self.labels = {}
        for line in (build / "game.lbl").read_text().splitlines():
            _, addr, key = line.split()
            self.labels[key[1:]] = int(addr, 16) - 0x8000 + 16
        self.world = self.table("world", 75 * 64)
        self.slope = self.table("slope", 256)
        self.phases = self.table("phases", 8 * 256)
        self.rayoff = self.table("rayoff", 32)
        self.enemies = [
            (x / 4, y / 4) for x, y in zip(self.table("enQX", 12), self.table("enQY", 12))
        ]
        self.report = {}

    def table(self, name, n):
        i = self.labels[name]
        return self.rom[i : i + n]

    def step(self, row, off):
        # The cartridge changes exactly one grid coordinate at each
        # crossing. The carry out of the fractional addition selects Y.
        angle = (row["yaw"] + off) & 255
        slope = self.slope[angle]
        dx = 1 if angle < 64 or angle >= 192 else -1
        dy = 1 if angle < 128 else -1
        x0, y0 = row["x"] // 256, row["y"] // 256
        x, y = x0, y0
        fx = (row["x"] // 32) & 7
        fy = (row["y"] // 32) & 7
        phase = (self.phases[256 * fx + angle] + self.phases[256 * fy + ((angle + 64) & 255)]) & 255
        for _ in range(20):
            phase += slope
            if phase >= 256:
                phase -= 256
                y += dy
                # Fraction of the crossed face, for drawing the diagram.
                u = phase / slope
                end = (x + (1 - u if dx > 0 else u), y + int(dy < 0))
            else:
                x += dx
                v = (phase - slope) / (256 - slope)
                end = (x + int(dx < 0), y + (v if dy > 0 else 1 - v))
            if not (0 <= x < 75 and 0 <= y < 47):
                raise ValueError(f"ray escaped grid at {x},{y}")
            cell = self.world[x * 64 + y]
            if cell < 128 or (cell >= 192 and (row["doors"] & (1 << (cell & 7)))):
                continue
            return cell, 4 * max(abs(x - x0), abs(y - y0)), end
        return 128, 127, end

    def inspect(self, folder):
        with (folder / "trace.csv").open() as stream:
            self.rows = [
                {k: int(v) for k, v in row.items() if not k.endswith("hash")}
                for row in csv.DictReader(stream)
            ]
        buf = (folder / "rays.bin").read_bytes()
        assert len(buf) == len(self.rows) * 76
        checked = 0
        hits = 0
        casts = {}
        for i, row in enumerate(self.rows):
            if not row["sim"] or row["mode"] == 0:
                continue
            b = buf[76 * i : 76 * (i + 1)]
            ends = []
            if not row["paused"]:
                assert row["rays"] in (17, 32)
                for x, off in enumerate(self.rayoff):
                    if x >= row["rays"]:
                        break
                    wall, depth, end = self.step(row, off)
                    assert (b[32 + x], b[x]) == (wall, depth), (
                        i,
                        x,
                        row,
                        wall,
                        depth,
                        b[x],
                        b[32 + x],
                    )
                    if row["rays"] == 32:
                        checked += 1
                        hits += depth != 127
                        ends.append(end)
            # Later, look up the last snapshot of view n by its publication
            # number. The two initial callbacks before the first flip have
            # publication number zero.
            if row["paused"] or row["rays"] == 32:
                xy = tuple((row[k] // 32 + 0.5) / 8 for k in ("x", "y"))
                casts[row["sim"]] = Cast(xy, ends, b[64:], row)
        self.frames = [casts[r["pub"]] if r["pub"] else None for r in self.rows]
        assert checked > 0 and all(
            c is None or c.state["paused"] or len(c.ends) == 32 for c in self.frames
        )
        self.report = dict(
            rom_sha256=sha256(self.rom).hexdigest(),
            trace_sha256=sha256(buf).hexdigest(),
            refreshes=len(self.rows),
            complete_3d_views=checked // 32,
            rays_checked=checked,
            wall_hits=hits,
            capped=checked - hits,
            wall_or_depth_mismatches=0,
        )
        return self.report


if __name__ == "__main__":
    inspector = Inspector(Path(sys.argv[1]))
    print(json.dumps(inspector.inspect(Path(sys.argv[2])), indent=2))
