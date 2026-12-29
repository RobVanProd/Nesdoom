"""Make sure the register-only reader rejects dropped or damaged samples."""

from pathlib import Path
from tempfile import TemporaryDirectory
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "verify"))
from registers import pages, interval_summary, require


def fixture(instruments):
    first, second, reload = (368, 36, 22) if instruments else (400, 32, 6)
    raw = []
    for i in range(10):
        t = 100 + i * 29781
        front = 0xA0 + ((i // 3) & 1)
        raw.append((t - 6, 0x2000, front, 0))
        raw.append((t, 0xC000, reload, 0))
        if i == 9:
            break
        if i % 3 in (1, 2):
            raw.append((t + 1000, 0x2000, 0xA4, 0))
            raw.append((t + 4800, 0x2000, front, first))
            raw.append((t + 5600, 0x2000, front ^ 1, second))
        else:
            # The NMI can toggle the page bit to implement negative scrolling.
            raw.append((t + 4700, 0x2000, front ^ 1, 0))
        raw.append((t + 5650, 0xC000, 0xD0, 0))
    return raw


def run(instruments):
    raw = fixture(instruments)
    with TemporaryDirectory() as tmp:
        base = Path(tmp) / "capture.txt"

        def read(lines, counts=True, cold=True):
            base.write_text(
                "".join(
                    f"W {t} {a:04X} {v:02X}" + (f" {n}" if counts else "") + "\n"
                    for t, a, v, n in lines
                )
            )
            return pages(base, cold, instruments)

        for counts in (True, False):
            rows, r = read(raw, counts)
            require(
                r["verified_transfers"] == 3
                and r["verified_ppudata_bytes"]
                == ((2424 if instruments else 2592) if counts else None)
                and interval_summary(rows)["gap_counts"] == {3: 2},
                r,
            )
            away, _ = read(raw[4:], counts, False)
            require(interval_summary(away)["gap_counts"] == {3: 2}, away)

        def corrupt(kind):
            changed = list(raw)
            if kind == "missing marker":
                del changed[4:6]
            if kind == "wrong bit":
                t, a, v, n = changed[4]
                changed[4] = t, a, v ^ 1, n
            if kind == "bad count":
                i = next(
                    i
                    for i, row in enumerate(changed)
                    if row[3] == (368 if instruments else 400)
                )
                changed[i] = (*changed[i][:3], changed[i][3] - 1)
            if kind == "no half":
                i = next(i for i, row in enumerate(changed) if row[2] == 0xA4)
                del changed[i]
            if kind == "bad timing":
                t, a, v, n = changed[4]
                changed[4] = t + 1, a, v, n
            if kind == "timestamp sequence":
                changed.insert(9, changed[9])
            try:
                read(changed)
            except ValueError:
                return
            raise RuntimeError(f"Accepted corrupt capture for {kind}")

        for kind in (
            "missing marker",
            "wrong bit",
            "bad count",
            "no half",
            "bad timing",
            "timestamp sequence",
        ):
            corrupt(kind)
    print(
        "Verified valid dumps and six rejected corruptions for",
        23 if instruments else 25,
        "rows",
    )


if __name__ == "__main__":
    run(False)
    run(True)
