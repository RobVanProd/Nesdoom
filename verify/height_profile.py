"""Export the page-aligned camera log and a static chart, without any game art."""

from argparse import ArgumentParser
import csv
from hashlib import sha256
from html import escape
import json
from pathlib import Path

from sector_capture import rows_for, published

COLUMNS = (
    "frame seconds pub show_mode show_map show_x show_y show_yaw show_sector show_feet "
    "show_eye show_pitch door_1 door_2 door_3 door_4 secret lift lift_stage id0 z0 "
    "id1 z1 show_frags scroll_x full_hash"
).split()


def export(dest, views, hz):
    with dest.open("w", newline="") as handle:
        w = csv.DictWriter(handle, fieldnames=COLUMNS, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in views:
            row = dict(r, seconds=f"{r['frame'] / hz:.5f}")
            # An unused sprite slot can still contain the previous object's height.
            for i in (0, 1):
                if row["id" + str(i)] == 255:
                    row["z" + str(i)] = ""
            w.writerow(row)


BG, CARD, TEXT, MUTED = "#0b1014", "#151e24", "#f4f3ed", "#b4c3ce"
GRID, EYE, FLOOR, PASS = "#33434d", "#77e6da", "#ffb849", "#ff8c74"


def chart(views, stats, dest):
    # The starting points below refer to the cold-boot NTSC demonstration.
    frames = {v["frame"]: v for v in views}
    steps = [frames[f] for f in stats["stairs"]["ascent_frames"]]
    back = [frames[f] for f in stats["stairs"]["descent_frames"]]
    assert [v["show_eye"] for v in steps] == [v["show_eye"] for v in back[::-1]]
    door = [v for v in views if 3082 <= v["frame"] <= 3155]
    a, b = stats["movers"]["lift"]["stationary"]
    lift = [v for v in views if a <= v["frame"] <= b]
    for rows in (door, lift):
        for col in ("show_x", "show_y", "show_yaw", "show_pitch"):
            assert len({r[col] for r in rows}) == 1
    assert all(r["show_eye"] == r["show_feet"] + 40 for r in steps + back + lift)
    assert all(r["show_feet"] == r["lift"] for r in lift)
    assert [*dict.fromkeys(v["door_1"] for v in door)] == list(range(0, 73, 8))
    assert [*dict.fromkeys(v["lift"] for v in lift)] == list(range(-48, 105, 8))
    s = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1500" height="498" viewBox="0 0 1500 498" role="img" aria-labelledby="title desc">',
        '<title id="title">Hangar heights measured on displayed NES pages</title>',
        '<desc id="desc">Seven steps raise the eye from 32 to 144. The first door opens from 0 to 72 and permits passage at 56. The lift raises the eye from -8 to 144 without a turn or tilt.</desc>',
        f'<rect width="1500" height="498" fill="{BG}"/>',
        '<g font-family="Liberation Sans, Arial, sans-serif">',
    ]

    def text(x, y, label, size=21, color=TEXT, bold=False, anchor="start"):
        weight = 700 if bold else 400
        s.append(
            f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(label))}</text>'
        )

    def line(x, y, x2, y2, color=GRID, width=1, dash=""):
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        s.append(
            f'<path d="M{x:.1f} {y:.1f}L{x2:.1f} {y2:.1f}" stroke="{color}" stroke-width="{width}"{extra}/>'
        )

    text(32, 46, "E1M1   /   Height in map units", 31, TEXT, True)
    for x, label, color in [
        (791, "Camera", EYE),
        (977, "Floor or door", FLOOR),
        (1224, "Minimum opening", PASS),
    ]:
        line(x, 36, x + 38, 36, color, 4, "8 5" if color == PASS else "")
        text(x + 51, 43, label, 22, color, True)

    def panel(x, title, subtitle, low, high, ticks, rows, keys, left, right, ordinal=False):
        s.append(f'<rect x="{x}" y="77" width="474" height="399" rx="10" fill="{CARD}"/>')
        text(x + 25, 123, title, 33, TEXT, True)
        text(x + 25, 157, subtitle, 21, MUTED)
        lft, rgt = x + 71, x + 443
        y = lambda z: 395 - 197 * (z - low) / (high - low)
        for z in ticks:
            line(lft, y(z), rgt, y(z))
            text(lft - 14, y(z) + 7, str(z).replace("-", "−"), 20, MUTED, False, "end")
        text(lft, 445, left, 20, MUTED)
        text(rgt, 445, right, 20, MUTED, False, "end")
        if rows == door:
            line(lft, y(56), rgt, y(56), PASS, 3, "8 5")
            text(lft + 6, y(56) - 11, "56 to pass", 21, PASS, True)
        for key, color in keys:
            minf, maxf = rows[0]["frame"], rows[-1]["frame"]
            pts = []
            for i, r in enumerate(rows):
                t = i / (len(rows) - 1) if ordinal else (r["frame"] - minf) / (maxf - minf)
                pts.append((lft + t * (rgt - lft), y(r[key])))
            path = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
            for u, v in pts[1:]:
                path += f"H{u:.1f}V{v:.1f}"
            s.append(
                f'<path d="{path}" fill="none" stroke="{color}" stroke-width="4" stroke-linejoin="round"/>'
            )
            for u, v in pts if ordinal else [pts[0], pts[-1]]:
                s.append(
                    f'<circle cx="{u:.1f}" cy="{v:.1f}" r="4.5" fill="{color}" stroke="{CARD}" stroke-width="1.5"/>'
                )

    cam = [("show_feet", FLOOR), ("show_eye", EYE)]
    panel(
        22,
        "Seven steps",
        "The eye rises 112 units in seven steps",
        -8,
        144,
        [-8, 32, 72, 104, 144],
        steps,
        cam,
        "Lower floor",
        "Upper landing",
        True,
    )
    panel(
        513,
        "Rising door",
        "The player waits at the first door",
        0,
        72,
        [0, 24, 48, 72],
        door,
        [("door_1", FLOOR)],
        "Use door",
        f"{(door[-1]['frame']-door[0]['frame'])/stats['fps']:.2f} s",
    )
    panel(
        1004,
        "Lift ride",
        "Fixed X, Y, heading and tilt",
        -48,
        144,
        [-48, -8, 48, 104, 144],
        lift,
        cam,
        "Bottom",
        f"{(b-a)/stats['fps']:.2f} s",
    )
    s.append("</g></svg>")
    dest.write_text("\n".join(s) + "\n", encoding="utf-8")


if __name__ == "__main__":
    p = ArgumentParser()
    p.add_argument("capture", type=Path)
    p.add_argument("csv", type=Path)
    p.add_argument("svg", type=Path)
    args = p.parse_args()
    stats = json.loads((args.capture / "capture.json").read_text())
    assert (
        sha256((args.capture / "trace.csv").read_bytes()).hexdigest()
        == stats["sha256"]["trace.csv"]
    )
    v = published(rows_for(args.capture))
    assert stats["completed_views"] == len(v)
    export(args.csv, v, stats["fps"])
    chart(v, stats, args.svg)
