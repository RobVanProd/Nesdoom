"""Compare three power-on controller runs of the same Arc Fault ROM."""

import argparse
from pathlib import Path
import json
from itertools import groupby

from profiler import read_rows
from circuit import require

INPUTS = Path(__file__).resolve().parent / "inputs" / "arc"


def test(folder):
    light, dark, tap = (
        read_rows(folder / (name + ".csv")) for name in ("light", "dark", "tap")
    )
    for rows, name in zip((light, dark, tap), ("light", "dark", "tap")):
        keys = (INPUTS / (name + ".pad")).read_bytes()
        require(
            len(rows) == len(keys) == 1311
            and all(
                r["frame"] == i and r["pad"] == b
                for i, (b, r) in enumerate(zip(keys, rows))
            ),
            name,
        )
        require(
            all(
                not (r["missed"] or r["late"] or r["fault"] or r["bad"])
                for r in rows[96:]
            ),
            name + " fault",
        )
    fields = [
        k for k in light[0] if k not in ("pad", "keys") and not k.endswith("hash")
    ]
    # Hash fields include the unobserved lamp setting as well as visible pixels.
    # Require all named gameplay, timing and display-state fields to agree.
    for i, (a, b, c) in enumerate(zip(light, dark, tap)):
        for k in fields:
            require(a[k] == b[k] == c[k], f"disagreement in {k} at {i}")
        require(a["full_hash"] == c["full_hash"], f"single-refresh press failed at {i}")

    def pulses(data):
        return [
            len(list(g)) for k, g in groupby(data, key=lambda r: r["pad"]) if k == 96
        ]

    require(
        len(pulses(tap)) == len(pulses(light)) >= 4
        and set(pulses(tap)) == {1}
        and set(pulses(light)) == {5},
        "ineffective tap fixture",
    )
    changed = [a["full_hash"] != b["full_hash"] for a, b in zip(light, dark)]
    require(
        all(changed[120:328]) and not any(changed[328:400]) and all(changed[400:654]),
        "unexpected lamp sequence",
    )
    require(
        light[591]["show_frags"] == 0
        and light[592]["show_frags"] == 1
        and light[604]["id0"] == 255,
        "sentry test missed",
    )
    return dict(
        refreshes=len(light),
        state_fields=len(fields),
        different_from_dark=sum(changed),
        single_taps=len(pulses(tap)),
        identical_after_taps=len(tap),
        both_dark_inclusive=[328, 399],
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(json.dumps(test(**vars(parser.parse_args())), indent=2))
