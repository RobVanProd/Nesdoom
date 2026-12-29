"""Reproject the three-riser cross section, measured from either side.

The runtime index is position along the platform normal and the speed
of a ray along that normal per unit of forward travel. A byte gives
the first tile and height of a single riser. The caller separately
tests how much of this cross section precedes the current wall.
"""

from math import sin, cos, pi
from functools import lru_cache


def steps(y):
    return sum(y < i for i in (32, 24, 16))


def offsets(y, v):
    down = y >= 96
    if down:
        y -= 96
    eye = 14 + 4 * steps(y)
    edges = []
    last = 16
    for i in range(3):
        level = steps(y) + (-i if down else i + 1)
        if level > 3 or level <= 0:
            edges.append(0)
            continue
        dy = abs(40 - 8 * level - y - 0.5)
        scale = (v + 0.2) / 46 * 18 / dy

        def row(z):
            return min(16, max(0, round((eye - z) * scale)))

        top, base = row(level * 4), row(level * 4 - 4)
        if down:
            if top >= last:
                last = min(last, top)
            last = min(last, top)
            edges.append((1 + top) if top < 16 else 0)
        elif top < 16:
            edges.append((top << 4) | min(15, max(1, base - top)))
        else:
            edges.append(0)
    return edges


@lru_cache(None)
def tables():
    out = [bytearray() for _ in range(3)]
    for y in range(128):
        for v in range(64):
            for a, e in zip(out, offsets(y, v)):
                a.append(e)
    return out


def speed(rays):
    return bytes(
        min(63, round(46 * abs(sin((a + r) * pi / 128)) / cos(r * pi / 128)))
        for a in range(256)
        for r in rays
    )


def profile(down, edges):
    """Project all the crossings for one ray, covering the nearer faces
    from the top down. A descending lip also clips the wall behind it."""
    rows = [0] * 16
    for edge in edges:
        if not edge:
            continue
        if down:
            rows[edge - 1] = 36
        else:
            top = edge >> 4
            rows[top] = 32
            for j in range(top + 1, min(16, top + (edge & 15))):
                rows[j] = 33
    return tuple(rows)


def link_profiles(dest, banks):
    """Store direct draw vectors and paired calls in unused areas
    of each riser bank. Rows below the first possible upward crossing
    and above the last possible downward crossing are never sampled."""
    chunks = []
    for count, tables in enumerate(banks, 1):
        base = (19 + count) * 8192
        # A profile spanning both halves needs six bytes (JSR, JMP).
        # A one-step bank has only three such patterns. Its 64-byte
        # low vector table leaves enough space in the first page.
        spaces = (
            [(64, 256)]
            if count == 1
            else [(1024, 512 * (count + 1)), (8192 - 512 * (count - 1), 8192)]
        )
        slots = iter(at for lo, hi in spaces for at in range(lo, hi - 5, 6))
        for down, profiles in enumerate(tables):
            targets = []
            for a, b in profiles:
                if a and b:
                    at = next(slots)
                    chunks.append((base + at, 6, f" jsr stampA{a}\n jmp stampB{b}\n"))
                    targets.append(f"${0x8000+at:04x}")
                else:
                    targets.append(f"stampB{b}" if b else f"stampA{a}")
            assert len(targets) <= (160 if down else 256)
            for part, prefix in enumerate(("<", ">")):
                at = 512 + 160 * part if down else 256 * part
                source = "".join(
                    " .byte " + ",".join(prefix + x for x in targets[i : i + 8]) + "\n"
                    for i in range(0, len(targets), 8)
                )
                chunks.append((base + at, len(targets), source))
    with (dest / "stairbanks.inc").open("w") as f:
        pos = 0
        for at, n, fragment in sorted(chunks):
            assert at >= pos
            if at > pos:
                f.write(f' .incbin "tables.bin",{pos},{at-pos}\n')
            f.write(fragment)
            pos = at + n
        assert pos <= 24 * 8192
        f.write(f' .incbin "tables.bin",{pos},{24*8192-pos}\n')
        f.write(
            '.ifdef VAULT\n .incbin "profile.bin"\n .repeat 28\n .res 8192,$ff\n .endrepeat\n.else\n'
        )
        f.write(' .incbin "tables.bin",196608\n.endif\n')


def emit_profiles(dest):
    """Classify each step profile into one or two short tile stamps."""
    halves = [{(): 0}, {(): 0}]
    banks = []
    out = []
    for count in range(1, 4):
        data = bytearray(8192)
        profiles = []
        for down in (0, 1):
            patterns = {(0,) * 16: 0}
            for y in range(96):
                if (steps(y) if down else 3 - steps(y)) < count:
                    continue
                k = y + 96 * down
                assert 8 * (count + 1) <= k < 128 - 8 * (count - 1)
                for v in range(64):
                    cells = profile(down, offsets(k, v)[:count])
                    data[64 * k + v] = patterns.setdefault(cells, len(patterns))
            stamps = []
            for cells, n in patterns.items():
                assert n < (160 if down else 256)
                if down:
                    data[832 + n] = next((i for i, t in enumerate(cells) if t), 16)
                pair = []
                for h, (lo, hi) in enumerate(((0, 8), (8, 16))):
                    rows = tuple((i, cells[i]) for i in range(lo, hi) if cells[i])
                    pair.append(halves[h].setdefault(rows, len(halves[h])))
                stamps.append(pair)
            profiles.append(stamps)
        banks.append(profiles)
        out.append(data)
    link_profiles(dest, banks)
    with (dest / "stairs.inc").open("w") as f:
        for table, stamps in zip(("A", "B"), halves):
            for rows, i in stamps.items():
                f.write(f"stamp{table}{i}:\n")
                if table == "B" and rows:
                    start = rows[0][0]
                    # The cheaper one-row stamps can run into the
                    # unused seven bytes of padding. Skip longer stamps
                    # when the full run is beyond the bottom edge.
                    if start >= 10 and len(rows) >= 2:
                        f.write(f" lda viewMid\n cmp #{25-start}\n bcc :+\n rts\n:\n")
                    end = rows[-1][0] + 1
                    f.write(
                        f" ldy #{end}\n cpy stairExtent\n bcc :+\n sty stairExtent\n:\n"
                    )
                pos = -2
                for ink in sorted(set(t for _, t in rows)):
                    f.write(f" lda #{ink}\n")
                    for j, t in rows:
                        if t == ink:
                            f.write(" iny\n" if j == pos + 1 else f" ldy #{j}\n")
                            f.write(" sta (ledgePtr),y\n")
                            pos = j
                f.write(" rts\n")
    return out
