"""Generate and test the optional controller-free hardware diagnostic."""

from argparse import ArgumentParser
from itertools import groupby
from pathlib import Path
import sys

from showcase import play
from sector_route import run as sector_route


def script(out):
    return sector_route().keys if out.name.startswith("sectors-test") else play(True)


def generate(out):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    from font import glyph

    groups = []
    # Align with the first NMI on the reference core.
    sectors = out.name.startswith("sectors-test")
    for key, g in groupby(script(out)[4 if sectors else 3 :]):
        count = len(list(g))
        while count:
            groups.extend([min(count, 255), key])
            count -= min(count, 255)
    assert sectors or len(groups) < 256
    tiles = (out / "tiles.chr").read_bytes()
    assert tiles[:16] == bytes(16)
    ink = next(
        i
        for i in range(256)
        if all(
            a | b == 255
            for a, b in zip(tiles[i * 16 : i * 16 + 8], tiles[i * 16 + 8 : i * 16 + 16])
        )
    )
    text = []
    for word in ["PASS", "FAIL"]:
        for row in range(7):
            bits = "0000" + "".join(glyph[c][row] + "0" for c in word) + "0000"
            assert len(bits) == 32
            text.extend(int(bits, 2).to_bytes(4, "big"))
    expected = dict(
        mode=2,
        px=59,
        fx=132,
        py=42,
        fy=196,
        yaw=64,
        hp=67,
        ammo=28,
        frags=12,
        doors=15,
        shots=12,
        blocks=0,
        paused=0,
        pubtick=2415 % 256,
        pub_hi=2415 // 256,
        games=1,
    )
    if sectors:
        # Variable frame cost changes page counts. The independent
        # displayed-state checks are in src/portals/sector-test.inc.
        expected = dict(
            mode=2,
            px=116,
            fx=204,
            py=85,
            fy=12,
            yaw=128,
            ammo=21,
            frags=19,
            doors=15,
            shots=19,
            blocks=0,
            paused=0,
            games=1,
        )
    with (out / "test.inc").open("w") as f:
        f.write(f"TEST_INK={ink}\ntestCount={len(expected)}\n")
        for label, items in [
            ("testAddr", expected),
            ("testValues", expected.values()),
            ("testPad", groups + [0]),
            ("testText", text),
        ]:
            f.write(label + ":\n")
            items = list(items)
            for i in range(0, len(items), 16):
                f.write(" .byte " + ",".join(map(str, items[i : i + 16])) + "\n")


def read_result(screen, word):
    """Read the actual displayed letters, including all spaces and margins."""
    from PIL import Image
    from font import glyph

    im = Image.frombytes("RGB", (256, 240), screen.read_bytes())
    bg = im.getpixel((0, 0))
    colors = im.getcolors()
    assert colors and len(colors) == 2, colors
    ink = next(c for _, c in colors if c != bg)
    assert (ink[1] > ink[0]) == (word == "PASS"), ink
    for j in range(7):
        bits = "0000" + "".join(glyph[c][j] + "0" for c in word) + "0000"
        for x, b in enumerate(bits):
            assert im.getpixel((8 * x + 4, 8 * (11 + j) + 4)) == (ink if b == "1" else bg)
    return word


def check(out, cores):
    import csv
    from hashlib import sha256
    import json
    import subprocess
    from cartridge import labels, inspect
    from detail import replay

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    if not cores:
        raise SystemExit("Pass at least one headless frontend")
    sectors = out.name.startswith("sectors-test")
    if sectors:
        base = out.parent / out.name.replace("-test", "")
    else:
        base = out.parent / ("pal" if out.name.endswith("-pal") else "detail")
    game = base / "Nesdoom.nes"
    rom = out / "Nesdoom.nes"
    report = inspect(rom)
    report.update(playable_sha256=sha256(game.read_bytes()).hexdigest(), cores={})
    # Verify that the same code runs in the real game, except for the
    # controller hook. Tables and the graphics chip must match too.
    a, b = game.read_bytes(), rom.read_bytes()
    offsets = labels(out / "game.lbl")

    def pos(name):
        if sectors:
            return 16 + 0x7C000 + offsets[name] - 0xC000
        return 16 + offsets[name] - 0x8000

    diff = [i for i in range(pos("testInput")) if a[i] != b[i]]
    assert diff == [diff[0], diff[0] + 1] and a[diff[0] - 1] == 0x20
    if sectors:
        assert a[pos("boot") :] == b[pos("boot") :]
        assert all(x == 255 for x in a[pos("testInput") : pos("boot")])
        assert b[diff[0] : diff[0] + 2] == offsets["testInput"].to_bytes(2, "little")
        assert a[diff[0] : diff[0] + 2] == offsets["joy"].to_bytes(2, "little")
    else:
        assert a[pos("world") : pos("testAddr")] == b[pos("world") : pos("testAddr")]
        assert a[32778:] == b[32778:]
    # Negative control. In a throwaway test copy terminate the embedded
    # controller stream immediately. The initial position must fail.
    broken = out / "negative.nes"
    bad = bytearray(b)
    bad[pos("testPad")] = 0
    broken.write_bytes(bad)
    for i, c in enumerate(cores):
        c = c.resolve()
        trace = out / f"tv-{i}.csv"
        screen = out / f"result-{i}.rgb"

        def run(cart, count, word):
            pad = trace.with_suffix(".pad")
            pad.write_bytes(bytes(count))
            subprocess.run(
                [c, cart.resolve(), pad, trace, "last:" + str(screen)],
                check=True,
                stderr=subprocess.PIPE,
            )
            return read_result(screen, word)

        negative = run(broken, 20, "FAIL")
        positive = run(rom, len(script(out)) + 16, "PASS")
        ref, identity = replay(base, c, "diagnostic-ref-" + str(i), script(out))
        with trace.open() as f:
            rows = list(csv.DictReader(f))
        start = next(k for k, r in enumerate(rows) if r["mode"] == "1")
        index = next(k for k, r in enumerate(ref) if r["mode"] == 1)
        if sectors:
            # The extra NMI work changes precisely which render is
            # displayed on a given refresh. Compare the route outcome.
            fields = (
                "mode x y yaw ammo doors shots frags blocks games late missed fault bad".split()
            )
            for key in fields:
                assert int(rows[-1][key]) == ref[-1][key], (identity, key)
            report["cores"][identity] = dict(
                result=positive,
                negative_control=negative,
                matching_exit={k: ref[-1][k] for k in fields},
            )
            print(identity, report["cores"][identity], flush=True)
            continue
        # Cores start their first NMI one sample apart. Match every
        # resulting image and state from Start to the end of the script.
        for k, r in enumerate(ref[index:]):
            t = rows[start + k]
            for field, value in r.items():
                if field not in ("frame", "pad", "nmi", "ram_hash"):
                    assert str(value) == t[field], (identity, k, field, value, t[field])
        report["cores"][identity] = dict(
            result=positive, negative_control=negative, matched_gameplay_refreshes=len(ref) - index
        )
        print(identity, report["cores"][identity], flush=True)
    broken.unlink()
    (out / "testcart.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("build", type=Path)
    p.add_argument("--generate", action="store_true")
    p.add_argument("frontend", nargs="*", type=Path)
    a = p.parse_args()
    if a.generate:
        generate(a.build)
    else:
        check(a.build, a.frontend)
