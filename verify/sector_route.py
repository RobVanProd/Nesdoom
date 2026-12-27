"""Controller-only Hangar replay. There is no reader for this file in the game.

Coordinates count 8-unit intervals east and south from the NW map corner.
One key byte per controller poll, in NES serial order, A in bit 7.
"""

from math import atan2, pi
from pathlib import Path
import sys

A, B, SELECT, START, UP, DOWN, LEFT, RIGHT = (128, 64, 32, 16, 8, 4, 2, 1)


def angle(dx, dy):
    return round(atan2(dy, dx) * 128 / pi) % 256


class Run:
    def __init__(self):
        self.x, self.y, self.yaw = 228, 196, 192
        self.keys = bytearray(92)
        self.events = []
        self.hold(1, START)
        self.wait(52)

    def hold(self, n, key):
        assert n >= 0
        self.keys.extend(bytes((key,)) * n)

    def wait(self, n=18):
        self.hold(n, 0)

    def turn(self, yaw, fast=False):
        d = (yaw - self.yaw + 128) % 256 - 128
        key = LEFT if d < 0 else RIGHT
        n = abs(d)
        if fast:
            self.hold(n // 2, key | B)
            n %= 2
        self.hold(n, key)
        self.yaw = yaw % 256

    def note(self, label):
        self.events.append((len(self.keys) - 1, self.x, self.y, self.yaw, label))

    def walk(self, x, y, fast=False):
        dx, dy = x - self.x, y - self.y
        assert (dx == 0) != (dy == 0)
        goal = angle(dx, dy)
        if (self.yaw - goal) % 256 == 128:
            key = DOWN
        else:
            self.turn(goal, fast)
            key = UP
        n = 2 * (abs(dx) + abs(dy))
        assert n == int(n)
        if fast:
            self.hold(int(n) // 2, key | B)
            n %= 2
        self.hold(int(n), key)
        self.x, self.y = x, y

    def shoot(self, x, y):
        self.turn(angle(x - self.x, y - self.y))
        self.wait()
        self.note("fire")
        self.hold(2, A)
        self.wait(17)

    def use(self, approach=20, opening=65):
        self.wait(approach)
        self.note("use")
        self.hold(2, B)
        self.wait(opening)

    def pause(self, n=90):
        self.hold(1, START)
        self.wait(n)
        self.hold(1, START)
        self.wait(23)


def stairs(r, tour=False):
    r.walk(228, 148)
    r.wait()
    if tour:
        r.walk(156, 148)
        r.wait(32)
        r.hold(22, SELECT | UP)
        r.hold(32, SELECT)
        r.wait(24)
    r.walk(141, 148)
    r.wait(60)
    r.note("foot of stairs")
    for x in (133, 130, 126):
        r.walk(x, 148)
        r.wait(12)
    r.note("three steps")
    for yaw in (192, 64):
        r.turn(yaw, fast=yaw == 64)
        r.hold(68, SELECT | DOWN)
        r.note("lower guard")
        r.hold(2, SELECT | DOWN | A)
        r.hold(34, SELECT)
        r.wait()
    r.turn(128)
    for x in (122, 119):
        r.walk(x, 148)
        r.wait(12)
    r.wait(72)
    r.note("upper guards")
    r.shoot(76, 148)
    r.walk(114, 148)
    r.wait(12)
    r.walk(106, 148)
    r.wait(16)
    r.note("landing")
    r.shoot(83, 156)
    r.walk(68, 148)
    r.wait(30)
    r.note("armor")
    r.turn(0)
    r.walk(111, 148)
    r.wait(25)
    r.hold(96, SELECT | DOWN)
    r.note("look down")
    r.wait(20)
    for x in (115, 119, 123, 127, 131, 135, 142):
        r.walk(x, 148)
        r.wait(12)
    r.wait(30)
    r.note("down")
    r.walk(192, 148)
    r.wait()
    r.note("return")


def corridor(r, tour=False):
    r.walk(192, 115)
    r.walk(258, 115)
    r.walk(258, 64)
    r.walk(266, 64)
    r.walk(266, 56)
    r.walk(274 if tour else 282, 56)
    r.use(45, 90)
    r.walk(328, 56)
    r.wait(16)
    r.note("computer room")
    r.shoot(380, 58)
    r.shoot(380, 48)
    r.shoot(380, 38)
    r.shoot(336, 16)
    r.shoot(308, 80)
    r.walk(328, 76)
    r.walk(403, 76)
    r.shoot(404, 48)
    r.shoot(448, 80)
    r.shoot(457, 95)
    r.walk(452, 76)
    r.walk(452, 96)
    r.walk(469, 96)
    r.shoot(467, 126)
    r.walk(469, 117)
    r.wait()
    r.note("pool")


def courtyard(r):
    """Descend below the junction and climb out into the open air."""
    r.walk(418, 225, True)
    r.shoot(408, 240)
    for x, y in [(418, 235), (408, 235), (408, 242)]:
        r.walk(x, y, True)
    r.shoot(378, 250)
    r.walk(384, 242, True)
    r.walk(384, 248, True)
    r.wait(24)
    r.note("medkit")
    r.walk(384, 242, True)
    r.walk(365, 242, True)
    r.walk(365, 194, True)
    r.wait()
    r.note("outside")
    r.walk(324, 194, True)
    r.walk(324, 154, True)
    r.wait(16)
    r.note("blue armor")
    for x, y in [
        (324, 194),
        (365, 194),
        (365, 242),
        (408, 242),
        (408, 235),
        (418, 235),
        (418, 225),
        (469, 225),
    ]:
        r.walk(x, y, True)
    r.wait()
    r.note("back")


def toward_exit(r, full=False):
    r.shoot(485, 156)
    r.shoot(468, 152)
    r.shoot(472, 184)
    r.turn(64)
    if full:
        r.walk(469, 132)
        r.shoot(478, 192)
        r.turn(64)
    r.walk(469, 225)
    r.wait()
    r.note("door junction")
    r.turn(128)
    r.use()
    if full:
        courtyard(r)
    r.turn(64)
    r.walk(469, 239)
    r.use()
    if full:
        r.shoot(480, 276)
        r.turn(64)
    r.walk(469, 273)
    r.wait()
    if full:
        r.shoot(473, 296)
        r.turn(64)
    r.note("lowering wall")


def lift(r, full=False):
    r.wait(35)
    # Cross linedef 195, then race the timer back to the bottom of the lift.
    # At 45 degrees, running covers 46/64 of a unit on both axes per poll.
    r.walk(469, 100, True)
    r.note("lift trigger")
    r.walk(469, 112, True)
    r.turn(32, True)
    r.hold(74, B | UP)
    r.x += 74 * 46 / 64
    r.y += 74 * 46 / 64
    offset = r.x - int(r.x)

    def run(x, y):
        r.walk(x + offset, y + offset, True)

    run(522, 227)
    if full:
        run(539, 227)
        r.wait(15)
        r.note("aboard")
        r.wait(135)
    else:
        # Back onto the deck and watch the guard slip below eye level.
        # X, Y, yaw and the horizon stay fixed during the entire rise.
        r.turn(128, True)
        run(542, 227)
        r.hold(14, SELECT | DOWN)
        r.note("aboard")
        r.hold(100, SELECT)
    r.note("raised")
    if not full:
        r.turn(0, True)
    r.walk(550 + offset, r.y)
    r.wait(30 if full else 16)
    r.note("upper floor")
    # Walk out through the upper passage. The low ceiling in sector 58
    # prevents a player on the raised platform from stepping straight back.
    for x, y in [(550, 161), (556, 161), (556, 138), (548, 138), (548, 120), (518, 120)]:
        run(x, y)
    r.turn(64)
    r.hold(60, SELECT | DOWN)
    r.note("drop")
    r.wait()
    r.walk(r.x, 138 + offset)
    r.wait(25)
    r.note("landed")
    r.shoot(512, 182)
    r.shoot(524, 178)
    if full:
        run(518, 227)
        r.shoot(498, 230)
        run(500, 227)
        run(500, 220)
        r.wait()
        r.note("side alcove")
        run(500, 227)
        run(518, 227)
        run(518, 138)
    run(469, 138)
    r.wait()
    run(469, 273)
    r.wait()
    r.note("junction again")


def leave(r, full=False):
    offset = r.x - int(r.x)
    r.walk(r.x, 298 + offset)
    if full:
        for x in (438, 506):
            r.walk(x + offset, r.y)
            r.shoot(x if x < 500 else x - 1, 282)
            r.shoot(x if x < 500 else x - 2, 276)
            r.walk(r.x, 264 + offset)
            r.wait(20)
            r.note("ammo")
            r.walk(r.x, 298 + offset)
        r.walk(456 + offset, r.y)
        r.wait()
    r.walk(472 + offset, r.y)
    r.walk(r.x, 316 + offset)
    r.use()
    r.shoot(472, 346)
    r.walk(r.x, 340 + offset)
    r.turn(128)
    r.walk(467 + offset, r.y)
    r.use()
    r.wait(115 if full else 135)
    r.note("exit")


def run(full=False):
    r = Run()
    stairs(r, tour=not full)
    if not full:
        r.pause()
    corridor(r, tour=not full)
    toward_exit(r, full)
    lift(r, full)
    leave(r, full)
    return r


if __name__ == "__main__":
    route = run("--full" in sys.argv)
    Path(sys.argv[1]).write_bytes(route.keys)
    for frame, x, y, yaw, name in route.events:
        print(f"{frame/60.0988139:7.2f}s  {frame:5}  {name}")
