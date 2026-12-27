"""Reduce the supplied MUS score to a pair of bytes per sixteenth note.

The cartridge plays both guitar voices, bass and a one-voice drum part.
All notes come from D_E1M1 in the input WAD. No audio samples are embedded.
"""

from struct import unpack_from


def events(data):
    if data[:4] != b"MUS\x1a":
        raise ValueError("Expected the MUS score in the shareware episode")
    length, pos = unpack_from("<HH", data, 4)
    end = pos + length
    t = 0
    while pos < end:
        code = data[pos]
        pos += 1
        kind = (code >> 4) & 7
        if kind == 6:
            assert t == 13440
            return
        arg = data[pos]
        pos += 1
        if kind == 4 or (kind == 1 and arg & 128):
            pos += 1
        if kind in (0, 1):
            yield t, code & 15, kind, arg & 127
        if code & 128:
            delta = 0
            while True:
                byte = data[pos]
                pos += 1
                delta = delta * 128 + (byte & 127)
                if byte < 128:
                    break
            t += delta
    raise ValueError("Missing MUS end event")


def compile_score(wad, out, banks):
    rows = 1408
    bass_keys = (28, 33, 35, 37, 40)
    song = bytearray(rows * 2)
    active = [None, None]
    last = [-1, -1]
    for time, ch, on, n in events(wad.lump("D_E1M1")):
        tick = round(time * rows / 13440)
        if tick >= rows:
            continue
        pos = 2 * tick
        if ch in (0, 1):
            # The NES voices are monophonic. Ignore a note-off if the
            # next attack has already taken over the channel.
            pos += ch
            if on:
                assert 40 <= n <= 83
                song[pos] = (song[pos] & 192) | (n - 38)
                active[ch] = n
                last[ch] = tick
            elif active[ch] == n and tick > last[ch]:
                song[pos] = (song[pos] & 192) | 1
                active[ch] = None
        elif ch == 2 and on:
            # Bass attacks are all on eighths. Store three bits in
            # two consecutive high-bit pairs of pulse one's score.
            assert tick % 2 == 0
            k = bass_keys.index(n) + 1
            song[pos] |= (k & 3) << 6
            song[pos + 2] |= (k >> 2) << 6
        elif ch == 15 and on:
            drum = 3 if n in (38, 40) else 2 if n == 36 else 1
            song[pos + 1] = (song[pos + 1] & 63) | (max(drum, song[pos + 1] >> 6) << 6)
    banks.put(5, "song", song, align=4)
    banks.constants["songEnd"] = banks.constants["song"] + len(song)
    with (out / "tones.inc").open("w") as f:
        for pal, cpu, hz in [(True, 1662607, 50.007), (False, 1789773, 60.098814)]:
            f.write(".ifdef PAL\n" if pal else ".else\n")
            f.write(f"TEMPO={round(65536*rows/(96*hz))}\n")
            for name, divider, notes in (
                ("pulse", 16, [69, 69] + list(range(40, 84))),
                ("bass", 32, [69] + list(bass_keys)),
            ):
                periods = [
                    round(cpu / (divider * 440 * 2 ** ((note - 69) / 12)) - 1) for note in notes
                ]
                assert all(8 <= p <= 2047 for p in periods)
                for shift, suffix in ((0, "L"), (8, "H")):
                    f.write(
                        f"{name}{suffix}: .byte "
                        + ",".join(str((p >> shift) & 255) for p in periods)
                        + "\n"
                    )
        f.write(".endif\n")
