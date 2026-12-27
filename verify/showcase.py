"""A reproducible Hangar playthrough. Emits only standard controller samples.

Coordinates below are waypoints in the converted grid, in units of one
map cell. No reads from the game or emulator are used to select buttons.
"""

from math import atan2, pi
from pathlib import Path
import sys


class Controller:
    def __init__(self):
        self.pad = bytearray(132)
        self.x, self.y, self.yaw = 29 * 256 + 128, 25 * 256 + 128, 192
        self.hold(1, 16)
        self.hold(37)

    def hold(self, frames, keys=0):
        self.pad.extend([keys] * frames)

    def turn(self, yaw):
        delta = (yaw - self.yaw + 128) % 256 - 128
        self.hold(abs(delta), 1 if delta > 0 else 2)
        self.yaw = yaw % 256

    def east_west(self, dest):
        delta = round((dest * 256 - self.x) / 17)
        self.turn(0 if delta > 0 else 128)
        self.hold(abs(delta), 8)
        self.x += delta * 17

    def north_south(self, dest):
        delta = round((dest * 256 - self.y) / 17)
        self.turn(64 if delta > 0 else 192)
        self.hold(abs(delta), 8)
        self.y += delta * 17

    def shoot(self, x, y):
        # The sprite projection works in quarter-cell units.
        aim = atan2(y * 4 - self.y // 64, x * 4 - self.x // 64)
        self.turn(round(aim * 128 / pi))
        self.hold(12)
        self.hold(2, 128)
        self.hold(14)

    def pause(self, duration):
        self.hold(1, 16)
        self.hold(duration)
        self.hold(1, 16)
        self.hold(12)

    def use(self):
        self.hold(14)
        self.hold(2, 64)
        self.hold(14)


def clear_rooms(complete):
    c = Controller()
    # West wing and two pairs of guards.
    c.north_south(19.5)
    c.east_west(20.5)
    c.shoot(16.75, 17.25)
    c.shoot(16.75, 21.75)
    c.east_west(13.5)
    c.shoot(10.5, 19.5)
    c.shoot(10, 20.5)
    c.east_west(10.5)
    c.north_south(15.5)
    c.turn(128)
    c.hold(16)
    c.north_south(19.5)
    if complete:
        c.pause(168)
        # First switched door and the computer room.
        c.east_west(32.5)
        c.north_south(8.5)
        c.east_west(35.75)
        c.use()
        c.east_west(39.5)
        c.shoot(39.5, 11)
        c.shoot(43, 3)
        c.east_west(45)
        c.shoot(48.5, 8.25)
        c.shoot(48.5, 7)
        c.shoot(48.5, 5.75)
        c.east_west(32.5)
        c.north_south(19.5)
        # Follow the walkway to the south passage.
        c.east_west(46.5)
        c.north_south(31.5)
        c.shoot(48.25, 32.5)
        c.shoot(52, 31)
        c.east_west(52.5)
        c.north_south(29.5)
        c.east_west(57.5)
        c.use()
        c.east_west(59.5)
        c.turn(64)
    else:
        c.east_west(45.5)
        c.turn(212)
        c.hold(12)
        c.east_west(59.5)
        c.north_south(26.5)
        c.use()
        c.north_south(29.5)
    # Open the inner door, clear the last room, use the exit switch.
    c.use()
    c.north_south(35.5)
    c.shoot(55.75, 35.5)
    if complete:
        c.pause(130)
    c.north_south(39.5)
    c.use()
    return c


def leave(c):
    c.north_south(42.75)
    c.use()
    c.hold(130)
    return c.pad


def play(complete=False):
    return leave(clear_rooms(complete))


if __name__ == "__main__":
    Path(sys.argv[1]).write_bytes(play("--complete" in sys.argv[2:]))
