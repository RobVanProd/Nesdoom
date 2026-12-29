"""Read the sprite and flat-tile layout for a pair of displayed pictures."""

import base64
import numpy as np
from PIL import Image


def flat_locations(yx):
    solid = (bytes(8), bytes([255]) * 8)
    return sorted(i for i, v in yx.items() if v[:8] in solid and v[8:] in solid)


def pair(here, report, sprites, rgb):
    assert len(sprites[223]) == 37 and len(sprites[224]) == 19
    assert sprites[223][:14] == sprites[224][:14]
    assert [r[0] + 1 for r in sprites[224][:14]] == [136] * 4 + [152] * 5 + [168] * 5
    assert {(r[3], r[0] + 1) for r in sprites[223][15:35]} == {
        (x, y) for x in range(108, 141, 8) for y in range(63, 112, 16)
    }
    assert np.array_equal(rgb[223, 127:184], rgb[224, 127:184])

    def on_line(f, y):
        return {tuple(r) for r in sprites[f] if r[0] < y <= r[0] + 16}

    assert len(on_line(223, 92)) == 7 and len(on_line(224, 92)) == 4
    assert len(on_line(223, 92) | on_line(224, 92)) == 10
    shot = here / "other.png"
    Image.fromarray(rgb[223]).save(shot)
    report["other"] = "data:image/png;base64," + base64.b64encode(
        shot.read_bytes()
    ).decode("ascii")
    report["objects"] = {
        k: [[r[3], r[0] + 1] for r in rows] for k, rows in sprites.items()
    }
