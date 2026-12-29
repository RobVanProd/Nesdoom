"""Original 16-bar score. Each row is a sixteenth at 7 NTSC vblanks."""

from math import pow


def compose(f, emit):
    bass = []
    lead = []
    noise = []
    # Four groups of four bars. Sparse two-voice counterpoint leaves
    # the first pulse free for shots, impacts and electrical arcing.
    roots = (38, 38, 34, 36, 38, 41, 34, 33, 38, 36, 34, 41, 38, 39, 36, 33)
    riffs = (
        (0, None, 0, 12, None, 0, 7, None, 0, 0, None, 7, None, 12, 0, None),
        (0, 0, None, 7, 0, None, 12, 7, None, 0, None, 0, 7, None, 5, None),
        (0, None, 7, None, 12, None, 7, None, 0, None, 7, 12, None, 7, None, 5),
        (0, 0, 7, None, 0, None, 0, 12, 0, None, 12, 0, 7, 7, 5, None),
    )
    tunes = [
        {2: 62, 6: 65, 10: 62, 14: 60},
        {2: 62, 5: 65, 8: 69, 12: 67, 15: 65},
        {1: 65, 6: 62, 10: 58, 13: 60},
        {0: 60, 3: 64, 6: 67, 9: 64, 12: 60},
        {2: 62, 4: 65, 7: 67, 10: 69, 14: 65},
        {1: 69, 6: 72, 9: 69, 12: 65},
        {0: 70, 4: 65, 7: 62, 13: 58},
        {2: 61, 4: 64, 6: 69, 8: 64, 10: 61, 13: 57, 15: 61},
        {4: 74, 10: 72, 13: 69},
        {0: 67, 6: 64, 12: 67},
        {0: 65, 8: 70, 12: 69},
        {0: 69, 4: 65, 10: 60, 13: 65},
        {2: 62, 6: 65, 10: 69, 15: 74},
        {0: 75, 3: 70, 6: 67, 9: 63, 14: 58},
        {2: 60, 5: 64, 8: 67, 11: 70, 14: 72},
        {0: 69, 2: 64, 4: 61, 7: 57, 11: 61, 14: 64},
    ]

    def period(n, div):
        return round(1789773 / div / (440 * pow(2, (n - 69) / 12)) - 1)

    for bar, root in enumerate(roots):
        for j, n in enumerate(riffs[bar // 4]):
            bass.append(0 if n is None else period(root + n, 32))
            lead.append(period(tunes[bar][j], 16) if j in tunes[bar] else 0)
            noise.append(
                9
                if j in (4, 12)
                else (
                    13
                    if j == 0 or (j == 10 and bar % 2 == 0)
                    else 3 if j % 4 == 2 else 0
                )
            )
    for name, track in [("bass", bass), ("lead", lead)]:
        emit(f, name + "Lo", track, True)
        emit(f, name + "Hi", [8 + (x >> 8) if x else 0 for x in track])
    emit(f, "drums", noise)
