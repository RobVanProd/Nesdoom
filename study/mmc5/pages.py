"""Recover MMC5 background page cadence without using the game's RAM.

For each page, verify the fetched tile numbers against the two preceding
$2007 bursts, and the extended attributes against the last $5C00+ writes.
This script is specific to the two versions used in this experiment.
"""

import json
from collections import Counter
from pathlib import Path

SAMPLE = range(200, 560)
HZ = 60.09881390
ROOT = Path(__file__).resolve().parent


def measured(kind):
    control = page = frame = prior = -1
    current = None
    extra = {}
    writes, tx, data = [], [], bytearray()
    captures = {}

    def flush():
        if data:
            tx.append(bytes(data))
            data.clear()

    for line in (ROOT / (kind + ".trace")).open():
        r = line.split()
        if not r:
            continue
        if r[0] == "FRAME":
            frame = int(r[1])
            if frame >= SAMPLE.stop:
                break
        if r[0].isdigit():
            a, d = int(r[1], 16), int(r[2], 16)
            if a == 0x5105:
                page = d
            if a == 0x2000:
                control = d
            if a == 0x2006:
                flush()
            if a == 0x2007:
                data.append(d)
            if 0x5C00 <= a < 0x6000:
                extra[a - 0x5C00] = d
                writes.append(a - 0x5C00)
        if r[0] != "T" or frame < 180:
            continue
        y, i, t, a, b = map(int, r[1:])
        if y // 8 != i // 32 or not 32 <= i < 736:
            continue
        assert page in (0, 85) and (control & 1) == page // 85, (frame, page, control)
        if frame not in captures:
            if prior != page:
                prior = page
                flush()
                payload = [part for part in tx if len(part) >= 352]
                current = dict(
                    origin=frame,
                    bank=page // 85,
                    bursts=list(map(len, tx)),
                    data=b"".join(payload),
                    ex=dict(extra),
                    addresses=set(writes),
                    written=len(writes),
                )
                tx = []
                writes = []
            captures[frame] = (current, {})
        v, cells = captures[frame]
        assert v["bank"] == page // 85
        if frame in SAMPLE:
            assert v["data"][i - 32] == t and v["ex"][i] == a
            assert cells.setdefault(i, (t, a, b)) == (t, a, b)
    flips = []
    indices = []
    for f in SAMPLE:
        v, c = captures[f]
        assert len(c) == 704
        if v["origin"] != f:
            if f > SAMPLE.start:
                assert c == captures[f - 1][1]
            continue
        if kind == "before":
            assert v["bursts"] == [448, 384, 32]
        else:
            assert [k for k in v["bursts"] if k >= 352] == [352, 352]
        flips.append(f)
        indices.append(v["written"])
    gaps = [b - a for a, b in zip(flips, flips[1:])]
    kind_count = Counter(tuple(captures[f][0]["bursts"]) for f in flips)
    facts = dict(
        switches=len(flips),
        first=flips[0],
        last=flips[-1],
        gaps=dict(Counter(gaps)),
        average=round(HZ * len(gaps) / sum(gaps), 4),
        tiles_checked=len(SAMPLE) * 704,
        groups=[dict(sequence=q, count=n) for q, n in kind_count.most_common()],
        exram_min=min(indices),
        exram_max=max(indices),
        flips=flips,
    )
    print(kind, {k: v for k, v in facts.items() if k != "flips"})
    if kind == "demo":
        v, c = captures[224]
        assert v["origin"] == 223 and v["written"] == len(v["addresses"]) == 468
        assert v["bursts"] == [352, 352, 32]
        facts["exram223"] = sorted(v["addresses"])
        assert facts["gaps"] == {2: 149, 3: 20}
    return facts


if __name__ == "__main__":
    facts = {key: measured(key) for key in ("demo", "before", "up")}
    (ROOT / "pages.json").write_text(json.dumps(facts, indent=2) + "\n")
