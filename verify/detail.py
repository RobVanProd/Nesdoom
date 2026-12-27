"""Controller-only, cold-boot validation of the 32-ray cartridge."""

from array import array
import csv
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from showcase import play as showcase

STATE = "mode x y yaw hp ammo frags doors shots blocks paused".split()


def replay(build, core, name, buttons, record_audio=False):
    pad = build / (name + ".pad")
    pad.write_bytes(bytes(buttons))
    trace = pad.with_suffix(".csv")
    command = [core, (build / "Nesdoom.nes").resolve(), pad, trace, "no"]
    if record_audio:
        command.append(pad.with_suffix(".s16"))
    process = subprocess.run(command, check=True, stderr=subprocess.PIPE, text=True)
    with trace.open() as f:
        rows = [
            {k: v if k.endswith("hash") else int(v) for k, v in row.items()}
            for row in csv.DictReader(f)
        ]
    assert len(rows) == len(buttons)
    ident = next(line for line in process.stderr.splitlines() if line.startswith("core="))
    return rows, ident.split(" audio=")[0][5:]


def routes(build, lab):
    # Start is a single sample. No input depends on reading the emulated RAM.
    if lab:
        start = [0] * 60 + [16] + [0] * 45
        return {
            "clear": start
            + [1] * 256
            + [0] * 30
            + [136] * 190
            + [8] * 260
            + [72] * 2
            + [8] * 66
            + [0] * 8
            + [64] * 2
            + [0] * 60,
            "sweeps": start + ([1] * 256 + [8] * 60) * 7 + [0] * 60,
        }
    result = {}
    for name, flag in [("tour", "--tour"), ("stress", "--spin")]:
        pad = build / (name + ".pad")
        subprocess.run(
            [sys.executable, Path(__file__).with_name("route.py"), build / "map.txt", pad, flag],
            check=True,
        )
        result[name] = list(pad.read_bytes())
    combat = showcase(True)
    # Freeze in front of a live guard. Attack, use, move and turn during
    # the pause. Verify that health, position and ammo do not change.
    pause = list(combat[:480]) + [16] + [0] * 12 + [201] * 240 + [0] * 20 + [16] + [0] * 100
    result.update(
        showcase=combat,
        pause=pause,
        neutral=[0] * 90 + [16] + [0] * 220,
        wall=[0] * 90 + [16] + [4] * 180 + [0] * 40,
        restart=[0] * 90
        + [16]
        + [0] * 14
        + [8] * 90
        + [2] * 64
        + [8] * 138
        + [0] * 2350
        + [16]
        + [0] * 50,
        reset=[0] * 90 + [16] + [8] * 32 + [255] + [0] * 90,
        sound=[0] * 90
        + [16]
        + [0] * 30
        + ([128] + [0] * 60 + [32] + [0] * 10) * 2
        + [128]
        + [0] * 80,
    )
    return result


def check_sound(pcm, rows):
    samples = array("h")
    samples.frombytes(pcm.read_bytes())
    assert len(samples) > len(rows) * 100, "no stereo audio"
    peaks = []
    for r in rows:
        if r["pad"] == 128:
            i = r["frame"]
            peaks.append(
                max(
                    map(
                        abs,
                        samples[
                            i * len(samples) // len(rows) : (i + 20) * len(samples) // len(rows)
                        ],
                    )
                )
            )
    # Some cores have a quiet, decaying DC offset after the first shot.
    assert len(peaks) == 3 and min(peaks[0], peaks[2]) > 1000 and peaks[1] < 100, peaks
    return peaks


def check(rows, name):
    start = next(i for i, r in enumerate(rows[8:], 8) if r["mode"] == 1)
    # The only forced blank between title and game should be uniformly
    # black. RGB black in FCEUmm's default limited-range palette is 16.
    assert rows[start]["full_hash"] in ("96d63225ea926325", "3eb6196b2b826325"), rows[start]
    end = next((i for i in range(start, len(rows)) if rows[i]["pad"] == 255), len(rows))
    play = rows[start + 1 : end]
    assert len(play) > 10
    pairs = 0
    for i, r in enumerate(play):
        # The video callback sees the image from before the next vblank.
        # At this point 2 means the tail is done and the NMI part is pending.
        assert not (r["late"] or r["missed"]) and r["busy"] == 2, (name, r)
        assert r["rays"] == (0 if r["paused"] else 17 if i % 2 == 0 else 32), (name, r)
        assert r["sim"] == 1 + i // 2 and r["pub"] == i // 2, (name, r)
        assert r["front"] == 0xA0 + (r["pub"] & 1), (name, r)
        assert r["peak_oam"] <= 8 and r["line222"] == 0, (name, r)
        if i:
            assert r["nmi"] == play[i - 1]["nmi"] + 1, (name, r)
        if i % 2:
            # A partial transfer, marker flicker or sprite loss can change a
            # picture even if all CPU-side publication counters are correct.
            assert r["full_hash"] == play[i - 1]["full_hash"], ("unstable picture", name, r)
            pairs += 1
    final = {k: rows[-1][k] for k in STATE}
    if name in ("tour", "stress", "clear"):
        assert final["mode"] == 2 and final["frags"] and final["hp"] < 99, final
        assert final["doors"] == {"tour": 14, "stress": 13, "clear": 1}[name], final
        if name == "clear":
            assert final["blocks"], final
        else:
            assert any(r["zone"] & 64 for r in play) and any(r["zone"] & 32 for r in play)
    elif name == "showcase":
        assert final["mode"] == 2 and final["frags"] == final["shots"] == 12
        assert final["doors"] == 15 and final["hp"] == 67 and not final["blocks"]
        assert sum(r["reticle"] == 29 and r["rays"] == 32 for r in play) == 12 * 4
        # OAM has been built at the end of each second half.
        assert {r["map_doors"] for r in play[1::2] if r["paused"]} == {4, 1}
    elif name == "pause":
        frozen = [r for r in play if r["paused"]]
        assert len(frozen) >= 270 and len({r["full_hash"] for r in frozen[4:]}) == 1
        assert all(r["map_doors"] == 4 for r in frozen[4:])
        for k in STATE:
            assert len({r[k] for r in frozen}) == 1, (k, frozen[0], frozen[-1])
        assert final["mode"] == 1 and not final["paused"] and final["hp"] < frozen[-1]["hp"]
    elif name == "sweeps":
        assert final["mode"] == 1 and final["yaw"] == 0 and final["x"] == 8548, final
    elif name == "wall":
        assert final["y"] > play[0]["y"] and final["blocks"] > 0
        assert len({r["y"] for r in play[-100:]}) == 1
    elif name == "neutral":
        assert len({r["full_hash"] for r in play[6:]}) == 1
    elif name == "restart":
        assert any(r["mode"] == 3 and r["hp"] == 0 for r in play)
        assert final["mode"] == 1 and final["hp"] == 99 and final["x"] == play[0]["x"]
    elif name == "reset":
        assert final["mode"] == 0 and final["y"] == rows[start]["y"]
        assert rows[-1]["full_hash"] == rows[start - 5]["full_hash"]
    elif name == "sound":
        assert final["shots"] == 3 and final["ammo"] == 37
        assert [r["muted"] for r in play if r["pad"] == 128] == [0, 9, 0]
    # Pixels from each computed camera first appear two refreshes later.
    moving = changed = 0
    for i in range(2, len(play) - 2, 2):
        a, b = play[i - 2], play[i]
        if a["mode"] == b["mode"] == 1 and any(a[k] != b[k] for k in ("x", "y", "yaw")):
            moving += 1
            changed += play[i]["scenery_hash"] != play[i + 2]["scenery_hash"]
    if name in ("tour", "stress", "clear", "sweeps", "showcase"):
        assert changed > 0.8 * moving > 0, (changed, moving)
    return dict(
        refreshes=len(rows),
        stable_pairs=pairs,
        missed=0,
        late=0,
        peak_sprites_per_line=max(r["peak_oam"] for r in play),
        moving_views=moving,
        changing_scenery=changed,
        final=final,
    )


def main(build, cores):
    data = (build / "Nesdoom.nes").read_bytes()
    pal = build.name == "pal"
    extra = bytes((8, 0, 0, 0, 0, 1, 0, 0, 1)) if pal else bytes(9)
    assert len(data) == 40976 and data[:16] == b"NES\x1a\x02\x01\x01" + extra
    if not cores:
        raise SystemExit("Pass at least one headless frontend")
    tests = routes(build, build.name == "lab")
    results = {
        "region": "PAL" if pal else "NTSC",
        "rom_sha256": sha256(data).hexdigest(),
        "input_sha256": {k: sha256(bytes(v)).hexdigest() for k, v in tests.items()},
        "cores": {},
    }
    expected = {}
    for i, core in enumerate(cores):
        for name, inputs in tests.items():
            stem = f"{name}-{i}"
            rows, label = replay(build, core, stem, inputs, name == "sound")
            report = results["cores"].setdefault(label, {})
            report[name] = check(rows, name)
            # Cores resume one refresh apart after power-on and console reset.
            # Compare every gameplay refresh and every initialized title refresh.
            ignore = 8
            states = []
            for r in rows:
                if r["pad"] == 255:
                    ignore = r["frame"] + 8
                if r["frame"] >= ignore:
                    states.append(tuple(r[k] for k in STATE))
            assert expected.setdefault(name, states) == states, (name, label, "game states differ")
            if name == "sound":
                report[name]["audio_peaks"] = check_sound(build / (stem + ".s16"), rows)
            if i == 0 and name in ("tour", "clear", "showcase"):
                second, _ = replay(build, core, "repeat", inputs)
                assert rows == second, "cold boots differ"
                report[name]["cold_boot_identical"] = True
            print(label, name, report[name]["stable_pairs"], "stable pairs", flush=True)
    (build / "result.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]), [Path(c).resolve() for c in sys.argv[2:]])
