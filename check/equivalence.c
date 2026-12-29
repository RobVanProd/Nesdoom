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
static unsigned char other[64 * 8192];
static unsigned runidx;
#pragma omp threadprivate(runidx)
typedef struct {
    unsigned char mem[32768], written[2048];
    unsigned char bank[4], latch;
    unsigned stages[5];
    unsigned char surfaces[2048];
    unsigned lit_tiles, roof_tiles;
} bus;
/* LIGHTS compares Hangar Lights with the regular cartridge. The walls
 * and apertures must match before decoration. Check the actual stores
 * during both postpasses, including every read-modify-write on a seam. */
static unsigned lights, shade, beams, done;
static unsigned char pat[2][4096], material[256];

/* The ceiling lamps share more patterns in Lights. The identical rim
 * tiles allocated after them have different IDs. Pair the ROMs' two
 * 256-entry edge tables, requiring the same pixels and palette votes. */
static void pair_rims(void) {
    for (unsigned i = 0; i < 256; ++i)
        material[i] = i;
    for (unsigned i = 0; i < 512; ++i) {
        unsigned addr = 2 * 8192 + 0x1000 + i;
        unsigned x = prg[addr], y = other[addr];
        assert(!memcmp(pat[0] + 16 * x, pat[1] + 16 * y, 16));
        assert(prg[13 * 8192 + x] == other[13 * 8192 + y]);
        assert(material[x] == x || material[x] == y);
        material[x] = y;
    }
}
static unsigned enter, stop, phase[5];
#pragma omp threadprivate(enter, stop, phase)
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
    return (runidx ? other : prg)[8192 * b->bank[(a - 0x8000) >> 13] + (a & 8191)];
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
    unsigned stage = 0, painting = 0;
    for (unsigned n = 1; n <= 600000; n++) {
        p = m6502_tick(&cpu, p);
        unsigned addr = M6502_GET_ADDR(p);
        if (p & M6502_RW) {
            if (p & M6502_SYNC) {
                if (addr == end)
                    return n;
                if (lights && !runidx && stage == 5) {
                    if (addr == shade && b->bank[0] == 55 && b->bank[1] == 61)
                        painting = 1;
                    if (addr == beams)
                        painting = 2;
                    if (addr == done)
                        painting = 0;
                }
                if (stage < 5 && addr == phase[stage]) {
                    if (lights && stage == 3)
                        memcpy(b->surfaces, b->mem + 0x7000, sizeof b->surfaces);

                    // The ceiling shader stops at ceilingReach. Check every uncovered tile before
                    // the plane pass.
                    if (!runidx && stage == 3 && end != 0xbfff) {
                        unsigned char *m = b->mem;
                        assert(m[0x2b] <= 25);
                        for (unsigned col = 0; col < 32; col++) {
                            unsigned base = 0x7000 + 128 * (col % 16) + 32 * (col / 16) + m[0xfc];
                            for (unsigned j = m[0x2b]; j < 25; j++) {
                                if (m[base + j] == 0x11) {
                                    fprintf(stderr,
                                            "Missed full ceiling x=%d y=%d angle=%u pitch=%d at "
                                            "col %u row %u limit %u\n",
                                            m[10] * 4 + m[11] / 64, m[12] * 4 + m[13] / 64, m[14],
                                            (signed char)m[0x6f1], col, j, m[0x2b]);
                                    abort();
                                }
                            }
                        }
                    }
                    b->stages[stage++] = n;
                }
            }
            assert(addr < 2048 || addr >= 0x6000);
            M6502_SET_DATA(p, read8(b, addr));
        } else {
            unsigned char v = M6502_GET_DATA(p);
            if (addr == 0x4015 && getenv("STREAM"))
                continue; /* audio mode toggle */
            if (addr < 0x8000) {
                assert(addr < 2048 || addr >= 0x6000);
                if (painting && addr >= 0x7000 && addr < 0x7800) {
                    unsigned char before = b->mem[addr], surface = b->surfaces[addr - 0x7000];
                    const unsigned char *votes = prg + 13 * 8192;
                    assert((addr & 64) == b->mem[0xfc] && (addr & 31) < 25);
                    assert(votes[before] == votes[v]);
                    if (before != v) {
                        if (painting == 1) {
                            assert(surface == 0x99 || surface == 0x55);
                            ++b->lit_tiles;
                        } else {
                            assert(surface == 0x11 && before == 0x11);
                            ++b->roof_tiles;
                        }
                    }
                }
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

/* Exercise the actual PRG code from shadeFloor up to (but excluding)
 * the stamp selected for this actor. Input is synthesized by cast.py.
 * Only the light and the camera/actor records are seeded here. The
 * expected tile center comes from an independent geometric model. */
static int cast_probes(const char *file) {
    const unsigned begin = address(file, ".shadeFloor");
    unsigned stops[] = {address(file, ".castNear"), address(file, ".castMid"),
                        address(file, ".castFar")};
    bus b = {.bank = {55, 61, 62, 63}};
    unsigned char *m = b.mem;
    int height, clearance, depth, center, scale, pixel, foot, pitch, count = 0;
    while (scanf("%d%d%d%d%d%d%d%d", &height, &clearance, &depth, &center, &scale,
                 &pixel, &foot, &pitch) == 8) {
        unsigned i = count++ & 1;
        assert(height >= 1 && height <= 36 && clearance > 0 && clearance <= 24);
        assert(depth >= 0 && depth < 54 && center >= 0 && center < 64);
        assert(pixel >= 16 && pixel <= 240 && foot >= 16 && foot < 160);
        assert(scale >= 0 && scale < 96 && pitch >= -10 && pitch <= 10);
        m[0x43] = i + 1; /* viscount */
        m[0xa8] = 37;
        m[0x400] = 32;
        m[0x460] = 37 + clearance;
        m[0x6f1] = pitch;
        m[0x6ea] = depth;
        m[0x6eb] = center;
        m[0x6ec + i] = foot;
        m[0x6ee + i] = scale;
        m[0x5f4 + 4 * i] = 0;
        m[0x5f5 + 4 * i] = m[0x460] - height;
        m[0x5f6 + 4 * i] = pixel;
        unsigned end = stops[(scale >= 60) + (scale >= 70)];
        unsigned cycles = execute(&b, begin, end);
        assert(cycles);
        printf("%u %u\n", m[0x23], m[0x5d]);
    }
    return !count || !feof(stdin);
}

static bus initial[2];
#define fresh (initial[runidx])
struct run {
    unsigned enter, stop, phase[5];
};
static struct run cand[2];
static void switchrun(unsigned i) {
    runidx = i;
    enter = cand[i].enter;
    stop = cand[i].stop;
    memcpy(phase, cand[i].phase, sizeof(phase));
}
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
    // Vary every animated height and all four acid phases.
    unsigned h = (x + 17u) * 1000033u + (y + 113u) * 7879u + yaw * 479u + world * 163u;
    if (getenv("ACTUATORS")) {
        const unsigned doors[] = {4, 68, 76, 81};
        for (int i = 0; i < 4; i++) {
            h = h * 1664525u + 1013904223u;
            unsigned d = doors[i], z = m[0x400 + d], top = i ? 38 : 41;
            unsigned delta = sec == d ? top - z : ((h >> 16) % (1 + top - z));
            m[0x460 + d] = z + delta;
            if (delta)
                m[18] |= 1 << i;
        }
        m[0x400 + 59] = 27 + (h >> 8) % 18;
        m[0x400 + 70] = 26 + (h >> 16) % 20;
        m[0xa9] = m[0x400 + sec];
        m[0xa8] = m[0xa9] + 3 + (h >> 5) % 5;
        m[0x5ef] = (h >> 17) % 32;
    } else {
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
    }
    m[0xfe] = offset ? 2 : 7;
    if (getenv("TURN")) {
        // Warm the vertex and wall data with two real adjacent headings.
        // Turn in place. Discard the two completed queues, preserving
        // only the spatial caches for this comparison.
        unsigned prior = (yaw + 256 - ((x * 7 + y * 5 + yaw) % 65) + 16) & 255;
        int reverse = getenv("REVERSE") != 0;
        int sign = reverse && world ? -1 : 1;
        if (sign < 0)
            prior = (prior + 32) & 255;
        const int route[] = {16, 17, 0};
        for (int i = 0; i < (reverse ? 3 : 2); i++) {
            m[14] = (prior + sign * (reverse ? route[i] : i - 1)) & 255;
            assert(execute(b, enter, stop));
            m[0xff] = 0;
            m[0xfc] = offset;
        }
        m[14] = yaw;
        // Match the animation phase and HUD of the single fresh draw.
        m[0x5ef] = getenv("ACTUATORS") ? (h >> 17) % 32 : 0;
        memset(b->written, 0, sizeof(b->written));
    }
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

/* Run each version with an identical input queue, including through doors,
 * combat and camera motion. The caller supplies the number of polls per
 * submission, or zero for deterministic bursts from one to six polls.
 * This checks reuse across pictures. It does not measure refresh timing. */
static void identical(const bus *a, const bus *b, unsigned frame, unsigned start, unsigned len) {
    for (unsigned j = start; j < start + len; j++)
        if (a->mem[j] != b->mem[j]) {
            fprintf(stderr, "sample %u, x=%u y=%u yaw=%u: $%04x differs (%02x != %02x)\n", frame,
                    a->mem[10] * 4 + a->mem[11] / 64, a->mem[12] * 4 + a->mem[13] / 64, a->mem[14],
                    j, a->mem[j], b->mem[j]);
            exit(1);
        }
}

/* Both editions use the same 32x25 playfield. Disregard intentional
 * weapon changes (slots 8..24) and actor palette selection only. */
static int actors_differ(const bus *a, const bus *b, unsigned dma) {
    for (unsigned i = 0; i < 256; ++i) {
        if (i >= 32 && i < 100)
            continue;
        unsigned x = a->mem[dma + i], y = b->mem[dma + i];
        if (i >= 152 && (i & 3) == 2) {
            x &= ~3u;
            y &= ~3u;
        }
        if (x != y)
            return 1;
    }
    return 0;
}

static int stream(const char *file, int batch) {
    FILE *f = fopen(file, "rb");
    assert(f && batch >= 0 && batch <= 31);
    int key;
    unsigned last = 0, frame = 0, view = 0, random = 17, world = 0, turns = 0, maxcost[2] = {0};
    unsigned long long cost[2] = {0};
    bus a[2] = {initial[0], initial[1]};
    while ((key = fgetc(f)) != EOF) {
        ++frame;
        if (key & ~last & 16)
            break;
        last = key;
    }
    assert(key != EOF);
    last = key;
    unsigned char held[32], pressed[32];
    for (;;) {
        random = random * 1664525u + 1013904223u;
        int n = batch ? batch : 1 + (random >> 16) % 6;
        int count = 0;
        while (count < n && (key = fgetc(f)) != EOF) {
            held[count] = key;
            pressed[count] = key & ~last;
            last = key;
            ++frame;
            ++count;
        }
        if (!count)
            break;
        unsigned off = (view & 1) * 64, dma = off ? 0x700 : 0x200;
        for (int i = 0; i < 2; i++) {
            switchrun(i);
            bus *b = &a[i];
            unsigned char *m = b->mem;
            if (view == 0) {
                m[0xfe] = 7;
                m[0x57] = 0xb0;
            }
            for (int j = 0; j < count; j++) {
                int index = m[0x55];
                m[0x680 + index] = held[j];
                m[0x6a0 + index] = pressed[j];
                m[0x55] = (index + 1) & 31;
            }
            assert(!m[0xff] && m[0xfc] == off);
            unsigned char visible[256];
            memcpy(visible, m + 256 * m[0xfe], 256);
            memset(b->written, 0, sizeof b->written);
            unsigned cycles = execute(b, enter, stop);
            assert(cycles && !m[0xc6] && !m[0xf5] && m[0x55] == m[0x56]);
            cost[i] += cycles;
            if (cycles > maxcost[i])
                maxcost[i] = cycles;
            assert(!memcmp(visible, m + 256 * m[0xfe], 256));
            assert(execute(b, stop, 0xbfff));
            assert(m[0xff] && m[0xfd] == off && m[0x6c0] * 256u == dma);
            for (unsigned x = 0; x < 32; x++) {
                unsigned base = 128 * (x % 16) + 32 * (x / 16) + off;
                for (unsigned y = 0; y < 25; y++) {
                    assert(b->written[base + y]);
                    assert(!b->written[(base + y) ^ 64]);
                }
            }
            /* Treat the submission as consumed before the next batch.
             * Scroll and vblank are covered by the separate emulator tests. */
            m[0xfe] = m[0x6c0];
            m[0x57] ^= 1;
            m[0xff] = 0;
        }
        if (lights) {
            assert(!actors_differ(a, a + 1, dma));
            if (!a->mem[0xa1])
                for (unsigned x = 0; x < 32; ++x) {
                    unsigned i = 128 * (x % 16) + 32 * (x / 16) + off;
                    for (unsigned j = i; j < i + 25; ++j)
                        assert(material[a[0].surfaces[j]] == a[1].surfaces[j]);
                }
        } else {
            for (unsigned x = 0; x < 32; x++)
                identical(a, a + 1, frame, 0x7000 + 128 * (x % 16) + 32 * (x / 16) + off, 25);
            identical(a, a + 1, frame, 0x6f00 + off, 28);
            identical(a, a + 1, frame, 0x6f20 + off, 28);
            identical(a, a + 1, frame, dma, 256);
            identical(a, a + 1, frame, 0x6c8, 8); /* queued HUD digits */
        }
        identical(a, a + 1, frame, 0x640, 64);   /* camera and actor records */
        identical(a, a + 1, frame, 0x06, 17);    /* position, health, shots */
        identical(a, a + 1, frame, 0x42, 3);     /* target, visible, cooldown */
        identical(a, a + 1, frame, 0xa6, 6);     /* physical heights and interact */
        identical(a, a + 1, frame, 0x400, 192);  /* all live sector heights */
        identical(a, a + 1, frame, 0x6d00, 336); /* actors, including offscreen */
        identical(a, a + 1, frame, 0x5ea, 20);   /* pickups, lifts and actor CHR */
        world += a->mem[6] == 1 && !a->mem[0xa1];
        turns += a->mem[0x6c5] != 0;
        view++;
    }
    assert(!ferror(f) && world);
    fclose(f);
    if (lights)
        printf("Floor changes %u, roof changes %u. ", a[0].lit_tiles, a[0].roof_tiles);
    printf("%s batch=%d samples=%u views=%u play=%u fans=%u kills=%u mode=%u "
           "cycles=%.1f->%.1f peak=%u->%u\n",
           file, batch, frame, view, world, turns, a->mem[17], a->mem[6], cost[1] / (double)view,
           cost[0] / (double)view, maxcost[1], maxcost[0]);
    return 0;
}

int main(int argc, char **argv) {
    int cast = argc == 4 && !strcmp(argv[1], "--cast-probes");
    if (cast)
        ++argv;
    if (!cast && argc != 8) {
        fprintf(stderr, "equivalence NEW_ROM NEW_LABELS xy-stride heading-stride compare(0|1) "
                        "OLD_ROM OLD_LABELS\n");
        return 1;
    }
    FILE *f = fopen(argv[1], "rb");
    assert(f);
    fseek(f, 16, SEEK_SET);
    size_t bytes = fread(prg, 1, sizeof(prg), f);
    assert(bytes == sizeof(prg));
    assert(fread(pat[0], 1, 4096, f) == 4096);
    fclose(f);
    if (cast)
        return cast_probes(argv[2]);
    lights = getenv("LIGHTS") != NULL;
    if (lights) {
        shade = address(argv[2], ".shadeFloor");
        beams = address(argv[2], ".finishRoof");
        done = address(argv[2], ".finishText");
    }
    enter = address(argv[2], ".tick");
    stop = address(argv[2], ".submitView");
    const char *stages[] = {".walkPortals", ".projectActors", ".rasterize", ".ground",
                            ".drawSprites"};
    for (int i = 0; i < 5; i++)
        phase[i] = address(argv[2], stages[i]);
    cand[0].enter = enter;
    cand[0].stop = stop;
    memcpy(cand[0].phase, phase, sizeof(phase));
    f = fopen(argv[6], "rb");
    assert(f);
    fseek(f, 16, SEEK_SET);
    assert(fread(other, 1, sizeof(other), f) == sizeof(other));
    assert(fread(pat[1], 1, 4096, f) == 4096);
    if (lights)
        pair_rims();
    fclose(f);
    cand[1].enter = address(argv[7], ".tick");
    cand[1].stop = address(argv[7], ".submitView");
    for (int i = 0; i < 5; i++)
        cand[1].phase[i] = address(argv[7], stages[i]);
    int step = atoi(argv[3]), turn = atoi(argv[4]), both = atoi(argv[5]);
    assert(step > 0 && step <= 64 && turn > 0 && turn <= 256);
    for (int z = 1; z >= 0; z--) {
        switchrun(z);
        fresh.bank[0] = 0;
        fresh.bank[1] = 5;
        fresh.bank[2] = 62;
        fresh.bank[3] = 63;
        assert(execute(&fresh, address(argv[z ? 7 : 2], ".fresh"), 0xbfff));
        assert(execute(&fresh, address(argv[z ? 7 : 2], ".initDMA"), 0xbfff));
        fresh.mem[6] = 1;
    }
    if (getenv("STREAM"))
        return stream(getenv("STREAM"), getenv("BATCH") ? atoi(getenv("BATCH")) : 3);
    bus probe;
    if (getenv("POSE")) {
        unsigned x, y, a, v;
        int p;
        assert(sscanf(getenv("POSE"), "%u,%u,%u,%u,%d", &x, &y, &a, &v, &p) == 5);
        for (int z = 0; z < 2; z++) {
            switchrun(z);
            print_record(z ? "baseline" : "candidate", render(&probe, x, y, a, v, p, 0xff));
            if (getenv("DUMP")) {
                char name[4096];
                snprintf(name, sizeof(name), "%s%d.bin", getenv("DUMP"), z);
                FILE *dump = fopen(name, "wb");
                assert(dump);
                fwrite(probe.mem, 1, 32768, dump);
                fclose(dump);
            }
        }
        return 0;
    }
    print_record("spawn", render(&probe, 228, 196, 192, 0, 0, 0xff));
    print_record("stairs", render(&probe, 141, 148, 128, 0, 0, 0xff));
    print_record("landing", render(&probe, 111, 148, 0, 0, -10, 0xff));
    /* Endpoint exactly on the angular bin beside a near-collinear diagonal. */
    print_record("diagonal", render(&probe, 313, 11, 122, 0, 2, 0xff));
    print_record("armory", render(&probe, 57, 150, 4, 0, 0, 0xff));
    fflush(stdout);
    unsigned long long prior = 0, data = 0, count = 0, cycles = 0, rows = 0, mismatches = 0,
                       over74 = 0, over76 = 0;
    record slow = {0}, wide = {0}, deep = {0};
#pragma omp parallel reduction(+ : count, prior, data, cycles, mismatches, over74, over76)
    {
        bus a, b;
        record worst = {0}, many = {0}, visits = {0};
#pragma omp for schedule(dynamic)
        for (int y = step / 2; y < 352; y += step) {
            for (int x = step / 2; x < 576; x += step) {
                if (walk_cell(prg, x, y) == 255)
                    continue;
                unsigned room = initial[0].mem[0x520 + walk_cell(prg, x, y)];
                if (getenv("BALCONY") && room != 29 && room != 32)
                    continue;
                for (int variant = 0; variant < 2; variant++) {
                    for (int t = 0; t < 256; t += turn) {
                        int yaw = (t + ((x + 3 * y) % turn)) & 255;
                        int pitch =
                            getenv("LEVEL") ? 0 : (x * 7 + 3 * y + variant + 2 * t) % 21 - 10;
                        if (getenv("ACTUATORS")) {
                            yaw = (t + ((x * 37 + 73 * y + 7 * variant + t / turn) % turn)) & 255;
                            pitch = (x * 13 + 29 * y + 3 * variant + 5 * t) % 21 - 10;
                        }
                        switchrun(0);
                        record r = render(&a, x, y, yaw, variant, pitch, 0xff);
                        if (both) {
                            switchrun(1);
                            record y0 = render(&b, x, y, yaw, variant, pitch, 0x00);
                            prior += y0.cycles;
                            int page = a.mem[0x6c0] << 8;
                            int off = 64 * (yaw & 1);
                            int d =
                                lights
                                    ? actors_differ(&a, &b, page)
                                    : memcmp(a.mem + 0x6f00 + off, b.mem + 0x6f00 + off, 28) ||
                                          memcmp(a.mem + 0x6f20 + off, b.mem + 0x6f20 + off, 28) ||
                                          memcmp(a.mem + page, b.mem + page, 256) ||
                                          memcmp(a.mem + 0x68, b.mem + 0x68, 8);
                            d = d || memcmp(a.mem + 0x5f4, b.mem + 0x5f4, 10) ||
                                a.mem[0x42] != b.mem[0x42] || a.mem[0xab] != b.mem[0xab];
                            if (d && data++ < 5)
                                fprintf(stderr, "state diff at %d,%d yaw %d pitch %d world %d\n", x,
                                        y, yaw, pitch, variant);
                            if (getenv("CSV")) {
                                unsigned *q = r.stages;
                                printf("%u,%u,%u,%u,%u,%d,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u\n", x, y,
                                       room, variant, yaw, pitch, r.cycles, y0.cycles, q[1] - q[0],
                                       q[2] - q[1], q[3] - q[2], q[4] - q[3], r.cycles - q[4],
                                       r.spans, r.visits, d);
                            }
                            const unsigned char *ta = lights ? a.surfaces : a.mem + 0x7000;
                            const unsigned char *tb = lights ? b.surfaces : b.mem + 0x7000;
                            for (int i = 0; i < 2048; i++)
                                if (a.written[i] && (lights ? material[ta[i]] : ta[i]) != tb[i]) {
                                    if (mismatches++ < 4)
                                        fprintf(stderr,
                                                "diff at %d,%d %d %d col %d y %d: %x != %x\n", x, y,
                                                yaw, pitch, i / 128 + 16 * ((i / 32) % 2), i % 32,
                                                ta[i], tb[i]);
                                    break;
                                }
                        }
                        if (r.cycles > worst.cycles)
                            worst = r;
                        if (r.spans > many.spans)
                            many = r;
                        if (r.visits > visits.visits)
                            visits = r;
                        count++;
                        cycles += r.cycles;
                        over74 += r.cycles > 74000;
                        over76 += r.cycles > 76000;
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
    if (lights)
        puts("Compared pre-lighting surfaces and actor placement, including target and use.");
    printf("Baseline %llu mean. %s mismatches %llu\n", prior / count,
           lights ? "Actor/interaction" : "Attribute/actor/HUD/interaction", data);
    printf("Tile mismatch %llu, over 74k %llu, over 76k %llu\n", mismatches, over74, over76);
    print_record("slowest", slow);
    print_record("most strips", wide);
    print_record("most pieces", deep);
    return mismatches != 0 || data != 0;
}
