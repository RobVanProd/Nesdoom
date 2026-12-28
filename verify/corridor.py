"""Make a continuous, controller-only run from the foyer to the waste pool.

The route generator runs before power-on. Its only output is a stream of button
presses. The game and emulator never receive the route or any target coordinates.
"""

from argparse import ArgumentParser
import json
from math import cos, hypot, pi, sin
from pathlib import Path
import subprocess

import numpy as np

from capture import digest, inputs, encode
from cartridge import inspect
from fm2 import export
from sector_capture import HZ, locate, motion_check, rows_for
from sector_route import A, B, SELECT, START, UP, DOWN, LEFT, RIGHT, Run, angle
from sector_verify import check, published


class Walk(Run):
    """Plan a path assuming no blocked movement. Check that assumption in the ROM."""

    def __init__(self):
        self.x, self.y, self.yaw = 228, 196, 192
        self.keys = bytearray(92) + bytearray([START]) + bytearray(24)

    def hold(self, n, key):
        super().hold(n, key)
        for _ in range(n):
            self.yaw = (self.yaw + bool(key & RIGHT) - bool(key & LEFT)) % 256
            if key & SELECT:
                continue
            scale = (bool(key & UP) - bool(key & DOWN)) / 64
            self.x += scale * round(32 * cos(pi * self.yaw / 128))
            self.y += scale * round(32 * sin(pi * self.yaw / 128))

    def face(self, yaw, key=0):
        delta = (yaw - self.yaw + 128) % 256 - 128
        self.hold(abs(delta), key | (LEFT if delta < 0 else RIGHT))

    def advance(self, x, y, near=1, limit=53):
        for _ in range(500):
            dx, dy = x - self.x, y - self.y
            if hypot(dx, dy) < near:
                return
            delta = (angle(dx, dy) - self.yaw + 128) % 256 - 128
            key = LEFT if delta < -1 else RIGHT if delta > 1 else 0
            self.hold(1, key | (UP if abs(delta) <= limit else 0))
        raise ValueError(f"Waypoint {(x,y)} unreachable")

    def fire(self):
        self.wait(8)
        self.hold(4, A)
        self.wait(10)

    def shoot(self, x, y):
        self.face(angle(x - self.x, y - self.y))
        self.fire()


def buttons():
    r = Walk()
    r.hold(15, UP)
    for point in (
        (212, 144, 7, 50),
        (225, 115, 5, 40),
        (252, 111, 6, 56),
        (257, 96, 5, 32),
        (260, 68, 6, 44),
        (270, 57, 2, 42),
    ):
        r.advance(*point)
    r.face(241, UP)
    r.face(0)
    r.wait(18)
    r.hold(1, B)
    r.wait(34)
    r.advance(329, 56)
    for target in ((380, 58), (380, 48), (380, 38), (336, 16), (308, 80)):
        r.shoot(*target)
    # Turn back past the monitors, then follow the south corridor.
    r.face(8)
    r.advance(369, 49)
    r.face(19)
    r.face(248)
    r.hold(43, DOWN)
    r.face(64)
    r.hold(4, UP)
    r.face(0, UP)
    r.advance(403, 76, 2, 29)
    for target in ((404, 48), (448, 80), (457, 95)):
        r.shoot(*target)
    for point in ((423, 73, 5, 42), (446, 80, 4, 44), (464, 94, 2, 48), (469, 101, 2, 28)):
        r.advance(*point)
    r.shoot(467, 126)
    r.advance(469, 117)
    for target in ((485, 156), (468, 152), (472, 184)):
        r.shoot(*target)
    r.advance(470, 148, 3)
    r.face(angle(490 - r.x, 165 - r.y))
    # Look up to the ledge. Shoot, turn, then look down at the liquid.
    r.hold(15, SELECT | UP)
    r.hold(10, SELECT)
    r.hold(12, LEFT)
    r.fire()
    r.hold(46, RIGHT)
    r.hold(16, SELECT | RIGHT | DOWN)
    r.hold(4, SELECT | RIGHT)
    r.hold(51, SELECT)
    r.wait(30)
    return bytes(r.keys)


START_VIEW, END_VIEW = 108, 2195  # half-open refresh interval


def capture(build, dest, cores, reuse):
    rom = build / "Nesdoom.nes"
    report = inspect(rom)
    assert report["region"] == "NTSC" and report["board"].startswith("MMC3")
    dest.mkdir(exist_ok=True, parents=True)
    stream = buttons()
    pad = dest / "replay.pad"
    if not reuse:
        pad.write_bytes(stream)
    assert pad.read_bytes() == stream
    export(rom, dest / "Corridor.fm2", "Nesdoom-Sectors", stream, "corridor")
    report["cores"] = {}
    for j, core in enumerate(cores):
        t = dest / core.name if j else dest
        t.mkdir(exist_ok=True)
        if not reuse:
            cmd = [core.resolve(), rom.resolve(), pad, t / "trace.csv"]
            cmd += ["no"] if j else [t / "raw.rgb", t / "sound.s16"]
            log = subprocess.run(cmd, check=True, stderr=subprocess.PIPE, text=True).stderr
            (t / "capture.log").write_text(log)
        log = (t / "capture.log").read_text()
        assert "NTSC=1" in log and "MARK " not in log
        ident = next(s.split(" audio=")[0][5:] for s in log.splitlines() if s.startswith("core="))
        rows = rows_for(t)
        assert bytes(r["pad"] for r in rows) == stream
        stats = check("corridor", rows, "NTSC", None)
        locate(build, published(rows[93:]))
        report["cores"][ident] = stats
        if j:
            continue
        assert ident.startswith("Nestopia ") and "audio=48000.0" in log
        pictures = np.memmap(t / "raw.rgb", dtype="u1", mode="r").reshape(len(rows), 240, 256, 3)
        assert motion_check(pictures, rows) == stats["fine_scroll_steps"]
        audio = np.memmap(t / "sound.s16", dtype="<i2", mode="r")
        assert abs(len(audio) / 96000 - len(rows) / HZ) < 0.01
        assert -32768 < audio.min() < -500 and 500 < audio.max() < 32767
        scene = rows[START_VIEW:END_VIEW]
        assert all(r["show_mode"] == 1 and not r["show_map"] for r in scene)
        assert scene[0]["show_frags"] == 0 and scene[-1]["show_frags"] == 13
        changes = sum(a["view_hash"] != b["view_hash"] for a, b in zip(scene, scene[1:]))
        pans = sum(
            a["pub"] == b["pub"] and a["view_hash"] != b["view_hash"]
            for a, b in zip(scene, scene[1:])
        )
        views = scene[-1]["pub"] - scene[0]["pub"]
        report["excerpt"] = dict(
            core=ident,
            refresh_range=[START_VIEW, END_VIEW],
            seconds=round(len(scene) / HZ, 6),
            new_views=views,
            view_rate=round(views * HZ / len(scene), 3),
            picture_changes=changes,
            scroll_changes=pans,
            picture_change_rate=round(changes * HZ / len(scene), 3),
            frame_rate=HZ,
        )
        print(report["excerpt"], flush=True)
    report["sha256"] = {
        k: digest(dest / k)
        for k in ("replay.pad", "Corridor.fm2", "trace.csv", "raw.rgb", "sound.s16")
    }
    (dest / "capture.json").write_text(json.dumps(report, indent=2) + "\n")


def render(dest, mobile):
    from sector_delivery import verify

    path = dest / ("Corridor-take.mp4" if mobile else "Corridor-full.mp4")
    # Keep the full 256x240 window including the blanking margins. The
    # mobile version samples existing pictures, never interpolating.
    start, stop = START_VIEW / HZ, END_VIEW / HZ
    duration = stop - start
    scale = 4
    args = inputs(dest)
    vf = ""
    if mobile:
        duration = round(duration * 30) / 30
        scale = 3
        vf = f"trim=start_frame={START_VIEW}:end_frame={END_VIEW},setpts=PTS-STARTPTS,fps=30,"
        args += ["-profile:v", "baseline", "-level:v", "3.1"]
    else:
        # Keep the full last refresh's duration in the MP4 time base.
        i = args.index("-i")
        args[i:i] = ["-skip_initial_bytes", str(START_VIEW * 256 * 240 * 3)]
        args += ["-t", str(duration)]
    vf += f"scale={256*scale}:{240*scale}:flags=neighbor:out_color_matrix=bt709,setsar=1,format=yuv420p"
    af = (
        f"atrim=start={start}:end={start+duration},asetpts=PTS-STARTPTS,"
        f"afade=in:d=0.022,afade=out:d=0.2:st={duration-0.2}"
    )
    args += ["-vf", vf, "-af", af]
    args += encode("Nesdoom | E1M1 | From the foyer to the waste pool | NTSC Nestopia", path)
    subprocess.run(args, check=True)
    verify(dest, path, segment=(START_VIEW, END_VIEW), mobile=mobile)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("build", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("cores", type=Path, nargs="+", help="Give Nestopia first")
    p.add_argument("--reuse", action="store_true", help="Use the existing raw capture")
    p.add_argument("--raw-only", action="store_true")
    a = p.parse_args()
    capture(a.build, a.output, a.cores, a.reuse)
    if not a.raw_only:
        render(a.output, True)
        render(a.output, False)
