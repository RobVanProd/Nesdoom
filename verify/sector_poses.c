/* CPU-only stress test of the actual sector renderer. The libretro tests
 * exercise the entire machine using inputs. This one deliberately seeds
 * synthetic viewpoints, with no PPU, interrupt or pad simulation. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "atlas.h"
#define CHIPS_IMPL
#include "m6502.h"

static unsigned char prg[64 * 8192];
typedef struct {
    unsigned char mem[32768], written[2048];
    unsigned char bank[4], latch;
    unsigned stages[5];
} bus;
static unsigned enter, stop, phase[5];
static unsigned address(const char *file, const char *key) {
    FILE *f = fopen(file, "r");
    assert(f);
    unsigned addr;
    char name[256];
    while (fscanf(f, "al %x %255s\n", &addr, name) == 2)
        if (!strcmp(name, key)) {
            fclose(f);
            return addr;
        }
    fprintf(stderr, "Missing %s\n", key);
    exit(1);
}

static unsigned char read8(const bus *b, unsigned a) {
    if (a < 0x8000)
        return b->mem[a];
    return prg[8192 * b->bank[(a - 0x8000) >> 13] + (a & 8191)];
}

/* The fixed PRG slots stay in MMC3 mode zero. A JSR call to a standalone
 * routine is given $BFFE on the stack so RTS reaches our $BFFF stop. */
static unsigned execute(bus *b, unsigned entry, unsigned end) {
    m6502_t cpu;
    m6502_init(&cpu, &(m6502_desc_t){.bcd_disabled = true});
    m6502_set_pc(&cpu, entry);
    m6502_set_s(&cpu, end == 0xbfff ? 0xfd : 0xff);
    b->mem[0x1fe] = 0xfe;
    b->mem[0x1ff] = 0xbf;
    uint64_t p = M6502_SYNC | M6502_RW;
    M6502_SET_ADDR(p, entry);
    M6502_SET_DATA(p, read8(b, entry));
    unsigned stage = 0;
    for (unsigned n = 1; n <= 600000; n++) {
        p = m6502_tick(&cpu, p);
        unsigned addr = M6502_GET_ADDR(p);
        if (p & M6502_RW) {
            if (p & M6502_SYNC) {
                if (addr == end)
                    return n;
                if (stage < 5 && addr == phase[stage])
                    b->stages[stage++] = n;
            }
            assert(addr < 2048 || addr >= 0x6000);
            M6502_SET_DATA(p, read8(b, addr));
        } else {
            unsigned char v = M6502_GET_DATA(p);
            if (addr < 0x8000) {
                assert(addr < 2048 || addr >= 0x6000);
                b->mem[addr] = v;
                if (addr >= 0x7000 && addr < 0x7800)
                    b->written[addr - 0x7000] = 1;
            } else if (addr == 0x8000) {
                assert(v == 6 || v == 7);
                b->latch = v - 6;
            } else {
                assert(addr == 0x8001 && v < 64);
                b->bank[b->latch] = v;
            }
        }
    }
    return 0;
}

static bus fresh;
typedef struct {
    unsigned cycles, x, y, yaw, world, spans, visits;
    int pitch;
    unsigned stages[5];
} record;

static void fail(record r, const char *error, int column, int row) {
    fprintf(stderr, "FAIL x=%u y=%u yaw=%u pitch=%d world=%u %s col=%d row=%d\n", r.x, r.y, r.yaw,
            r.pitch, r.world, error, column, row);
    exit(1);
}

static record render(bus *b, unsigned x, unsigned y, unsigned yaw, unsigned world, int pitch,
                     unsigned fill) {
    *b = fresh;
    unsigned char *m = b->mem;
    unsigned offset = (yaw & 1) * 64;
    m[0xfc] = offset;
    unsigned cell = walk_cell(prg, x, y);
    assert(cell < 178);
    unsigned sec = m[0x520 + cell];
    assert(sec < 85);
    m[0xa6] = cell;
    m[0xa7] = sec;
    m[10] = x >> 2;
    m[11] = x * 64 + 32;
    m[12] = y >> 2;
    m[13] = y * 64 + 32;
    m[14] = yaw;
    m[0x6f1] = pitch;
    m[0xbb] = (x + 3 * y + yaw) & 255;
    const unsigned doors[] = {4, 68, 76, 81};
    for (int i = 0; i < 4; i++)
        if (world || sec == doors[i]) {
            m[0x460 + doors[i]] = i == 0 ? 41 : 38;
            m[18] |= 1 << i;
        }
    if (world) {
        m[0x400 + 59] = 27;
        m[0x400 + 70] = 26;
    }
    m[0xa9] = m[0x400 + sec];
    m[0xa8] = m[0xa9] + 5;
    m[0xfe] = offset ? 2 : 7;
    memset(m + 0x7000, fill, 2048);
    unsigned n = execute(b, enter, stop);
    record r = {n, x, y, yaw, world, m[0xb9], m[0xc7], pitch, {0}};
    memcpy(r.stages, b->stages, sizeof(r.stages));
    if (!n || m[0xc6] || m[0xf5] || !m[0xb9] || m[23] != 32 || !r.stages[4])
        fail(r, "renderer", -1, -1);
    for (int c = 0; c < 32; c++) {
        int base = 128 * (c % 16) + 32 * (c / 16) + offset;
        for (int j = 0; j < 25; j++) {
            if (!b->written[base + j])
                fail(r, "missing tile", c, j);
            if (b->written[(base + j) ^ 64])
                fail(r, "overwrote queued view", c, j);
        }
    }
    unsigned counts[240] = {0};
    unsigned dma = m[0x6c0] << 8;
    if (dma != (offset ? 0x700 : 0x200))
        fail(r, "wrong DMA page", -1, -1);
    if (memcmp(&m[256 * m[0xfe]], &fresh.mem[256 * m[0xfe]], 256))
        fail(r, "overwrote visible DMA page", -1, -1);
    for (unsigned i = 0; i < 64; i++) {
        unsigned y0 = m[dma + 4 * i] + 1;
        for (unsigned j = y0; j < 240 && j < y0 + 16; j++)
            if (++counts[j] > 8 || (j >= 218 && j <= 222))
                fail(r, "sprite budget", i, j);
    }
    return r;
}

static void print_record(const char *key, record r) {
    printf("%s %u cycles at (%u,%u) yaw %u pitch %d variant %u, %u spans, %u pieces\n", key,
           r.cycles, r.x, r.y, r.yaw, r.pitch, r.world, r.spans, r.visits);
    printf("  setup %u geometry %u actors %u strips %u flats %u sprites+HUD %u\n", r.stages[0],
           r.stages[1] - r.stages[0], r.stages[2] - r.stages[1], r.stages[3] - r.stages[2],
           r.stages[4] - r.stages[3], r.cycles - r.stages[4]);
}

int main(int argc, char **argv) {
    if (argc != 6) {
        fprintf(stderr, "sector-poses ROM LABELS xy-stride heading-stride double-check(0|1)\n");
        return 1;
    }
    FILE *f = fopen(argv[1], "rb");
    assert(f);
    fseek(f, 16, SEEK_SET);
    size_t bytes = fread(prg, 1, sizeof(prg), f);
    assert(bytes == sizeof(prg));
    fclose(f);
    enter = address(argv[2], ".tick");
    stop = address(argv[2], ".submitView");
    const char *stages[] = {".walkPortals", ".projectActors", ".rasterize", ".ground", ".drawSprites"};
    for (int i = 0; i < 5; i++)
        phase[i] = address(argv[2], stages[i]);
    int step = atoi(argv[3]), turn = atoi(argv[4]), both = atoi(argv[5]);
    assert(step > 0 && step <= 64 && turn > 0 && turn <= 256);
    fresh.bank[0] = 0;
    fresh.bank[1] = 5;
    fresh.bank[2] = 62;
    fresh.bank[3] = 63;
    assert(execute(&fresh, address(argv[2], ".fresh"), 0xbfff));
    assert(execute(&fresh, address(argv[2], ".initDMA"), 0xbfff));
    fresh.mem[6] = 1;
    bus probe;
    print_record("spawn", render(&probe, 228, 196, 192, 0, 0, 0xff));
    print_record("stairs", render(&probe, 141, 148, 128, 0, 0, 0xff));
    print_record("landing", render(&probe, 111, 148, 0, 0, -10, 0xff));
    /* Endpoint exactly on the angular bin beside a near-collinear diagonal. */
    print_record("diagonal", render(&probe, 313, 11, 122, 0, 2, 0xff));
    fflush(stdout);
    unsigned long long count = 0, cycles = 0, rows = 0;
    record slow = {0}, wide = {0}, deep = {0};
#pragma omp parallel reduction(+ : count, cycles)
    {
        bus a, b;
        record worst = {0}, many = {0}, visits = {0};
#pragma omp for schedule(dynamic)
        for (int y = step / 2; y < 352; y += step) {
            for (int x = step / 2; x < 576; x += step) {
                if (walk_cell(prg, x, y) == 255)
                    continue;
                for (int variant = 0; variant < 2; variant++) {
                    for (int t = 0; t < 256; t += turn) {
                        int yaw = (t + ((x + 3 * y) % turn)) & 255;
                        int pitch = (x * 7 + 3 * y + variant + 2 * t) % 21 - 10;
                        record r = render(&a, x, y, yaw, variant, pitch, 0xff);
                        if (both) {
                            render(&b, x, y, yaw, variant, pitch, 0x00);
                            for (int i = 0; i < 2048; i++)
                                if (a.written[i] && a.mem[0x7000 + i] != b.mem[0x7000 + i])
                                    fail(r, "stale half-tile", i / 128 + 16 * ((i / 32) % 2),
                                         i % 32);
                        }
                        if (r.cycles > worst.cycles)
                            worst = r;
                        if (r.spans > many.spans)
                            many = r;
                        if (r.visits > visits.visits)
                            visits = r;
                        count++;
                        cycles += r.cycles;
                    }
                }
            }
#pragma omp critical
            {
                if ((++rows * step) % 32 == 0)
                    fprintf(stderr, "%llu scan rows complete\n", rows);
            }
        }
#pragma omp critical
        {
            if (worst.cycles > slow.cycles)
                slow = worst;
            if (many.spans > wide.spans)
                wide = many;
            if (visits.visits > deep.visits)
                deep = visits;
        }
    }
    assert(count > 0);
    printf("%llu poses, %i fills per pose, average CPU cycles %llu\n", count, 1 + !!both,
           cycles / count);
    print_record("slowest", slow);
    print_record("most strips", wide);
    print_record("most pieces", deep);
}
