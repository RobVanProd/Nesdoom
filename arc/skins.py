"""Alternative material finishes for the MMC3 R0 background window.

A finish replaces pattern bytes only. Panel projection, attributes, the
deck and ceiling, interlocks, and the glyph on the live relay all keep
the same IDs. Bank zero is the exact finish on the smaller cartridge.
"""

from panels import COPPER, SCOPE, STEEL, atlas, bar, rib, reflected

NAMES = (
    "Foundry",
    "Turbines",
    "Switchyard",
    "Clean room",
    "Freight",
    "Boilers",
    "Coolant",
    "Arc core",
)
WINDOW = 2048


def stamp(rows):
    """Small repeating die. The slash separates scanlines."""
    lines = rows.split("/")
    assert len(lines) == 8 and all(len(s) == 8 for s in lines)
    return lambda x, y: int(lines[y][x])


def enamel(body, mark, points):
    return lambda x, y: mark if (x, y) in points else body


def install(bank, finish):
    # Resolve the named dies after art.graphics has built the common atlas.
    from art import bits, tile

    ids = atlas()[2]

    def art(material, **marks):
        for name, mark in marks.items():
            addr = 16 * ids[material, name]
            assert 0 < addr < WINDOW
            pattern = bits(tile(mark))
            assert any(pattern), (material, name)
            bank[addr : addr + 16] = pattern

    def metal(**marks):
        art(COPPER, **marks)
        art(STEEL, **marks)

    def fins(a, b, c):
        # Three depths of one cooling grille, including the compressed
        # two-course pattern used when it is only a few pixels high.
        metal(slit=a, louver=b, venetian=c)

    def gauges(meter, dial, field):
        art(SCOPE, chart=meter, indicator=dial, face=field)

    def pipes(high, low):
        metal(tube=rib(high), rail=rib(low))
        art(STEEL, railR=reflected(rib(low)))

    if finish == 1:
        # Vanes slope behind a flat guard. The shadows avoid extending
        # a jagged line across the brass framing at grazing angles.
        slat = lambda x, y: int("00122111"[(x + y) % 8])
        grille = lambda x, y: int("01122110"[(x + y) % 8])
        hub = stamp(
            "11111111/11222211/12111121/12133121/12122121/12111121/11222211/11111111"
        )
        fins(slat, grille, slat)
        pipes("12333221", "01233221")
        metal(
            belt=bar("00133210"),
            crown=bar("00123221"),
            trim=bar("02333222"),
            mullion=rib("01123210"),
            rim=rib("01233222"),
            edge=rib("22221100"),
            jamb=rib("01332222"),
            dim=rib("11121110"),
            deep=rib("01111110"),
            slots=hub,
        )
        art(
            COPPER,
            face=enamel(2, 3, ((2, 2), (6, 6))),
            polish=enamel(3, 2, ((1, 0), (4, 3), (5, 6), (7, 2))),
            flange=bar("00132321"),
            foot=bar("22211001"),
        )
        art(
            STEEL,
            mesh=slat,
            polish=bar("33333333"),
            strap=bar("01333210"),
            vents=grille,
            handle=hub,
            dimple=hub,
            grain=rib("12222221"),
            ironR=rib("00112222"),
        )
        gauges(hub, hub, rib("12233221"))
        art(SCOPE, bar=rib("12333321"))
    elif finish == 2:
        # Dark switch cabinets. Twin traces and test pads stand out
        # without using the green reserved for an active breaker.
        board = stamp(
            "11111111/11121111/11121111/11211111/12111111/11111111/11111111/11111111"
        )
        socket = stamp(
            "00000000/01111110/01222210/01233210/01233210/01111110/00000000/01111110"
        )
        bus = stamp(
            "01111110/02122120/01111110/01222210/01000010/01000010/01111110/00000000"
        )
        metal(
            polish=enamel(1, 2, ((1, 2), (5, 5), (3, 7))),
            face=enamel(1, 2, ((1, 1), (6, 6))),
            grain=board,
            shade=rib("01111110"),
            wear=socket,
            belt=bar("01002210"),
            crown=bar("00011210"),
            sill=bar("11010000"),
            trim=bar("00121111"),
            foot=bar("11111000"),
            slots=bus,
            bolt=socket,
            clamp=bus,
            edge=rib("11112100"),
            jamb=rib("01211111"),
            mullion=rib("00112210"),
            rim=rib("01221111"),
            socket=rib("11112100"),
        )
        fins(
            bus,
            board,
            stamp(
                "00000000/01111110/01221210/01111110/01111110/01211110/01111110/00000000"
            ),
        )
        pipes("01121110", "00122110")
        art(
            STEEL,
            strap=bar("01222100"),
            vents=bus,
            mesh=board,
            handle=socket,
            dimple=socket,
            sealL=rib("11122100"),
            sealR=rib("00122111"),
        )
        art(COPPER, lock=socket, flange=bar("00022110"))
        gauges(bus, socket, bar("22212221"))
        art(SCOPE, pulse=bar("12333321"), bar=rib("12212221"))
    elif finish == 3:
        # Pale vitreous enamel, dark gasket seams and clear inspection slots.
        art(STEEL, wear=enamel(3, 1, ((1, 4), (2, 3), (6, 6))))
        art(COPPER, wear=enamel(3, 2, ((1, 4), (2, 3), (6, 6))))
        metal(
            polish=bar("33333333"),
            grain=enamel(3, 2, ((1, 1), (6, 2), (4, 6), (0, 5), (7, 7))),
            shade=enamel(2, 3, ((0, 0), (3, 2), (6, 6), (1, 4), (7, 3), (2, 7))),
            face=enamel(3, 2, ((2, 1), (7, 5))),
            belt=bar("22101233"),
            trim=bar("12333333"),
            foot=bar("33332210"),
            crown=bar("01233332"),
            sill=bar("32211000"),
            jamb=rib("01233333"),
            edge=rib("33332210"),
            rim=rib("11223333"),
            socket=rib("33322110"),
            mullion=rib("01122210"),
            duct=rib("01122110"),
            bolt=stamp(
                "33333333/33333333/33222333/33212333/33333333/33333333/33333333/33333333"
            ),
            slots=stamp(
                "33333333/33333333/32111123/32111123/32222223/33333333/33333333/33333333"
            ),
        )
        fins(bar("11222211"), bar("11222111"), bar("12211111"))
        pipes("12333321", "01233221")
        art(
            STEEL,
            sealL=rib("33321100"),
            sealR=rib("00112333"),
            ironR=rib("10122333"),
            mesh=bar("11121111"),
            strap=bar("12333321"),
            lamp=bar("00012210"),
            vents=bar("22111122"),
            steel=rib("01222210"),
        )
        art(COPPER, flange=bar("11233211"))
        art(SCOPE, face=bar("22232222"), bar=rib("12333321"))
    elif finish == 4:
        # Cargo cages, black rubber seals and striped kick plates.
        warning = lambda x, y: 0 if y in (0, 7) or (x - y) % 8 >= 4 else 3
        expanded = lambda x, y: 2 if (x - y) % 8 == 0 else 1 if (x + y) % 8 == 0 else 0
        cut = stamp(
            "22222222/22222222/21111112/21000012/21000012/21111112/22233222/22222222"
        )
        metal(
            crown=bar("00112210"),
            belt=bar("00012210"),
            trim=bar("01222222"),
            foot=bar("22211000"),
            rim=rib("00012222"),
            socket=rib("22211000"),
            mullion=rib("01101010"),
            slots=cut,
            bolt=cut,
            shade=expanded,
            deep=rib("01010101"),
        )
        fins(bar("22111000"), expanded, expanded)
        pipes("12222110", "01122110")
        art(
            COPPER,
            belt=warning,
            flange=warning,
            face=enamel(2, 1, ((1, 2), (2, 1), (6, 5))),
            polish=bar("22222222"),
        )
        art(
            STEEL,
            face=bar("22222221"),
            grain=bar("22222221"),
            polish=bar("32222221"),
            vents=expanded,
            mesh=expanded,
            strap=warning,
            handle=cut,
            shaft=rib("01222101"),
            steel=rib("00121110"),
            ironR=rib("00011222"),
            lamp=bar("01222210"),
        )
        gauges(expanded, cut, rib("12222221"))
        art(SCOPE, bar=rib("12222111"))
    elif finish == 5:
        # Pressurized copper manifolds. Narrow bands catch the light on
        # the rounded pipes while recessed graphite ties hold each bundle.
        wheel = stamp(
            "22000022/20122202/01233210/01211210/01211210/01233210/20122202/22000022"
        )
        collars = stamp(
            "01111110/12222221/13333331/12222221/12100121/12222221/11111111/00000000"
        )
        pipes("12333211", "01233210")
        metal(
            clamp=collars,
            slots=wheel,
            bolt=wheel,
            belt=bar("01233210"),
            trim=bar("01232222"),
            foot=bar("22221000"),
            crown=bar("00133211"),
            mullion=rib("01232110"),
            duct=rib("01222100"),
            deep=rib("00111100"),
            dim=rib("11222111"),
            rim=rib("01233221"),
            socket=rib("12221000"),
        )
        fins(rib("01232110"), rib("01232210"), rib("01222110"))
        art(
            COPPER,
            face=rib("22332222"),
            grain=rib("12222221"),
            polish=bar("33333333"),
            flange=bar("01233210"),
            shade=rib("01222110"),
            lock=wheel,
        )
        art(
            STEEL,
            mesh=rib("01221110"),
            vents=rib("01232110"),
            strap=bar("01333210"),
            shaft=rib("01232100"),
            handle=wheel,
            dimple=wheel,
            face=rib("12222222"),
            grain=rib("12222221"),
            polish=rib("22332222"),
            ironR=rib("00012221"),
        )
        gauges(wheel, collars, rib("12222221"))
        art(SCOPE, bar=rib("12233221"), pulse=bar("12233221"))
    elif finish == 6:
        # Refrigeration plant. Gunmetal cladding, thin bright collars and
        # pale heat-exchanger blocks contrast with the dark copper housings.
        exchanger = stamp(
            "12212212/13313313/12212212/12212212/12212212/11111111/11111111/00000000"
        )
        pipes("12333211", "01233210")
        metal(
            belt=bar("10012210"),
            trim=bar("00322111"),
            foot=bar("11112100"),
            crown=bar("00122111"),
            sill=bar("11002210"),
            rim=rib("01232111"),
            socket=rib("11123210"),
            mullion=rib("01111000"),
            jamb=rib("01321111"),
            edge=rib("11122100"),
            dim=bar("11111111"),
            deep=rib("01011010"),
        )
        art(
            COPPER,
            face=bar("11111111"),
            shade=enamel(0, 1, ((0, 0), (3, 2), (6, 6), (1, 4), (7, 3), (2, 7))),
            wear=enamel(1, 2, ((1, 4), (2, 3), (6, 6))),
            grain=rib("11101111"),
            polish=bar("22222222"),
            flange=bar("00133210"),
        )
        frost = stamp(
            "33333333/33333333/33233333/33333333/33333333/33333323/33333333/33333333"
        )
        art(
            STEEL,
            face=frost,
            polish=bar("33333333"),
            mesh=exchanger,
            vents=exchanger,
            strap=bar("02333210"),
            shaft=rib("00122110"),
            jamb=rib("01333333"),
            edge=rib("33322100"),
            rim=rib("01233333"),
            socket=rib("33321000"),
            sealL=rib("33322100"),
            sealR=rib("00122333"),
            ironR=rib("00012333"),
            dimple=exchanger,
            handle=exchanger,
            grain=enamel(3, 2, ((0, 4), (3, 7), (6, 2), (5, 6), (2, 3))),
            wear=enamel(3, 1, ((4, 4), (4, 3), (5, 3))),
            bolt=exchanger,
        )
        fins(exchanger, bar("12332210"), bar("23321110"))
        gauges(exchanger, exchanger, bar("22233222"))
        art(SCOPE, bar=rib("22333322"))
    elif finish == 7:
        # Arc furnaces. Bright ceramic cores behind a deep refractory
        # grating, separated from the controls by heavily shadowed bands.
        core = stamp(
            "10000001/11222211/12333321/12333321/12333321/12222221/11111111/00000000"
        )
        grille = rib("01233210")
        metal(
            belt=bar("10000210"),
            trim=bar("00121111"),
            foot=bar("11110000"),
            crown=bar("00133210"),
            sill=bar("10012210"),
            mullion=rib("01110000"),
            jamb=rib("00122111"),
            edge=rib("11121100"),
            rim=rib("00121111"),
            socket=rib("11121000"),
            clamp=bar("01122110"),
            deep=rib("01000010"),
        )
        fins(bar("12333210"), grille, grille)
        pipes("01232110", "01122100")
        graphite = enamel(1, 2, ((1, 1), (6, 6)))
        art(
            COPPER,
            face=bar("11111111"),
            grain=graphite,
            polish=enamel(2, 1, ((3, 5), (1, 2))),
            dim=bar("22222222"),
            shade=bar("11111111"),
            lock=core,
            flange=bar("00122100"),
            bolt=core,
            wear=bar("11111211"),
        )
        art(
            STEEL,
            face=graphite,
            grain=rib("11112111"),
            polish=bar("22222222"),
            mesh=grille,
            vents=grille,
            strap=bar("01133210"),
            handle=core,
            dimple=core,
            sealL=rib("11121100"),
            sealR=rib("00112111"),
            ironR=rib("00121111"),
            wear=enamel(1, 0, ((3, 4), (4, 4), (2, 6))),
        )
        gauges(core, core, bar("22233222"))
        art(SCOPE, bar=rib("12333321"), pulse=bar("22333322"))
    else:
        raise ValueError(finish)


def variants(base):
    """Return eight independent 2 KiB MMC3 R0 material windows."""
    assert len(base) == 16384
    out = bytearray()
    for finish in range(len(NAMES)):
        bank = bytearray(base[:WINDOW])
        if finish:
            install(bank, finish)
        assert len(bank) == WINDOW
        out += bank
    assert len(out) == 8 * WINDOW
    return bytes(out)
