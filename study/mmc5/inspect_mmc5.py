"""Collect three samples, without changing the cartridge or its RAM."""

from pathlib import Path
import hashlib, json, base64
import numpy as np
from PIL import Image
import subprocess, sys
from pages import measured
from layers import pair as compare_layers, flat_locations

here = Path(__file__).resolve().parent
current = "230d824da95b096621620f52b34629c8bc6b4d3c95c183c8931bc283f3cbc805"
earlier = "8a579633c861f307a85f43540bbdd998d10ccf80ae7993b9114f535c5bf4965a"
results = {}
samples = {}


def run(rom, k, n, label, sha):
    data = Path(rom).read_bytes()
    assert (
        hashlib.sha256(data).hexdigest() == sha
    ), "Reproduction requires the corresponding preview revision."
    assert data[:12] == bytes.fromhex("4e45531a4080500800000700")
    chrrom = data[1048592:]
    assert len(chrrom) == 1 << 20
    buttons = (
        [0] * 135
        + [8 if k == "up" else 16] * 6
        + [0] * 154
        + [1] * 75
        + [0] * 10
        + [130] * 91
        + [8] * 94
        + [0] * 26
    )
    (here / (k + ".pad")).write_bytes(bytes(buttons))
    out = here / (k + ".trace")
    if "--read" not in sys.argv:
        with out.open("w") as tr:
            subprocess.run(
                [
                    here / "trace",
                    Path(rom).resolve(),
                    k + ".pad",
                    k + ".csv",
                    k + ".rgb",
                ],
                cwd=here,
                stderr=tr,
                check=True,
            )
    frame = -1
    regs = [0, 0]
    reads = 0
    active = 0
    seen = {}
    sprites = {}
    status = {}
    high = set()
    yx = {}
    for line in out.open():
        r = line.split()
        if not r:
            continue
        if r[0] == "FRAME":
            frame = int(r[1])
        if r[0].isdigit():
            address, value = int(r[1], 16), int(r[2], 16)
            if address in (0x5205, 0x5206):
                regs[address - 0x5205] = value
            if address == 0x5104:
                active = value
        if r[0] == "R" and 200 <= frame < 560:
            addr, val = int(r[1], 16), int(r[2])
            assert ((regs[0] * regs[1]) >> (8 * (addr - 0x5205))) & 255 == val
            reads += 1
        if r[0] == "O" and k == "demo" and frame in (223, 224):
            assert frame not in sprites
            odm = bytes.fromhex(r[1])
            assert len(odm) == 256
            sprites[frame] = [
                list(odm[j : j + 4]) for j in range(0, 256, 4) if odm[j] < 239
            ]
        if r[0] == "T" and frame == n:
            y, i, t, a, b = map(int, r[1:])
            if i // 32 == y // 8 and 0 < i % 32 < 31 and 23 <= i // 32 < 27:
                v = (((a & 63) + b) * 256 + t) * 16
                status[i] = chrrom[v : v + 16]
            if i // 32 == y // 8 and 0 < i % 32 < 31 and 0 < i // 32 < 23:
                assert active == 1 and y % 8 == 4
                high.add(b)
                pair = [((a & 63) + b) * 256 + t, a >> 6]
                if i in seen:
                    assert seen[i] == pair
                seen[i] = pair
                yx[i] = chrrom[pair[0] * 16 : pair[0] * 16 + 16]
    assert len(seen) == 660 and frame == 590 and len(high) == 1
    used = {a for a, b in seen.values()}
    patterns = set(yx.values())
    assert all(len(p) == 16 for p in patterns)
    mult = [
        i
        for i in seen
        if i % 64 in range(2, 30, 2)
        and i // 32 < 22
        and len({seen[i + j][1] for j in (0, 1, 32, 33)}) > 1
    ]
    positions = [seen[i] for i in sorted(seen)]
    rgb = np.memmap(here / (k + ".rgb"), dtype=np.uint8, mode="r").reshape(
        591, 240, 256, 3
    )
    samples[k] = (rgb[n].copy(), yx)
    flat = flat_locations(yx)
    assert len(status) == 120
    if k == "demo":
        print("flat positions", len(flat), "HUD patterns", len(set(status.values())))
        assert (len(flat), len(set(status.values()))) == (441, 103)
        compare_layers(here, results, sprites, rgb)
    png = here / (k + ".png")
    Image.fromarray(rgb[n]).save(png)
    v = dict(
        n=n,
        label=label,
        flat=flat,
        status=len(set(status.values())),
        addresses=len(used),
        unique=len(patterns),
        banks=len({a // 256 for a in used}),
        mixed=mult,
        product_bytes=reads,
    )
    print(k, v | {"mixed": len(mult)})
    results[k] = v | dict(
        positions=positions,
        image="data:image/png;base64,"
        + base64.b64encode(png.read_bytes()).decode("ascii"),
    )
    if "--read" not in sys.argv:
        (here / (k + ".rgb")).unlink()


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit("Usage: python inspect_mmc5.py current.nes earlier.nes")
    run(sys.argv[1], "up", 386, "Light Lab", current)
    run(sys.argv[1], "demo", 224, "First hall", current)
    run(sys.argv[2], "before", 224, "Earlier release", earlier)
    a, u = samples["demo"]
    b, v = samples["before"]
    d = (a[8:184, 8:248] != b[8:184, 8:248]).any(axis=2)
    print(
        "different RGB pixels",
        int(d.sum()),
        d.size,
        "different pattern contents",
        sum(v[i] != u[i] for i in v),
    )
    timing = {k: measured(k) for k in ("demo", "before", "up")}
    (here / "pages.json").write_text(json.dumps(timing, indent=2) + "\n")
    results["cadence"] = timing
    summary = dict(
        sha256=dict(current=current, earlier=earlier),
        first_hall_difference=dict(changed=int(d.sum()), total=int(d.size)),
        world_cells=660,
        status_cells=120,
        palette_groups=140,
        sprite_comparison=dict(
            refreshes=[223, 224],
            scanline=92,
            sprites=[7, 4],
            combined_entries=10,
            common_gun_entries=14,
        ),
        samples={},
    )
    for key in ("demo", "before", "up"):
        row = results[key]
        summary["samples"][key] = dict(
            refresh=row["n"],
            solid_cells=len(row["flat"]),
            distinct_status_patterns=row["status"],
            pattern_addresses=row["addresses"],
            distinct_world_patterns=row["unique"],
            banks_4k=row["banks"],
            mixed_palette_groups=len(row["mixed"]),
            product_bytes_read_refreshes_200_through_559=row["product_bytes"],
        )
    (here / "graphics.json").write_text(json.dumps(summary, indent=2) + "\n")
    html = (
        (here / "view.in.html")
        .read_text()
        .replace("__FRAMES__", json.dumps(results, separators=(",", ":")))
    )
    (here / "Inside-the-Light.html").write_text(html)
