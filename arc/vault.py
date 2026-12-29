"""Generate two-pixel edge profiles for the low-light cartridge.

Each pair of edge heights addresses a short row descriptor, never a view.
Adjacent columns share a vertex. A crossing can use two consecutive tiles.
"""

from art import bits, tile
from radiance import indexed, compile_masks, KEEP

FLOOR = 238
SKY = 237
LAMP = 254

FEET = (*range(144, 172), 204, 205, 206, 208, 209, 210)
EAVES = (*range(175, 208, 4), *range(211, 234), 239, 255)
assert len(FEET) == len(EAVES) == 34


def shapes(ceiling):
    # 4 vertical phases times 7 slopes and six second-row continuations.
    # Preserve the unclamped endpoint when crossing a tile boundary.
    pairs = set()
    for phase in range(4):
        for delta in range(4):
            for a, b in ((phase, phase + delta), (phase + delta, phase)):
                pairs.add((a, b))
                if max(a, b) > 4:
                    pairs.add((a - 4, b - 4))
    assert len(pairs) == 34
    pieces = EAVES if ceiling else FEET
    slots = sorted(pieces, key=lambda n: (n not in KEEP, n))
    return dict(zip(sorted(pairs, key=lambda p: (-min(p), p)), slots))


def edge(ceiling, a, b):
    def ink(x, y):
        # A and B are the cuts at opposite ends of the tile, in 2 px steps.
        cut = round((a * (7.5 - x) + b * (x + 0.5)) / 4)
        if ceiling:
            part = y - cut
            if part < 0:
                return 0
            if part == 0:
                return 2
            return 1
        part = cut - y
        if -1 <= part <= 0:
            return 0
        return 2 if part == 1 else 1

    return bits(tile(ink))


def profile(ceiling):
    bank = bytearray([255] * 16384)
    ids = shapes(ceiling)
    for right in range(64):
        for left in range(64):
            l, r = (-left, -right) if ceiling else (left, right)
            row = min(l, r) // 4
            a, b = l - row * 4, r - row * 4
            # The steepest continuous segment covers six pixels. Snap
            # an eight-pixel slope toward the center at the far end.
            if a - b == 4:
                a -= 1
            if b - a == 4:
                b -= 1
            if abs(r - l) > 4:
                # A recess, doorway or change in floor. Keep the actual
                # vertical edge instead of interpolating across thin air.
                data = [127, 0, 0]
            else:
                data = [row & 255, ids[a, b], ids[a - 4, b - 4] if max(a, b) > 4 else 0]
            off = right * 256 + 3 * left
            bank[off : off + 3] = bytes(data)
    return bank


def tables(root, emit):
    (root / "profile.bin").write_bytes(profile(True) + profile(False))
    with (root / "heights.inc").open("w") as f:
        # Project using the distance before the wall texture bin is rounded.
        # Encode H+1 for the rounded average of adjacent samples divided by 2.
        def heig(z):
            return [
                1
                + min(124, max(1, round(8 * z * 18 / (6 * 2 ** (max(0, q - 70) / 24)))))
                for q in range(256)
            ]

        emit(f, "eaves", [v for z in (18, 14, 10, 6) for v in heig(z)], True)
        emit(f, "footings", [v for z in (2, 6, 10, 14, 18, 22, 26) for v in heig(z)])
    with (root / "beacon.inc").open("w") as f:
        # Project the fitting using the eye-to-ceiling distance at the current step.
        emit(
            f,
            "ceilingZ",
            [min(63, round(z * 9 / d)) for z in (18, 14, 10, 6) for d in range(1, 65)],
            True,
        )
    with (root / "vaultglow.inc").open("w") as f:
        for name, data in lamps()[0].items():
            w, h = data.shape
            f.write(f"{name}:\n lda beaconCol\n sec\n sbc #{w//2}\n tax\n")
            f.write(f" lda beaconRow\n sec\n sbc #{h//2}\n sta haloStart\n")
            for column in data:
                f.write(" postLight " + ",".join(str(n) for n in column) + "\n")
            f.write(" rts\n")


def lamps():
    # Rebase the floor gradient to black. This light belongs to the warm
    # ceiling palette and never casts light through a wall.
    stamps, art = indexed(
        {"glowNear": (11, 5), "glowFar": (7, 3)},
        tuple(range(240, 254)),
        True,
        ceiling=True,
    )
    for a in stamps.values():
        w, h = a.shape
        a[w // 2, h // 2] = LAMP
    art[LAMP] = bits(
        tile(
            lambda x, y: int(
                (
                    "00111100",
                    "01122110",
                    "11233211",
                    "12333321",
                    "01233210",
                    "00122100",
                    "00133100",
                    "00011000",
                )[y][x]
            )
        )
    )
    return stamps, art


def cartridge(root):
    data = bytearray((root / "meter.chr").read_bytes())
    masks = set(compile_masks()[1])

    def set_pattern(i, b):
        assert i not in masks and i >= 144
        if i in KEEP:
            assert b[0] == b[8] == 0
        data[16 * i : 16 * i + 16] = b

    for ceiling in (False, True):
        for (left, right), n in shapes(ceiling).items():
            set_pattern(n, edge(ceiling, left, right))
    set_pattern(SKY, bytes(16))
    set_pattern(FLOOR, bits(tile(lambda x, y: 1)))
    for n, b in lamps()[1].items():
        set_pattern(n, b)
    dash = bytearray((root / "meter.bin").read_bytes())
    # Both outermost columns align with the clipped playfield. A fixed
    # sprite already covers the last eight pixels on the right.
    for r in range(3):
        dash[32 * r] = dash[32 * r + 31] = 0
    for i in (4, 5, 12, 13, 20, 21, 28, 29):
        offset = 12 * 1024 + 16 * (dash[i] - 128)
        for y in range(3, 8):
            data[offset + y] |= data[offset + y + 8]
    (root / "vault.bin").write_bytes(dash)
    (root / "vault.chr").write_bytes(data)
