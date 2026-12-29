"""Industrial finishes and depth-filtered wall strips for Arc Fault.

Each 24-unit section has sixteen texture columns. The six opaque colors
used by each pair of materials are spread over two hardware subpalettes.
A tile carries a color vote along with its two planes of pattern data.
"""

from functools import lru_cache

STEEL, COPPER, SCOPE, RELAY, FLOOR, CEILING = 0, 1, 2, 4, 8, 16
PLANE = 144


def plate(rows):
    """Rows of eight digits, top to bottom."""
    return lambda x, y: int(rows[y][x])


def bar(rows):
    return lambda x, y: int(rows[y])


def rib(cols):
    return lambda x, y: int(cols[x])


def reflected(fn):
    return lambda x, y: fn(7 - x, y)


def aged(dark, light, amount):
    # Compact ordered sample. Keep neighboring bright flecks apart,
    # even on strips that repeat at grazing angles.
    ranks = (
        "07263725",
        "61536071",
        "35062514",
        "52615072",
        "16370736",
        "74056240",
        "36162416",
        "72534150",
    )
    return lambda x, y: light if int(ranks[y][x]) < amount else dark


def speckled(points):
    return lambda x, y: 3 if (x, y) in points else 2


def chromed(profile):
    # Brightness along the radius, in quarters. The threshold array is
    # phase balanced in both directions, even when two strips repeat.
    marks = ((0, 2), (3, 1))
    return lambda x, y: 3 if marks[y & 1][x & 1] < profile[x] else 2


def waveform(height, row):
    # The crests meet the same baseline at both ends, so the curve
    # survives horizontal reflection or adjacent repeated samples.
    def ink(x, y):
        y += row * 8
        edge = 3.5 * (y - 1) / (height * 8 - 3.5)
        distance = abs(abs(x - 3.5) - edge)
        if y == 0 or y == height * 8 - 1:
            return 2 if distance < 1 else 1
        return 3 if distance < 0.84 else 2 if distance < 1.5 else 1

    return ink


@lru_cache(None)
def atlas():
    from art import bits, tile

    bank = [bytes(16)] * 256
    votes = [STEEL] * 256
    ids = {}
    used = {}
    reserved = {0, 32, 33, 36, 38, 41, 136}
    free = iter(i for i in range(PLANE) if i not in reserved)

    def add(name, color, fn, i=None):
        data = bits(tile(fn))
        if i is None:
            i = used.get((color, data))
            if i is None:
                i = next(free)
        bank[i] = data
        votes[i] = color
        used[color, data] = i
        ids[color, name] = i

    # Fixed indices are emitted by the stair, lift and open-door paths.
    add("black", STEEL, bar("00000000"), 0)
    add(
        "tread",
        STEEL,
        lambda x, y: (
            (2 if x % 4 == 1 else 3)
            if y == 0
            else 0 if y == 4 or y == 7 and x % 4 == 0 else 2 if y in (1, 2) else 1
        ),
        32,
    )
    add(
        "riser",
        STEEL,
        plate(
            [
                "11111111",
                "11111111",
                "11111111",
                "12111111",
                "10111111",
                "11111111",
                "11111111",
                "11111111",
            ]
        ),
        33,
    )
    add("lip", STEEL, bar("11112230"), 36)
    caution = lambda x, y: 0 if y in (0, 7) else (3 if ((x + y) % 8) < 4 else 1)
    add("hazard", COPPER, caution, 38)
    add("shaft", STEEL, lambda x, y: (2 if x == 2 else 0) if x in (1, 2, 5) else 1, 41)
    add("shutter", STEEL, lambda x, y: int("01112211"[y]) if x else 1, 136)

    # Extruded panels. Distinct edge dies keep highlights on one side
    # and cast a short, darker shadow from the opposite bevel.
    for color in (STEEL, COPPER):
        for n, v in [("dim", 1), ("face", 2)]:
            if color == COPPER and n == "face":
                add(n, color, speckled(((2, 0), (6, 3), (0, 5), (4, 6))))
            else:
                add(n, color, lambda x, y: v)
        for n, a, b, f in [("grain", 2, 1, 1), ("shade", 1, 2, 3), ("deep", 1, 0, 2)]:
            add(n, color, aged(a, b, f))
        # The two metals share the profiles but catch the light at
        # different depths. Store the steel and copper cuts side by side.
        for n, iron, copper_cut in (
            ("crown", "00011221", "00011122"),
            ("sill", "21111000", "22211000"),
            ("belt", "11001222", "21100112"),
            ("trim", "01332222", "12333222"),
            ("foot", "22222110", "22222112"),
            ("louver", "22111100", "13222110"),
            ("venetian", "21102110", "12211221"),
            ("slit", "11222100", "12221100"),
        ):
            add(n, color, bar(copper_cut if color == COPPER else iron))
        for n, iron, copper_cut in (
            ("jamb", "00132222", "12233222"),
            ("edge", "22222110", "22222112"),
            ("mullion", "00121110", "10012222"),
            ("rail", "01232211", "01232211"),
            ("tube", "12322211", "12322211"),
            ("rim", "01112222", "01122222"),
            ("socket", "22211001", "22211000"),
            ("duct", "00121011", "22221101"),
        ):
            add(n, color, rib(copper_cut if color == COPPER else iron))
        add(
            "bolt",
            color,
            plate(
                [
                    "22222222",
                    "22222222",
                    "22111222",
                    "22101222",
                    "22233222",
                    "22222222",
                    "22222222",
                    "22222222",
                ]
            ),
        )
        add(
            "clamp",
            color,
            plate(
                [
                    "10000001",
                    "12222221",
                    "12333321",
                    "12222221",
                    "12211221",
                    "11222211",
                    "01111110",
                    "00000000",
                ]
            ),
        )
        add(
            "slots",
            color,
            plate(
                [
                    "22222222",
                    "21111112",
                    "20000002",
                    "21111112",
                    "21111112",
                    "20000002",
                    "21111112",
                    "22222222",
                ]
            ),
        )
        add(
            "wear",
            color,
            plate(
                [
                    "22222222",
                    "22222222",
                    "22212112",
                    "22222322",
                    "22222222",
                    "22222222",
                    "21222222",
                    "22222222",
                ]
            ),
        )
    add("mesh", STEEL, lambda x, y: 0 if (x + y) % 4 == 0 or (x - y) % 4 == 0 else 1)
    add(
        "lock",
        COPPER,
        plate(
            [
                "11111111",
                "10000001",
                "10222201",
                "10333301",
                "10111101",
                "10000001",
                "11222211",
                "11111111",
            ]
        ),
    )
    add("strap", STEEL, bar("13322211"))
    add("flange", COPPER, bar("10012210"))
    for name, cols in {
        "sealL": "22211000",
        "sealR": "00113222",
        "railR": "11223210",
        "steel": "01121100",
    }.items():
        add(name, STEEL, rib(cols))
    add("lamp", STEEL, bar("01233210"))
    add(
        "handle",
        STEEL,
        plate(
            [
                "22222222",
                "11111111",
                "10000001",
                "10233201",
                "10221201",
                "10111101",
                "10000001",
                "11111111",
            ]
        ),
    )
    add(
        "vents",
        STEEL,
        plate(
            [
                "11111111",
                "10101011",
                "10101011",
                "10101011",
                "10101011",
                "10101011",
                "12121211",
                "11111111",
            ]
        ),
    )
    add("ironL", STEEL, rib("22211001"))
    add("ironR", STEEL, rib("10011222"))
    add(
        "dimple",
        STEEL,
        plate(
            [
                "22222222",
                "22222222",
                "22111222",
                "22010222",
                "22000222",
                "22131222",
                "22222222",
                "22222222",
            ]
        ),
    )
    add(
        "polish",
        COPPER,
        speckled(((0, 1), (3, 0), (6, 2), (1, 4), (5, 5), (2, 7), (7, 7), (4, 3))),
    )
    add("polish", STEEL, lambda x, y: 3 if (x, y) in ((1, 1), (5, 5)) else 2)
    add(
        "pip",
        COPPER,
        plate(
            [
                "10000001",
                "12211121",
                "13311131",
                "12211121",
                "11111111",
                "12111111",
                "11111111",
                "10000001",
            ]
        ),
    )
    # Phosphor screens and the illuminated breaker.
    for color in (SCOPE, RELAY):
        for n, v in [("dim", 1), ("face", 2), ("hot", 3)]:
            if n == "dim" and color == SCOPE:
                add(n, color, lambda x, y: 2 if (x, y) == (1, 3) else 1)
            elif n == "hot" and color == SCOPE:
                add(n, color, waveform(3, 1))
            else:
                add(n, color, lambda x, y: v)
        for n, rows in {"cap": "00122211", "chin": "11122000"}.items():
            add(n, color, bar(rows))
        for n, cols in {"left": "01221111", "right": "11112210"}.items():
            add(n, color, rib(cols))
        add(
            "indicator",
            color,
            plate(
                [
                    "10000001",
                    "01222210",
                    "01233310",
                    "01233310",
                    "01222210",
                    "01111110",
                    "00000000",
                    "11111111",
                ]
            ),
        )
    add(
        "trace",
        SCOPE,
        plate(
            [
                "11111111",
                "11112111",
                "11123211",
                "11233321",
                "12332332",
                "23321233",
                "33211123",
                "22111112",
            ]
        ),
    )
    add("pulse", SCOPE, bar("11112332"))
    add("scan", SCOPE, waveform(2, 0))
    add(
        "chart",
        SCOPE,
        plate(
            [
                "11111111",
                "11111331",
                "11111331",
                "11111331",
                "13311331",
                "13311331",
                "13311331",
                "12211221",
            ]
        ),
    )
    add(
        "key",
        SCOPE,
        plate(
            [
                "00000000",
                "12211221",
                "13311221",
                "11111111",
                "12211221",
                "12211221",
                "11111111",
                "00000000",
            ]
        ),
    )
    add("glass", RELAY, rib("12333321"))
    add("lamp", RELAY, rib("01233210"))
    add("glow", RELAY, bar("22233322"))
    # Shape a lit power glyph at several vertical sampling phases.
    # Horizontal endcaps can repeat when the player gets very close.
    for i in range(1, 4):
        for side in ("up", "down"):

            def edge(x, y):
                pos = (y if side == "up" else 7 - y) - 2 * i
                return 3 if pos >= 0 else 2 if pos >= -2 else 1

            add(side + str(i), RELAY, edge)
    add("foot", RELAY, bar("11122333"))
    add("ring", RELAY, rib("12233221"))
    add("stem", RELAY, rib("12333321"))
    add("bright", RELAY, bar("23333333"))
    add("slot", RELAY, bar("10012221"))
    add("stripe", SCOPE, waveform(2, 1))
    add("pulseHigh", SCOPE, waveform(3, 0))
    add("pulseLow", SCOPE, waveform(3, 2))
    add("bar", SCOPE, rib("12333211"))
    add(
        "frame",
        SCOPE,
        plate(
            [
                "11111111",
                "11111111",
                "11331131",
                "11331131",
                "11221121",
                "11111111",
                "11111111",
                "11111111",
            ]
        ),
    )
    # These unused tile codes already have the steel palette vote.
    add("shadow", STEEL, rib("22222212"))
    add("light", STEEL, chromed((0, 1, 1, 2, 2, 1, 1, 0)))
    add("shine", STEEL, chromed((1, 2, 2, 3, 3, 2, 2, 1)))
    add("halo", STEEL, chromed((2, 3, 3, 4, 4, 3, 3, 2)))
    add("rib", STEEL, rib("22200122"))
    add("ribL", STEEL, rib("01222222"))
    add("ribR", STEEL, rib("22222210"))
    add("split", STEEL, bar("21000033"))
    add("skirt", STEEL, bar("22101322"))
    add("base", STEEL, bar("22221100"))
    add("return", STEEL, bar("00112222"))
    add("spec", STEEL, chromed((3, 3, 4, 4, 4, 4, 3, 3)))
    add("flare", STEEL, chromed((0, 1, 2, 4, 4, 2, 1, 0)))
    for i in range(PLANE, 240):
        votes[i] = FLOOR
    for i in range(240, 256):
        votes[i] = CEILING
    return bank, votes, ids


def surface(color, name):
    return atlas()[2][color, name]


def steel(name):
    return surface(STEEL, name)


def copper(name):
    return surface(COPPER, name)


def pillar(u, h, unit):
    # Two rounded silver posts share one horizontal band. Broaden
    # the distant facets when rays skip over intermediate highlights.
    e = min(u, 15 - u)
    at = lambda y: abs(h - y) <= unit * 0.5
    if h < max(1, unit * 0.6):
        return steel("return")
    if h > 32 - max(1, unit * 0.6):
        return steel("base")
    if at(16.8):
        return steel("split")
    if unit < 2.8 and at(28.4):
        return steel("skirt")
    if unit > 3.2:
        return steel(
            ("rib", "light", "shine", "halo", "flare", "shine", "shadow", "rib")[e]
        )
    if e == 0:
        return steel("ribL" if u == 0 else "ribR")
    return steel(("rib", "shadow", "light", "shine", "spec", "halo", "light", "rib")[e])


def vents(u, h, unit):
    # Four recessed copper fins over a single broad inset cover. Keep
    # four readable slots as the top grille shrinks to just two tiles.
    e = min(u, 15 - u)
    at = lambda y: abs(h - y) <= unit * 0.5
    if h < max(1.2, 0.62 * unit):
        return copper("crown")
    if h > 32 - max(1.2, 0.62 * unit):
        return copper("sill")
    if e == 0:
        if unit < 0.8:
            return copper("dim" if u == 15 else "deep")
        return copper("mullion" if u == 0 else "duct")
    if at(16.8):
        return copper("pip" if e == 2 and unit < 2 else "belt")
    if h < 16.8:
        if at(2.3):
            return copper("trim")
        if not 5 < h < 14.8 or e < 3:
            return copper("face")
        if e == 3:
            if unit >= 2.7:
                return copper("face")
            return copper("socket" if u < 8 else "rim")
        if unit > 3.1:
            return copper("venetian")
        if unit > 1.7:
            return copper("louver")
        if any(at(y) for y in (6.0, 8.5, 11, 13.5)):
            return copper("slit")
        return copper("dim")
    if h > 28.2:
        if at(29):
            return copper("foot")
        return copper("shade" if e % 3 else "dim")
    if e == 1:
        return copper("face")
    if at(18.6):
        return copper("trim")
    if at(27.3):
        return copper("foot")
    if e == 2:
        return copper("jamb" if u < 8 else "edge")
    if u == 5 and at(21.5):
        return copper("wear")
    return copper("polish" if h < 22 else "face")


def housing(color, u, h, unit, theme):
    """Electrical cabinets and the smaller recessed steel louvers."""
    e = min(u, 15 - u)
    # Use one casting per exposed jamb, especially important when a
    # grazing ray compresses most of a panel into the same screen tile.
    near = unit < 0.90
    far = unit > 2.15
    margin = max(1.4, 0.7 * unit)
    if h < margin:
        return surface(color, "crown")
    if h > 32 - margin:
        return surface(color, "sill")
    if e == 0:
        if near:
            return surface(color, "dim" if u == 15 else "deep")
        return surface(color, "mullion" if u == 0 else "duct")

    def at(y):
        return abs(h - y) <= unit * 0.5

    # Common stamped hardware, with separate flanges along all four sides.
    if h < 3.7 and not far:
        if at(2.2):
            return surface(color, "trim")
        return surface(color, "bolt" if at(3.1) and e == 2 else "polish")
    if h > 28.3 and not far:
        if at(29.1):
            return surface(color, "foot")
        if at(30):
            return surface(color, "slots" if e >= 3 else "shade")
        return surface(color, "dim")
    if e == 1 and not far:
        if at(5) or at(26):
            return surface(color, "bolt")
        return (
            surface(color, "jamb" if u == 1 else "edge")
            if not near
            else surface(color, "shade")
        )
    if at(16.8):
        return surface(color, "belt")
    if theme == 7 and h < 16.8:
        # Recess with four broad blades, coarser single-tile vent at distance.
        if e == 2:
            return surface(color, "socket" if u == 2 else "rim")
        if h < 5.5 or h > 14.8:
            return surface(color, "polish" if h < 6 else "face")
        if far:
            return surface(color, "venetian")
        if e == 3:
            return surface(color, "dim")
        if e == 7:
            return surface(color, "rail")
        if unit >= 1.3:
            return surface(color, "louver")
        for k in (6.0, 8.5, 11, 13.5):
            if at(k):
                return surface(color, "slit")
        return surface(color, "dim")
    if theme == 1 and h < 16.8:
        # The split-phase feeder, always paired with a junction box.
        if e <= 2:
            return surface(color, "rim" if u < 8 else "socket")
        if at(5.5) or at(14.4):
            return surface(color, "clamp" if e in (4, 6) else "flange")
        if e in (3, 7):
            return surface(color, "deep")
        return surface(color, "tube" if e == 4 else "duct" if e == 5 else "rail")
    if at(18.4):
        return surface(color, "trim" if e >= 3 else "face")
    if at(27.8):
        return surface(color, "foot")
    if e == 2:
        if at(19.8) or at(26):
            return surface(color, "bolt")
        return surface(color, "face")
    if e == 3 and not near:
        return surface(color, "jamb" if u < 8 else "edge")
    if theme == 1 and 20 < h < 25 and e >= 5:
        if at(21.8):
            return surface(color, "lock")
        return surface(color, "shade")
    if u == 5 and at(21.5):
        return surface(color, "wear")
    if u == 10 and at(25.1):
        return surface(color, "wear")
    if 18 < h < 20.5:
        return surface(color, "polish")
    if h > 25 and e <= 4 and not far:
        return surface(color, "grain")
    return surface(color, "face")


def interlock(post, u, h, unit):
    u = (u + 8) % 16
    e = min(u, 15 - u)
    at = lambda y: abs(h - y) <= unit * 0.5
    if post:
        if h < 4 or h > 28:
            return steel("steel")
        if at(6) or at(24):
            return steel("clamp")
        if 8 < h < 19:
            if at(10) or at(17):
                return surface(RELAY, "indicator")
            return surface(RELAY, "lamp" if unit > 0.7 else "glass")
        if at(21):
            return copper("pip")
        return steel("rail" if u < 8 else "railR")
    # Keep the hazard stripe just inside the lintel. A whole tile of
    # dark trim separates it from differently colored deck quadrants.
    lip = min(h, 32 - h)
    if lip < unit:
        return steel("black")
    if lip < unit * 2 or at(2.4):
        return copper("hazard")
    if e == 0:
        return steel("steel")
    if e == 7 or (e == 6 and unit > 2.3):
        if unit < 0.8:
            return steel("dim" if u == 7 else "deep")
        return steel("sealL" if u < 8 else "sealR")
    if at(3.5) or at(28.7):
        return steel("strap")
    if e == 1:
        if at(6.1) or at(21.4) or at(25.8):
            return steel("clamp")
        return steel("rail" if u < 8 else "railR")
    if h < 5 or h > 27.5:
        return steel("shade")
    if at(16.6):
        return steel("slit" if e >= 5 else "belt")
    if 10 < h < 14 and e in (3, 4, 5):
        if at(12.4):
            return steel("lamp")
        return steel("dim")
    if h > 21 and e == 5 and at(23.6):
        return steel("handle")
    if e == 3 and at(25):
        return steel("slots")
    if e == 2:
        return steel("jamb" if u < 8 else "edge")
    if e == 6 and 17 < h < 25:
        return steel("ironL" if u < 8 else "ironR")
    if e == 6 and at(7.2):
        return steel("dimple")
    if e == 3 and 6 < h < 10:
        return steel("grain")
    if at(6) and e == 4:
        return steel("wear")
    if at(8) and e == 5:
        return steel("wear")
    return steel("face")


def power_key(e, h, unit):
    # Fill a power-key outline rather than a text label. It still reads
    # correctly on the opposite side of a bay, where U runs in reverse.
    y = h - 11.8
    if unit > 1.65:
        if e < 6:
            if -3.7 <= y < 2.6:
                return "ring"
            if 2.6 <= y < 4.9:
                return "up2"
            return "dim"
        if -5.6 < y < 0.4:
            return "stem" if e == 7 or unit > 2.9 else "dim"
        if 2.5 < y < 5.6:
            return "bright"
        return "dim"
    x = 1.5 * (7.5 - e)

    def stroke(v):
        if e == 7 and -5.35 < v < 0.05:
            return True
        return (x > 3 or v > 2.1) and 3.15**2 < x * x + v * v < 5.62**2

    a, b = stroke(y - unit * 0.5), stroke(y + unit * 0.5)
    if a != b:
        for i in range(1, 4):
            if stroke(y + unit * (i - 2) / 4) != a:
                break
        return ("down" if a else "up") + str(i)
    if stroke(y):
        return "hot"
    if e == 4 and abs(y) < 3:
        return "face"
    return "dim"


def telemetry(u, h, unit):
    # Choose a common raster row across several depth bins, so a
    # slanting screen doesn't split the baseline one tile apart.
    i = u - 4
    e = min(i, 7 - i)
    at = lambda y: abs(h - y) <= unit * 0.5
    base = 1 if unit >= 3 else 2 if unit >= 1.7 else max(3, round(4.6 / unit))
    level = round((18 - h) / unit - 0.5) - base
    if level >= 0:
        if e >= 3 and unit < 1.7 and level < 3:
            return ("pulseLow", "hot", "pulseHigh")[level]
        if e >= 2 and unit < 2.8 and level < 2:
            return ("stripe", "scan")[level]
        if level == 0:
            return "trace" if unit >= 2.8 or e == 1 else "pulse"
        if at(7.5) and unit < 2.6 and i < 5:
            return "frame"
        return "dim"
    if unit >= 1.7 and at(16.2):
        return "chart" if unit > 2.8 or i % 3 == 1 else "bar"
    if unit < 1.7 and 15.1 < h < 18.8:
        low = (16.2, 15.4, 17.2, 16.6, 15.3, 16.9, 15.8, 17)[i]
        if h >= low - unit * 0.4:
            return "bar"
    return "dim"


def console(active, u, h, unit):
    e = min(u, 15 - u)
    c = RELAY if active else SCOPE
    at = lambda y: abs(h - y) <= unit * 0.5
    if h < 1.8 or h > 30.1:
        return steel("sill" if h > 20 else "crown")
    if e == 0:
        return steel("steel")
    if e == 1:
        if at(4.7) or at(21.6) or at(27):
            return steel("clamp")
        return steel("rail" if u < 8 else "railR")
    if h < 4.8 or h > 26:
        if at(3.3) or at(28):
            return steel("vents" if 3 <= e < 7 else "strap")
        return steel("dim")
    if e == 2:
        return steel("edge" if u == 2 else "jamb")
    if at(5.7):
        return surface(c, "cap")
    if at(18.8):
        return surface(c, "chin")
    if e == 3 and h < 19:
        return surface(c, "left" if u == 3 else "right")
    if h < 19:
        if active:
            return surface(c, power_key(e, h, unit))
        return surface(c, telemetry(u, h, unit))
    if at(20.4):
        return steel("strap")
    if at(25.0):
        return steel("foot")
    if 21 < h < 24:
        if e == 3:
            return surface(c, "indicator" if at(22.8) else "dim")
        if active and e >= 5:
            if at(22.4):
                return surface(c, "glow")
            return surface(c, "face")
        if at(23):
            return steel("handle") if active else surface(SCOPE, "key")
    return steel("dim")


def sample(theme, u, h, unit):
    if theme == 0:
        return vents(u, h, unit)
    if theme == 2:
        return pillar(u, h, unit)
    if theme in (1, 7):
        return housing(COPPER if theme == 1 else STEEL, u, h, unit, theme)
    if theme in (4, 5):
        return interlock(theme == 5, u, h, unit)
    return console(theme == 6, u, h, unit)
