"""Test the MMC3 build using a new power-on and only port 1 for each route."""

from array import array
from collections import Counter
from hashlib import sha256
from pathlib import Path
from itertools import groupby
import json
import sys

from cartridge import inspect, labels
from detail import replay
from sector_route import A, B, SELECT, START, UP, DOWN, LEFT, RIGHT, Run, run


def routes():
    demo = run()

    def until(label):
        event = next(t for t, *_, name in demo.events if name == label)
        return demo.keys[: event + 1]

    # Drop off the side of the third tread, turn, try climbing a
    # 48-unit vertical riser, then back away.
    r = Run()
    r.walk(228, 148)
    r.walk(126, 148)
    r.wait()
    r.turn(192)
    r.hold(23, SELECT | DOWN)
    r.hold(15, SELECT)
    r.hold(3, A | SELECT)
    r.wait(26)
    r.walk(126, 130)
    r.wait(45)
    r.turn(64)
    r.wait(65)
    r.hold(72, UP)
    r.wait(40)
    r.hold(27, DOWN)
    r.wait()
    drop = r.keys

    # Let a live guard attack until death, then start the game again.
    r = Run()
    r.walk(228, 148)
    r.walk(126, 148)
    r.turn(192)
    r.hold(2530, SELECT | DOWN)
    r.wait(12)
    r.hold(1, START)
    r.wait(96)
    restart = r.keys

    # Stay near the most expensive staircase geometry and rotate both
    # ways with the horizon at its limits. Enemy attacks remain enabled.
    r = Run()
    r.walk(228, 148)
    r.walk(141, 148)
    for direction, look in [(LEFT, DOWN), (RIGHT, UP)]:
        r.hold(44, SELECT | look)
        r.hold(256, SELECT | direction)
        r.hold(256, SELECT | direction | B)
        r.wait(48)
    rotate = r.keys

    # Rest against the first door. Try again while the slab is still
    # moving. Cross only when there are at least 56 units to stand in.
    door = (
        until("use") + bytes([UP]) * 45 + bytes(18) + bytes([B]) * 2 + bytes([UP]) * 70 + bytes(25)
    )

    # Ride the lift, stay facing west and try to walk off under a ceiling
    # level with the top of the platform. Then return onto the deck.
    head = (
        until("raised") + bytes(30) + bytes([UP]) * 60 + bytes(30) + bytes([DOWN]) * 8 + bytes(32)
    )
    # Pause with the lift partway up. Movement, attack and use must
    # leave both the player and moving geometry untouched in the map.
    pause = until("aboard") + bytes([SELECT]) * 37 + bytes([START]) + bytes(18)
    pause += bytes([B | A | RIGHT | UP]) * 180 + bytes(25) + bytes([START]) + bytes(115)
    # Test both transitions through all three sound modes.
    audio = Run()
    for i in range(4):
        if i:
            audio.hold(2, SELECT)
        audio.wait(82)
        audio.hold(1, A)
        audio.wait(90)
    reset = Run().keys + bytes([B | UP]) * 37 + bytes([255]) + bytes(92)
    again = demo.keys + bytes([START]) + bytes(120)
    return dict(
        demo=demo.keys,
        sweep=run(True).keys,
        drop=drop,
        clearance=door,
        headroom=head,
        pause=pause,
        restart=restart,
        rotate=rotate,
        sound=audio.keys,
        reset=reset,
        again=again,
    )


def values(rows, key):
    return [v for v, g in groupby(r[key] for r in rows)]


def visible_enemy(r, z):
    return any(r["id" + j] < 29 and r["z" + j] == z for j in "01")


def published(rows):
    return [r for i, r in enumerate(rows) if i and r["pub"] and r["pub"] != rows[i - 1]["pub"]]


def info(r, labels):
    return {k: r[k] for k in labels.split()}


def sum_deltas(rows, key):
    return sum((r[key] - p[key]) & 255 for p, r in zip(rows, rows[1:]))


def stairs(views, pixels=True):
    # Require a settled eye on every tread, not merely a camera transition
    # passing through a number. The side detour to the armor is higher.
    ids = [24, 42, 43, 25, 26, 27, 36, 35]
    target = list(range(-8, 105, 16))

    def grounded(sid, z):
        return [
            r
            for r in views
            if r["show_sector"] == sid and r["show_feet"] == z and r["show_eye"] == z + 40
        ]

    up = [grounded(s, z)[0]["frame"] for s, z in zip(ids, target)]
    down = [grounded(s, z)[-1]["frame"] for s, z in reversed(list(zip(ids, target)))]
    order = up + down
    assert order == sorted(set(order)), order
    top = grounded(35, 104)
    look = [r for r in top if r["show_pitch"] == -10 and r["show_yaw"] == 0]
    assert look and look[-1]["frame"] - look[0]["frame"] >= 38
    assert not pixels or len({r["view_hash"] for r in top}) >= 6
    result = dict(
        floor_units=target,
        camera_units=[z + 40 for z in target],
        ascent_frames=up,
        descent_frames=down,
        look_down=[look[0]["frame"], look[-1]["frame"]],
    )
    for name, s, feet, enemy in [("below", 25, 40, -8), ("above", 27, 72, 104)]:
        shots = [r for r in grounded(s, feet) if visible_enemy(r, enemy)]
        assert len(shots) >= 3, (name, len(shots))
        ids = {r["id" + j] for r in shots for j in "01" if r["id" + j] < 29 and r["z" + j] == enemy}
        assert len(ids) == 2, ids
        result[name] = dict(
            enemy_floor=enemy,
            player_floor=feet,
            enemy_ids=sorted(ids),
            first_visible=shots[0]["frame"],
            views=len(shots),
        )
    return result


def moving_geometry(views, demo, pixels=True):
    report = {}
    for i, z in enumerate((0, -24, -24, -24), 1):
        key = "door_" + str(i)
        heights = values(views, key)
        assert heights[0] == z and heights[-1] == z + 72
        assert sorted(set(heights)) == heights and len(heights) >= 7, heights
        mid = [r for r in views if z < r[key] < z + 72]
        assert not pixels or len({r["view_hash"] for r in mid}) >= 5
        report[key] = dict(intermediate=[mid[0]["frame"], mid[-1]["frame"]], heights=heights)
    secret = values(views, "secret")
    assert secret[0] == 96 and secret[-1] == -40 and secret == sorted(set(secret), reverse=True)
    report["lowering_wall"] = secret
    stages = values(views, "lift_stage")
    assert stages == [0, 1, 2, 3, 0, 1, 2, 3, 0], stages
    ride = [r for r in views if r["show_sector"] == 70]
    assert ride and all(r["show_feet"] == r["lift"] == r["show_eye"] - 40 for r in ride)
    heights = values(ride, "lift")
    assert heights[0] == -48 and heights[-1] == 104 and heights == sorted(set(heights))
    assert len(heights) >= 16, heights
    # Last low view through first high view, inclusive. See at least
    # 12 pixel changes without moving the player, turning or tilting.
    a = max(i for i, r in enumerate(ride) if r["lift"] == -48)
    b = next(i for i, r in enumerate(ride) if r["lift"] == 104)
    still = ride[a : b + 1]
    assert not pixels or len({r["scenery_hash"] for r in still}) >= 12
    assert all(len(values(still, k)) == 1 for k in ("show_x", "show_y", "show_yaw", "show_pitch"))
    if demo:
        assert still[0]["show_yaw"] == 128 and any(visible_enemy(r, -48) for r in still)
    assert any(
        r["show_sector"] == 62 and r["show_feet"] == 104
        for r in views
        if r["frame"] > still[-1]["frame"]
    )
    report["lift"] = dict(
        cycles=2,
        ride_heights=heights,
        stationary=[still[0]["frame"], still[-1]["frame"]],
        camera=info(still[0], "show_x show_y show_yaw show_pitch"),
        eye_heights=values(still, "show_eye"),
    )
    return report


def check_audio(path, rows):
    samples = array("h")
    samples.frombytes(path.read_bytes())
    if sys.byteorder == "big":
        samples.byteswap()
    assert len(samples) > len(rows) * 100

    def peak(start, end):
        return max(
            map(abs, samples[start * len(samples) // len(rows) : end * len(samples) // len(rows)])
        )

    cues = [r for r in rows if r["pad"] == A]
    assert [(r["only_fx"], r["muted"]) for r in cues] == [(0, 0), (1, 0), (0, 9), (0, 0)]
    before = [peak(r["frame"] - 26, r["frame"] - 5) for r in cues]
    shots = [peak(r["frame"] + 4, r["frame"] + 30) for r in cues]
    assert all(v > 600 for v in (before[0], before[3], shots[0], shots[1], shots[3])), (
        before,
        shots,
    )
    assert max(before[1:3] + [shots[2]]) < 400, (before, shots)
    return dict(before=before, shots=shots, channels=2)


def scroll_check(play):
    """Require one immutable picture per publication plus legal fine-X panning.

    A horizontal pan may lead the next view by one refresh if the CPU
    finished projecting it before the HUD split. On a flip, approach the
    new heading from the opposite side, then settle back to 0. The map
    always uses 0. The first and last groups may be incomplete.
    """

    def settle(x):
        return (1 if x >= 0 else -1) * {8: 5, 7: 3, 5: 2}.get(abs(x), 0)

    pages = [list(g) for _, g in groupby(play, key=lambda r: r["pub"])]
    pans = 0
    for i, page in enumerate(pages):
        first = page[0]
        for k, (a, b) in enumerate(zip(page, page[1:]), 1):
            assert a["aligned_hash"] == b["aligned_hash"], (b["frame"], "torn pan")
            if a["scroll_x"] == b["scroll_x"]:
                assert a["full_hash"] == b["full_hash"], (b["frame"], "changed before flip")
            else:
                pans += 1
            if k < len(page) - 1:
                assert b["scroll_x"] == settle(a["scroll_x"]), (b["frame"], "bad return")
        assert all(abs(r["scroll_x"]) <= 8 for r in page)
        if not i:
            continue
        prev = pages[i - 1][-1]
        assert first["pub"] == prev["pub"] + 1
        d = (first["show_yaw"] - prev["show_yaw"] + 128) % 256 - 128
        if (
            first["show_map"]
            or prev["show_map"]
            or first["show_mode"] != 1
            or prev["show_mode"] != 1
        ):
            d = 0
        sign = 1 if d > 0 else -1
        n = min(7, abs(d))
        entry = -sign * (0, 1, 2, 4, 7, 8, 8, 8)[n]
        lead = sign * (0, 1, 2, 4, 4, 5, 6, 8)[n]
        assert first["scroll_x"] == entry, (first["frame"], entry, first["scroll_x"])
        if len(pages[i - 1]) > 1:
            rest = settle(pages[i - 1][-2]["scroll_x"])
            assert prev["scroll_x"] in (rest, lead), (prev["frame"], d, prev["scroll_x"])
    return pans


def check(name, rows, region, pcm):
    # Core boot RAM can be arbitrary. Use the first completed page
    # following the Start press, and stop before any reset signal.
    last = rows[-1]
    end = next((r["frame"] for r in rows if r["pad"] == 255), len(rows))
    active = [r for r in rows[93:end] if 1 <= r["mode"] <= 3]
    first = next(r["frame"] for r in active if r["pub"] == 1)
    play = rows[first:end]
    views = published(rows[93:end])
    assert views and views[0]["frame"] == first
    for k in ("late", "missed", "fault", "bad", "line218", "line222"):
        assert not any(r[k] for r in play), (k, name)
    assert max(r["maxsteps"] for r in play) < 32
    assert max(r["peak_oam"] for r in play) <= 8
    assert max(r["peak_oam"] for r in play) >= 5
    assert all(r["front"] == 160 + (r["pub"] & 1) for r in play)
    pans = scroll_check(play)
    if name in ("demo", "sweep", "rotate"):
        assert pans > 100
    gaps = [b["frame"] - a["frame"] for a, b in zip(views, views[1:])]
    assert min(gaps) >= 2 and max(gaps) < 32
    rate = 60.0988139 if region == "NTSC" else 50.00698
    avg = rate * len(gaps) / sum(gaps)
    report = dict(
        refreshes=len(rows),
        completed_views=len(views),
        fine_scroll_steps=pans,
        first_view=first,
        view_rate=round(avg, 3),
        gap_histogram=dict(sorted(Counter(gaps).items())),
        pixel_changes=sum(a["full_hash"] != b["full_hash"] for a, b in zip(views, views[1:])),
        sprite_peak=max(r["peak_oam"] for r in play),
        input_backlog=max(r["maxsteps"] for r in play),
        last=info(last, "mode x y yaw hp ammo frags doors shots blocks games items"),
        errors=info(play[-1], "late missed fault bad"),
    )
    if name in ("demo", "sweep"):
        full = name == "sweep"
        assert last["mode"] == last["show_mode"] == 2 and last["games"] == 1
        assert (last["x"], last["y"], last["yaw"]) == (29900, 21772, 128)
        assert last["doors"] == 15 and last["blocks"] == 0 and last["hp"] > 0
        assert last["shots"] == last["frags"] == (29 if full else 19)
        assert last["ammo"] == (31 if full else 21) and last["items"] == (7 if full else 1)
        assert values(views, "show_doors") == [0, 1, 3, 7, 15]
        assert values(views, "show_map") == ([0] if full else [0, 1, 0])
        assert all(r["muted"] == r["only_fx"] == 0 for r in play)
        report["mob_steps"] = sum_deltas(play, "mob_steps")
        report["reused_spans"] = sum_deltas(play, "reuse_count")
        assert report["mob_steps"] and report["reused_spans"]
        report["stairs"] = stairs(views)
        report["movers"] = moving_geometry(views, not full)
        report["map_views"] = sum(r["show_map"] for r in views)
    elif name == "corridor":
        assert last["mode"] == last["show_mode"] == last["games"] == 1
        assert (last["x"], last["y"], last["yaw"]) == (30087, 9302, 86)
        assert last["blocks"] == 0 and last["doors"] == 1
        assert last["shots"] == last["frags"] == 13 and last["ammo"] == 27 and last["hp"] > 0
        assert values(views, "show_doors") == [0, 1]
        assert {16, -24}.issubset(r["show_feet"] for r in views)
        assert any(r["show_feet"] == -24 and visible_enemy(r, 96) for r in views)
        assert pans > 500
    elif name == "drop":
        assert last["blocks"] == 45 and last["frags"] == 1
        assert (last["x"], last["y"], last["feet"], last["eye"]) == (126 * 64, 130 * 64, -8, 32)
        assert max(r["show_feet"] for r in views) == 40
        assert max(r["velocity"] for r in play) >= 4
        assert any(r["show_feet"] == -8 and r["show_y"] == int(143.5 * 64) for r in views)
    elif name == "clearance":
        boundary = 288 * 64
        crossed = next(r for r in views if r["show_x"] >= boundary)
        assert crossed["door_1"] >= 56 and last["blocks"] > 30
        assert max(r["show_x"] for r in views if r["door_1"] < 56) == boundary - 32
        report["clearance_on_entry"] = crossed["door_1"]
    elif name == "headroom":
        assert last["blocks"] == 48 and last["show_sector"] == 70 and last["feet"] == 104
        assert (
            min(r["show_x"] for r in views if r["show_sector"] == 70 and r["lift"] == 104)
            == 536 * 64 + 12
        )
    elif name == "pause":
        frozen = [r for r in views if r["show_map"] and r["show_sector"] == 70]
        assert len(frozen) > 64 and -48 < frozen[0]["lift"] < 104
        for (
            k
        ) in "show_x show_y show_feet show_eye show_yaw show_hp show_ammo show_frags lift full_hash".split():
            assert len(values(frozen, k)) == 1, (name, k)
        assert last["lift"] == 104 and last["show_map"] == 0
        report.update(frozen_height=frozen[0]["lift"], frozen_views=len(frozen))
    elif name in ("restart", "again"):
        assert values(views, "show_mode") == [1, 3 if name == "restart" else 2, 1]
        assert last["games"] == 2 and last["hp"] == 99 and last["ammo"] == 40
        assert last["doors"] == last["frags"] == last["show_feet"] == last["show_pitch"] == 0
        assert (last["x"], last["y"], last["yaw"]) == (228 * 64, 196 * 64, 192)
    elif name == "reset":
        assert last["mode"] == last["games"] == last["pub"] == 0 and last["front"] == 176
    elif name == "rotate":
        assert last["yaw"] == 128 and last["show_pitch"] == 0
        for p in (-10, 10):
            assert len({r["show_yaw"] for r in views if r["show_pitch"] == p}) > 65
    elif name == "sound":
        report["audio"] = check_audio(pcm, rows)
        assert last["shots"] == 4
    else:
        raise ValueError(name)
    return report


def check_actor_bins(build):
    """Compare the coarse reject masks with the ROM's fine bearing calculation.

    A bin covers 32 x 32 sampled positions. For a signed displacement d,
    the possible bin differences are floor((d+u)/32) for local u in [0,31].
    The generator uses trigonometry. Here, use the packed log/atan tables
    and the eight yaw bits that the 6502 actually reads.
    """
    rom = (build / "Nesdoom.nes").read_bytes()[16:]
    syms = labels(build / "game.lbl")

    def fixed(symbol, n):
        base = 62 * 8192 + syms[symbol] - 0xC000
        return rom[base : base + n]

    logs, bit = fixed("actorLog", 96), fixed("bits", 8)
    assert list(bit) == [1 << i for i in range(8)]
    bank = rom[8192:16384]
    required = []
    for bearing in range(256):
        bits = 0
        for yaw in range(256):
            if abs((bearing - yaw + 128) % 256 - 128) < 28:
                bits |= bit[((yaw + 16) & 255) >> 5]
        required.append(bits)
    spread = range(-95, 96)
    bins = {d: {(d + u) // 32 for u in range(32)} for d in spread}
    pairs = 0
    for dx in spread:
        for dy in spread:
            t = bank[0xF00 + logs[abs(dy)] - logs[abs(dx)]]
            if not dx:
                t = 64
            if not dy:
                t = 0
            if dx < 0:
                t = 128 - t
            if dy < 0:
                t = -t
            needed = 255 if max(abs(dx), abs(dy)) < 4 else required[t % 256]
            for x in bins[dx]:
                for y in bins[dy]:
                    actual = bank[0x1100 + 18 * y + x]
                    assert actual & needed == needed, (dx, dy, x, y, t, actual, needed)
                    pairs += 1
    return dict(displacements=len(spread) ** 2, headings=256, bin_pairs=pairs)


def main(build, cores):
    if not cores:
        raise SystemExit("Specify at least one headless frontend with FRONTEND=...")
    report = inspect(build / "Nesdoom.nes")
    report["actor_bins"] = check_actor_bins(build)
    scripts = routes()
    report["input_sha256"] = {k: sha256(v).hexdigest() for k, v in scripts.items()}
    report["cores"] = {}
    for i, c in enumerate(cores):
        for name, buttons in scripts.items():
            stem = f"{name}-{i}"
            rows, core = replay(build, c.resolve(), stem, buttons, name == "sound")
            result = check(name, rows, report["region"], build / (stem + ".s16"))
            report["cores"].setdefault(core, {})[name] = result
            print(
                report["region"],
                core,
                name,
                result["completed_views"],
                result["view_rate"],
                flush=True,
            )
    (build / "result.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]), list(map(Path, sys.argv[2:])))
