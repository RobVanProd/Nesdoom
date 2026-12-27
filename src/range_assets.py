"""Original test chamber and pattern art for hardware tests without game data."""


def arena():
    # Same ROM allocation as the production grid. Long sight lines stress DDA.
    grid = bytearray([128]) * (47 * 128)
    for y in range(47):
        for x in range(75):
            wall = 128 + ((x // 5 + y // 5) % 3)
            if 1 <= x <= 72 and 2 <= y <= 44:
                wall = 0
                if x in (10, 11, 18, 19, 28, 29) and abs(y - 23) in (3, 4):
                    wall = 128 + (x // 8) % 3
                if x == 35:
                    wall = 192 if y == 23 else 130
            grid[y * 128 + x] = wall
    enemies = [
        (x, 128, y, 128)
        for x, y in (
            (10, 23),
            (12, 21),
            (13, 25),
            (16, 22),
            (18, 24),
            (21, 23),
            (22, 19),
            (23, 27),
            (24, 22),
            (25, 24),
            (26, 23),
            (27, 21),
        )
    ]
    return 75, 47, grid, enemies


def sprite(name, w, h):
    from PIL import Image

    t = Image.new("L", (w, h))
    for y in range(h):
        for x in range(w):
            u = abs(2 * x - w + 1)
            v = abs(2 * y - h + 1)
            if name.startswith("PISG"):
                if u > 10 + y // 3 or y < (name == "PISGB0") * 4:
                    continue
                if y < 5 or y in (12, 13):
                    c = 3 if u < 5 else 1
                else:
                    c = 1 if u > 9 or (y > 18 and u < 7) else 3 if u == 9 else 2
            elif name.startswith("PISF"):
                c = 3 if u + v < 14 else 0
            else:
                if u * h + v * w > h * w:
                    continue
                if v < h // 6:
                    c = 3 if u < w // 3 else 1
                else:
                    c = 2 if y < h // 2 else 1
            t.putpixel((x, y), c)
    return t
