/* Resolve a sample using the on-cartridge directory, without the 6502. */
static unsigned walk_cell(const unsigned char *prg, unsigned x, unsigned y) {
    assert(x < 576 && y < 352);
    unsigned slot = (6 + y / 176) * 8192 + (y / 4 % 44) * 72 + x / 8;
    unsigned block = prg[slot] + 256 * prg[slot + 4096];
    assert(block < 32768 && block % 32 == 0);
    return prg[8 * 8192 + block + 8 * (y % 4) + x % 8];
}
