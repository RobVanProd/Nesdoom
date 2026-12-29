"""Build gradient tiles and row stamps for the MMC3 lighting pass.

No screen images are stored. A projection supplies a new center, range
and height from the actor and ceiling lamp each view. These are small
ordered-dither kernels, clipped on the CPU against the actual playfield.
"""

from functools import lru_cache
from math import pi, cos, tan
from art import bits, tile, DASH_ALIASES, DASH_DIGITS
from grid import inlays
import panels
import numpy as np

BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))
# Small unused slots in the room finishes and the bottom of R1. The
# first row fetched during the status split must stay black on both sides.
DARK = (124, 125, 126, 127, 131, 132, 133, 134, 137, 139, 140, 141)
BLANK = (234, 235, 236)
KEEP = {128, 129, 130, 135, 136, 138, 142, 143, *DASH_ALIASES.values(), *DASH_DIGITS}
# Each core entry describes the penumbra, not the full room.
SPOTS = {"poolNear": (11, 5), "poolMid": (9, 3), "poolFar": (5, 3)}
SHADE = {"umbraNear": (7, 3), "umbraMid": (5, 2), "umbraFar": (3, 1)}


def coverage(width, height, lit):
    y, x = np.indices((height * 8, width * 8))
    a = (x + 0.5) / (4 * width) - 1
    b = (y + 0.5) / (4 * height) - 1
    r = np.sqrt(a * a + b * b)
    if lit:
        s = np.clip((1 - r) / 0.96, 0, 1)
        bright = 0.67 * s + 3.15 * s * s - 2.13 * s * s * s
    else:
        t = np.clip((1.02 - r) / 0.84, 0, 1)
        bright = 3.4 * t * t - 2.37 * t * t * t
    return bright.reshape(height, 8, width, 8).transpose(2, 0, 1, 3).reshape(-1, 64)


def indexed(family, indices, lit, ceiling=False):
    # Farthest-first prototypes and a few deterministic Lloyd iterations.
    # Keep exact mirror pairs when possible by starting with a symmetric sample.
    tiles = np.concatenate([coverage(w, h, lit) for w, h in family.values()])
    use = tiles.sum(axis=1) >= (3.25 if lit else 2.5)
    data = tiles[use]
    centers = [data[np.argmax(data.sum(axis=1))]]
    for _ in range(1, len(indices)):
        e = ((data[:, None] - np.array(centers)[None]) ** 2).sum(axis=2)
        centers.append(data[np.argmax(e.min(axis=1))])
    c = np.array(centers)
    for _ in range(7):
        choices = ((data[:, None] - c[None]) ** 2).sum(axis=2).argmin(axis=1)
        for k in range(len(c)):
            selected = data[choices == k]
            if len(selected):
                c[k] = selected.mean(axis=0)
    ids = np.zeros(len(tiles), dtype=int)
    ids[use] = np.array(indices)[choices]
    result = {}
    begin = 0
    for name, (w, h) in family.items():
        result[name] = ids[begin : begin + w * h].reshape(w, h)
        begin += w * h
    art = {}
    for ident, surface in zip(indices, c):

        def shade(x, y):
            value = surface[y * 8 + x]
            threshold = (BAYER[y & 3][x & 3] + 0.5) / 16
            if ceiling:
                # The brightest core occupies a smaller area than the floor pool.
                level = value * (1.25 + 0.23 * value)
                return sum(level >= step + threshold for step in range(3))
            if not lit:
                return int(value <= threshold)
            return 1 + int(value >= threshold) + int(value >= 1 + threshold)

        art[ident] = bits(tile(shade))
    return result, art


def remap(patterns, free):
    # The grid's single seam shapes and all orthogonal joins are retained.
    # For rare oblique double edges, score displacement of ink in the 8x8
    # square and share the closest available pattern.
    dark = np.array(
        [
            [
                int(not ((p[y] | p[y + 8]) & (128 >> x)))
                for y in range(8)
                for x in range(8)
            ]
            for p in patterns
        ]
    )
    ids = [i + 144 for i in range(len(patterns))]
    dist = np.sum(np.abs(dark[:, None] - dark[None, :]), axis=2)
    fixed = set(ids) - set(free)
    replace = {}
    for j in free:
        replace[j] = min(fixed, key=lambda q: (dist[j - 144, q - 144], q))
    return replace


@lru_cache(None)
def compile_masks():
    grid, basefloor, baseroof = inlays()
    assert len(grid) == 88
    # Preserve slots that can be prefetched on the top HUD scanline.
    free = tuple(i for i in range(172, 203) if i % 4 != 3)
    assert not KEEP.intersection((*free, *BLANK, *DARK))
    mapping = remap(grid, free)

    def recode(v):
        return [mapping.get(i, i) for i in v]

    floor = recode(basefloor)
    roof = recode(baseroof)
    assert not set((*free, *BLANK, *DARK)).intersection(floor + roof)
    lights, glints = indexed(SPOTS, free + BLANK, True)
    shadows, tints = indexed(SHADE, DARK, False)
    return lights | shadows, glints | tints, floor, roof


def chr_file(root):
    _, pictures, _, _ = compile_masks()
    data = bytearray((root / "live.chr").read_bytes())
    base_ids = set(panels.atlas()[2].values())
    for i, pattern in pictures.items():
        assert i not in base_ids
        for addr in (
            [16 * i]
            if i >= 128
            else [16 * i] + [16 * i + start * 1024 for start in range(48, 128, 2)]
        ):
            data[addr : addr + 16] = pattern
    from launcher import emitter, discharge
    from fleet import pack

    welder = pack(emitter()) + pack(discharge())
    assert len(welder) == 640
    data[4160:4800] = welder
    (root / "lit.chr").write_bytes(data)
    import instruments

    (root / "meter.bin").write_bytes(instruments.build(data))
    (root / "meter.chr").write_bytes(data)
    import vault

    vault.cartridge(root)


def emit_masks(root, emit):
    stamps, _, _, _ = compile_masks()
    with (root / "lightcode.inc").open("w") as f:
        for name, data in stamps.items():
            w, h = data.shape
            f.write(f"{name}:\n lda beaconCol\n sec\n sbc #{w//2}\n tax\n")
            f.write(f" lda beaconRow\n sec\n sbc #{h//2}\n sta haloStart\n")
            for column in data:
                vals = ",".join(str(t) for t in column)
                f.write(f" postLight {vals}\n")
            f.write(" rts\n")
    with (root / "lightdata.inc").open("w") as f:

        def clamp(a, lo, hi):
            return max(lo, min(hi, round(a)))

        # The shadow center is projected through a point six units above
        # the sentry base. The source is 32 units above the main deck.
        for z in range(4):
            emit(
                f,
                "penumbra" + str(z),
                [
                    clamp(((i + 128) % 256 - 128) * 6 / (26 - 4 * z), -12, 12)
                    for i in range(256)
                ],
                z == 0,
            )
        emit(
            f,
            "lightSlope",
            [clamp(15.5 + tan(a * pi / 128) * 18, -7, 38) for a in range(-36, 37)],
        )
        emit(f, "depthGroup", [96 * (abs(a) // 5 % 2) for a in range(-36, 37)])
        f.write(
            "depthBank:\n .byte "
            + ",".join(f">(depthCorrect+{(abs(a)//10)*256})" for a in range(-36, 37))
            + "\n"
        )
        for i in range(4):
            emit(
                f,
                "depthCorrect" if not i else "depthCorrect" + str(i),
                [
                    clamp(d * 0.948 * cos((i * 10 + j * 5 + 2) * pi / 128), 1, 63)
                    for j in range(2)
                    for d in range(96)
                ],
                True,
            )
        emit(
            f,
            "risePixels",
            [
                clamp((14 + z) * 9 / d, 0, 31)
                for z in range(-12, 16, 4)
                for d in range(1, 65)
            ],
            True,
        )
        emit(f, "ceilingOffset", [clamp(144 / d, 0, 31) for d in range(1, 65)])
        f.write(
            "actorFootHigh:\n .byte "
            + ",".join(">(risePixels+" + str(q * 64 - 1) + ")" for q in range(7))
            + "\n"
        )
        f.write(
            "actorFootLow:\n .byte "
            + ",".join("<(risePixels+" + str(q * 64 - 1) + ")" for q in range(7))
            + "\n"
        )
