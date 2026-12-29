"""Four MMC3 R0 animation phases for the eight original wall finishes.

Append animate(base) to the 64 KiB cartridge's CHR. The 1 KiB bank
number for the 2 KiB R0 window is 64 + 16 * phase + 2 * finish.
Phase zero exactly preserves the original, still material set.
"""

from art import bits, tile
from panels import COPPER, RELAY, SCOPE, atlas
from skins import NAMES, WINDOW, variants


def signal(height, row, phase):
    """One vertical slice of an oscilloscope crest, with fixed end points."""
    bottom = 8 * height - 2.5
    peak = 1 + (0, 0.8, 1.8, 0.8)[phase] * height
    tip = (3.5, 4.75, 3.5, 2.25)[phase]

    def ink(x, y):
        y += 8 * row
        if y < peak - 1:
            return 1
        f = max(0, min(1, (y - peak) / (bottom - peak)))
        left = tip * (1 - f)
        d = min(abs(x - left), abs(x - left - 7 * f))
        if y < peak - 0.35 or y == height * 8 - 1:
            return 2 if d < 1 else 1
        if d < 0.84:
            return 3
        return 2 if d < 1.5 else 1

    return ink


def animate_window(bank, finish, phase):
    ids = atlas()[2]

    def paint(color, name, draw):
        offset = 16 * ids[color, name]
        assert 0 < offset < WINDOW
        bank[offset : offset + 16] = bits(tile(draw))

    def accent(color, name, change):
        # Restrict small lamps and meters to the original painted glass.
        # This keeps the dark surround and any finish-specific detail.
        offset = 16 * ids[color, name]

        def draw(x, y):
            pixel = (bank[offset + y] >> (7 - x)) & 1
            pixel |= ((bank[offset + 8 + y] >> (7 - x)) & 1) << 1
            return change(x, y, pixel) if pixel >= 2 else pixel

        paint(color, name, draw)

    # Six patterns form the three supported trace heights. Reverse the
    # sweep direction on alternating floors while keeping the same phase.
    sweep = 4 - phase if finish & 1 else phase
    for height, marks in enumerate(
        (("trace",), ("scan", "stripe"), ("pulseHigh", "hot", "pulseLow")), 1
    ):
        for row, name in enumerate(marks):
            paint(SCOPE, name, signal(height, row, sweep))

    # Compact meters have two columns moving in opposite directions.
    # Other finishes keep the pressure dial, heat sink or diagnostic bus.
    if finish in (0, 3):
        levels = ((3, 6), (5, 4), (6, 3), (4, 5))[phase]

        def meter(x, y):
            if x % 4 not in (1, 2):
                return 1
            if y == 7:
                return 2
            return 3 if y >= 7 - levels[x // 4] else 1

        paint(SCOPE, "chart", meter)
    else:
        accent(SCOPE, "chart", lambda x, y, c: 3 if x // 2 == sweep else c)

    # Taller bars retain a dark blue body at every level, including when
    # a close panel repeats a column over two neighboring pattern rows.
    low = finish in (2, 4)
    top = (8, 5, 2, 5)[phase] if low else (0, 2, 4, 1)[phase]

    def bar(x, y, c):
        center = 2 <= x <= 4 if low else c == 3
        return (3 if y >= top else 2) if center else c

    accent(SCOPE, "bar", bar)

    # After the breaker is pressed the green power symbol becomes a blue
    # scope. The bottom keypad then chases around its four touch pads.
    xkey, ykey = ((1, 2), (5, 2), (5, 5), (1, 5))[sweep]
    accent(
        SCOPE, "key", lambda x, y, c: 3 if xkey <= x <= xkey + 1 and y == ykey else 2
    )
    accent(
        SCOPE, "frame", lambda x, y, c: 3 if (x < 5) == (phase != 2) and y < 4 else 2
    )

    # Only the small pilot lights move. The tall gate bars, hazard bands,
    # power glyph, room lighting, floor and ceiling all stay unchanged.
    left, right = ((3, 5), (2, 4), (2, 3), (3, 4))[phase]
    accent(
        RELAY,
        "indicator",
        lambda x, y, c: 3 if y in (2, 3) and left <= x <= right else 2,
    )

    def pip(x, y, c):
        if y != 2:
            return c
        return 2 if x == (0, 1, 2, 6)[phase] else 3

    accent(COPPER, "pip", pip)


def animate(base):
    """Return 64 KiB of phase-major R0 windows for a 16 KiB tiles.chr."""
    if len(base) != 16384:
        raise ValueError("expected the original 16 KiB tiles.chr")
    still = variants(base)
    out = bytearray(still)
    for phase in range(1, 4):
        group = bytearray(still)
        for finish in range(len(NAMES)):
            offset = finish * WINDOW
            bank = memoryview(group)[offset : offset + WINDOW]
            animate_window(bank, finish, phase)
        out.extend(group)
    assert len(out) == 65536
    return bytes(out)
