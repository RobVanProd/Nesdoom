"""Record ordinary one-byte-per-vblank controller input from a read-only playtester.

These controls are deliberately external to the ROM. Test each resulting file
from power-on on independent cores. Never connect this helper during validation.
"""

import sys, ctypes as ct
from pathlib import Path
from math import atan2, pi, hypot

R, L, D, U, START, SELECT, B, A = (1 << n for n in range(8))
signed = lambda a: (a + 128) % 256 - 128
yaw = lambda x, y: round(128 * atan2(y, x) / pi) & 255


def turn(d):
    return R if d > 1 else L if d < -1 else 0


class Player:
    def __init__(self, path, hard):
        self.emu = ct.CDLL(str(Path("build/driver.so").resolve()))
        assert self.emu.open_cart(bytes(path)) == 0
        self.ram = (ct.c_ubyte * 2048)()
        self.pad = bytearray()
        self.run(0, 92)
        self.run(START | (B if hard else 0))
        self.run(0, 47)

    def run(self, key, n=1):
        assert 0 <= key <= 254
        for _ in range(n):
            self.emu.sample(key, self.ram)
            self.pad.append(key)

    @property
    def xy(self):
        return tuple(self.ram[i] + self.ram[i + 1] / 256 for i in (10, 12))

    def status(self, what):
        m = self.ram
        print(
            len(self.pad),
            m[0xA7],
            what,
            "xy",
            *(round(v) for v in self.xy),
            "yaw",
            m[14],
            "hp",
            m[15],
            "K",
            m[17] + 100 * m[0x5C7],
            "wave",
            m[191],
            "z",
            m[0xA9] - 32,
            "gate",
            m[186],
            "stage",
            m[189],
            "item",
            m[0xA6],
            flush=True,
        )

    def face(self, to, keys=0):
        for _ in range(160):
            d = signed(to - self.ram[14])
            if abs(d) <= 1:
                return
            self.run(turn(d) | keys)
        raise RuntimeError("turn did not complete")

    def go(self, tx, ty, r=3):
        for _ in range(520):
            x, y = self.xy
            dx, dy = tx - x, ty - y
            if hypot(dx, dy) < r:
                return
            d = signed(yaw(dx, dy) - self.ram[14])
            self.run(turn(d) | (U if abs(d) < 22 else 0))
        raise RuntimeError(f"blocked en route to {tx} {ty}")

    def clear(self, show):
        m = self.ram
        if show:
            self.run(U, 37)
        last = m[17]
        blocked = 0
        for i in range(3000):
            if m[6] != 1:
                raise RuntimeError("defeated")
            if m[0x5D9] == 0 and not m[0x5BA]:
                return
            x, y = self.xy
            d = signed(m[0xAC])
            key = turn(d)
            if abs(d) < 9:
                key |= A
            if not m[0x5D9]:
                key = R
            elif abs(d) > 24:
                if abs(d) < 45:
                    key |= U
            elif abs(d) <= 3:
                t = i // 60
                way = (R, L, L, R)[t % 4]
                key = A | B | way
                if i % 60 > 44:
                    key = A | (U if x < 40 else D)
            if last != m[17]:
                last = m[17]
                blocked = 0
            blocked += 1
            if blocked > 235 and m[0x5D9]:
                # Break away from a target which has closed to point blank.
                if blocked < 289:
                    key = D | A
                elif blocked > 380:
                    blocked = 0
                else:
                    key = turn(d) | A
            self.run(key)
        raise RuntimeError("time out in combat")

    def tour(self, b):
        """Show the landing and two views of the floor from opposite walls."""
        if b == 1:
            self.go(48, 85)
            self.face(192)
            self.status("look toward the steps")
            self.go(48, 10)
            self.face(64)
            self.run(SELECT | D, 18)
            self.status("overlook")
        elif b == 3:
            # Along the moving platform, look at the doors on either side.
            self.run(B | R, 59)
            self.face(142)
            self.run(SELECT | D, 22)
            self.face(232)
            self.run(B | L, 30)
            self.status("freight return")
        elif b == 9:
            # Second stairwell, descend diagonally toward the exit.
            self.face(30)
            self.run(SELECT | D, 24)
            self.go(84, 40)
            self.status("stairs descent")
        elif b == 12:
            self.go(37, 54)
            self.face(128)
            self.status("last crossing")
            self.face(0)

    def advance(self, show, tour=False):
        m = self.ram
        b = m[0xA7]
        self.status("entry")
        self.clear(show)
        self.status("clear")
        side = m[0x5C9]
        ramp = m[0xEE]
        tx = m[0x5C3]
        ty = m[0x5E] - 9 if side else m[0x5D] + 9
        if ramp:
            self.go(tx, 48, 4)
        self.go(tx, ty)
        self.face(64 if side else 192)
        for _ in range(120):
            if not ramp or m[0xA9] == 44:
                break
            self.run(0)
        self.run(0, 6)
        self.run(B, 3)
        self.run(0, 5)
        self.status("charge")
        assert m[192]
        self.face(192 if side else 64)
        if show:
            self.run(SELECT | D, 30)
            self.run(0, 10)
        if tour:
            self.tour(b)
        self.go(tx, 48)
        self.go(m[0x5F] - 16, 48)
        self.face(0)
        self.run(0, 10)
        self.run(B, 3)
        self.run(0, 25)
        self.status("gate")
        if b == 12:
            assert m[6] == 2
            return
        assert m[186] == 16
        for _ in range(125):
            self.run(U)
            if m[0xA7] != b:
                break
        assert m[0xA7] == b + 1
        self.run(U, 18)


def record(path, dest, hard=False, tour=False):
    p = Player(path, hard)
    try:
        for i in range(1, 13):
            p.advance(i in (1, 3, 5, 7, 9, 11), tour)
        p.run(0, 50)
        p.status("won")
    finally:
        p.status("end")
        dest.write_bytes(p.pad)
        p.emu.close_cart()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "route",
        nargs="?",
        choices=("story", "hard", "tour"),
        default="story",
        help="tour uses endurance mode plus extra first-person walkthroughs",
    )
    args = parser.parse_args()
    record(args.rom, args.output, args.route != "story", args.route == "tour")
