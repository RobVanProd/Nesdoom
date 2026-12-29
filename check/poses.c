/* CPU-only test. Exercises the shipping draw pass in a 2A03 interpreter.
 * Injected viewpoints do not establish cadence. Use separate pad-only tests for that. */
#include <stdint.h>
#include <omp.h>
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CHIPS_IMPL
#include "m6502.h"

static unsigned char primary[64 * 8192], previous[64 * 8192];
static unsigned char *prg;
static int lighting, vault;
static unsigned warmup;
static unsigned char translate[256];
static int glow(unsigned i) {
    return (i >= 172 && i <= 202 && i % 4 != 3) || (i >= 234 && i <= 236);
}
static int dark(unsigned i) {
    return (i >= 124 && i <= 127) || (i >= 131 && i <= 134) || i == 137 || (i >= 139 && i <= 141);
}
#pragma omp threadprivate(prg)
typedef struct {
    unsigned char mem[32768], written[2048], tint[128], numbers[8];
    unsigned char bank[4], latch;
    unsigned stages[5], lit, shadow;
} bus;
static unsigned enter, stop;
#pragma omp threadprivate(enter, stop)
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
    for (unsigned n = 1; n <= 600000; n++) {
        p = m6502_tick(&cpu, p);
        unsigned addr = M6502_GET_ADDR(p);
        if (p & M6502_RW) {
            if (p & M6502_SYNC) {
                if (addr == end)
                    return n;
            }
            assert(addr < 2048 || addr >= 0x6000);
            M6502_SET_DATA(p, read8(b, addr));
        } else {
            unsigned char v = M6502_GET_DATA(p);
            if (addr < 0x8000) {
                assert(addr < 2048 || addr >= 0x6000);
                if (lighting && prg == primary && addr >= 0x7000 && addr < 0x7800 &&
                    b->bank[1] == 61 && entry == enter) {
                    const int prev = b->mem[addr], row = addr & 31, mid = b->mem[0xd4];
                    // Shadow or lamp, on an existing plane in the in-progress page.
                    // No door, step, lamp housing or other room data may be touched.
                    assert(b->written[addr - 0x7000] && (addr & 64) == b->mem[0xfc] && row < 25);
                    if (vault) {
                        if (v >= 240) {
                            assert(v <= 254 && prev == 237 && row < mid);
                        } else if (glow(v)) {
                            assert(prev == 238 && row > mid);
                        } else {
                            assert(dark(v) && (prev == 238 || glow(prev)));
                        }
                    } else {
                        assert(prev >= 144 && prev <= 240);
                        assert(glow(v) || dark(v));
                    }
                    assert(row != mid);
                    if (dark(v)) {
                        assert(row > mid);
                        b->shadow++;
                    } else {
                        assert((row < mid) == ((int8_t)b->mem[0x26] < mid));
                        b->lit++;
                    }
                }
                if (vault && entry == enter && addr >= 0x7000 && addr < 0x7800 &&
                    (b->bank[1] == 25 || b->bank[1] == 27)) {
                    const int row = addr & 31, mid = b->mem[0xd4];
                    int col = ((addr - 0x7000) >> 7) + ((addr & 32) ? 16 : 0);
                    assert((addr & 64) == b->mem[0xfc] && row < 23 && b->mem[0x380 + col] >= 128);
                    if (b->bank[1] == 25)
                        assert(row < mid && ((v >= 175 && v <= 207 && v % 4 == 3) ||
                                             (v >= 211 && v <= 233) || v == 239 || v == 255));
                    else
                        assert(row >= mid &&
                               ((v >= 144 && v <= 171) || (v >= 204 && v <= 206) ||
                                (v >= 208 && v <= 210)) &&
                               b->mem[0x588 + col] == 0);
                }
                b->mem[addr] = v;
                if (addr == 0x4a) {
                    int j = v == 3 ? 0 : v == 13 ? 1 : v == 12 ? 2 : v == 9 ? 3 : v == 10 ? 4 : -1;
                    if (j >= 0)
                        b->stages[j] = n;
                }
                if (addr >= 0x6f00 && addr < 0x6f80)
                    b->tint[addr - 0x6f00] = 1;
                if (addr >= 0x6c8 && addr < 0x6d0)
                    b->numbers[addr - 0x6c8] = 1;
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

static bus rooms[13];
static unsigned activate;
#pragma omp threadprivate(activate)
static unsigned entry[2], exitpc[2], lift[2];
static int compare;
static void select_rom(unsigned x) {
    prg = x ? previous : primary;
    enter = entry[x];
    stop = exitpc[x];
    activate = lift[x];
}
typedef struct {
    int x, y, a, p, z, gate, e, b;
} viewpoint;
typedef struct {
    unsigned t, geom, grid, wall, tint, spr, pass, lit, shadow;
    viewpoint v;
} result;
enum { DESCRIPTION_BYTES = 1283 + 2 + 8 + 3 };
static result draw(viewpoint v, unsigned char *picture) {
    bus b = rooms[v.b];
    unsigned char *m = b.mem;
    m[10] = v.x;
    m[12] = v.y;
    m[14] = v.a;
    m[0x6f1] = v.p;
    if (v.a & 1)
        for (int b = 1; b <= 12; b++)
            m[0x510 + b] = (b + v.y) & 1;
    if (m[0xee] > 2) {
        m[0xbc] = v.z;
        assert(execute(&b, activate, 0xbfff));
    }
    m[0xa9] = 32 + 4 * m[0x480 + v.y];
    m[0xa8] = 14 + m[0xa9];
    m[0xba] = v.gate;
    m[0xbb] = v.e;
    if (v.e) {
        int other = v.b + (v.e == 1 ? 1 : -1);
        m[0x71] = other;
        m[0x72] = rooms[other].mem[0x5f];
    }
    for (int k = 0; k < 2; k++)
        m[0x600a + k] = 4 * m[0x480 + m[0x6006 + k]];
    if (warmup && prg == primary) {
        // Enter with a previous origin, sample two adjacent directions,
        // then turn back. Some views subsequently open an interlock,
        // move vertically, change the relay or remain at rest.
        int shift = 1 + ((v.y ^ v.x) % 3);
        const int d = v.a % 2 ? shift : -shift;
        b.bank[1] = 58;
        m[0xbb] = 0;
        m[0xba] = 0;
        m[10] = v.x >= 6 ? v.x - 2 : v.x + 2;
        m[14] = v.a + d;
        assert(execute(&b, warmup, 0xbfff));
        m[10] = v.x;
        if (v.a % 9 == 0)
            m[0x510 + v.b] ^= 1;
        if (v.a % 11 == 0 && m[0xee] >= 3) {
            m[0xbc] = v.z ^ 12;
            b.bank[1] = 59;
            assert(execute(&b, activate, 0xbfff));
            b.bank[1] = 58;
            m[0xa9] = 32 + 4 * m[0x480 + v.y];
        }
        assert(execute(&b, warmup, 0xbfff));
        m[14] = v.a + (v.x % 7 ? 2 * d : 0);
        assert(execute(&b, warmup, 0xbfff));
        if (v.a % 9 == 0)
            m[0x510 + v.b] ^= 1;
        if (v.a % 11 == 0 && m[0xee] >= 3) {
            m[0xbc] = v.z;
            b.bank[1] = 59;
            assert(execute(&b, activate, 0xbfff));
            m[0xa9] = 32 + 4 * m[0x480 + v.y];
        }
        m[0xba] = v.gate;
        m[0xbb] = v.e;
        m[14] = v.a;
        // The intervening sprite pass is permitted to overwrite this scratch.
        memset(m + 0x18, 0x79, 0x28);
    }
    /* Exercise both DMA pages independently of both nametable buffers.
     * A visible or upload-in-progress page must survive unchanged. */
    m[0xfc] = ((v.y + v.a) & 1) * 64;
    const int visible = ((v.x + v.p) & 1) ? 7 : 2, pending = visible ^ 5;
    m[0xfe] = visible;
    memset(m + visible * 256, 0x35, 256);
    memset(m + pending * 256, 0x99, 256);
    m[0x5b5] = (v.x ^ v.a) & 31;
    m[0x13] = v.y % 5;
    m[0xa2] = (v.a % 5 == 0);
    m[0x523] = (v.a % 11 == 0);
    m[0x6010] = v.y % 13 == 0 ? 3 : 0;
    m[0x6011] = v.x % 13 == 0 ? 2 : 0;
    m[0xf] = 1 + (v.a % 99);
    m[0x10] = v.y % 61;
    m[0x11] = v.x % 73;
    unsigned n = execute(&b, enter, stop);
    unsigned *k = b.stages;
    int bad = 0;
    assert(m[0x6c0] == pending);
    for (int j = 0; j < 256; j++)
        assert(m[visible * 256 + j] == 0x35);
    for (int j = 0; j < 8; j++)
        assert(b.numbers[j]);
    for (int j = 0; j < 28; j++)
        assert(b.tint[m[0xfc] + j] && b.tint[m[0xfc] + 32 + j]);
    for (int i = 0; i < 32; i++)
        for (int j = 0; j < 25; j++)
            if (!b.written[128 * (i % 16) + 32 * (i / 16) + m[0xfc] + j]) {
                bad++;
                fprintf(stderr, "col%u row%u q%u wallY%u..%u steps%u\n", i, j, m[0x300 + i],
                        m[0x420 + i], m[0x340 + i], m[0x588 + i]);
            }
    if (!n || bad || !k[4] || m[0xf5] || m[0x34] > 224) {
        fprintf(stderr, "failure %d %d %d %d %d %d %d %d: cycles %u, missing %d\n", v.b, v.x, v.y,
                v.a, v.p, v.gate, v.e, v.z, n, bad);
        abort();
    }
    if (picture) {
        for (int i = 0; i < 32; i++) {
            const unsigned start = 128 * (i % 16) + 32 * (i / 16) + m[0xfc];
            memcpy(picture, m + 0x7000 + start, 25);
            picture += 25;
        }
        memcpy(picture, m + 0x6f00 + m[0xfc], 28);
        picture += 28;
        memcpy(picture, m + 0x6f20 + m[0xfc], 28);
        picture += 28;
        memcpy(picture, m + pending * 256, 256);
        picture += 256;
        *picture++ = m[0x42];
        *picture++ = m[0x43];
        memcpy(picture, m + 0x5f4, 8);
        picture += 8;
        memcpy(picture, m + 0x300, 64);
        picture += 64;
        memcpy(picture, m + 0x380, 32);
        picture += 32;
        memcpy(picture, m + 0x400, 32);
        picture += 32;
        memcpy(picture, m + 0x588, 32);
        picture += 32;
        *picture++ = m[0xe6];
        memcpy(picture, m + 0x5fc, 2);
        picture += 2;
        memcpy(picture, m + 0x6c8, 8);
        picture += 8;
        *picture++ = m[0x6c0];
        *picture++ = m[0xa6];
        *picture++ = m[0xac];
    }
    return (result){n,        k[0],    k[1] - k[0], k[2] - k[1], k[3] - k[2],
                    n - k[4], m[0xe6], b.lit,       b.shadow,    v};
}
static result render(viewpoint v) {
    unsigned char a[DESCRIPTION_BYTES], b[DESCRIPTION_BYTES];
    select_rom(0);
    result s = draw(v, compare ? a : NULL);
    if (compare) {
        select_rom(1);
        draw(v, b);
        for (unsigned j = 0; j < sizeof a; j++)
            if (a[j] != b[j]) {
                if (vault && lighting && j < 800 &&
                    ((b[j] == 237 && a[j] >= 240 && a[j] <= 254) ||
                     (b[j] == 238 && (glow(a[j]) || dark(a[j])))))
                    continue;
                if (lighting && !vault && j < 800 && b[j] >= 144 && b[j] <= 240 &&
                    (translate[b[j]] == a[j] || glow(a[j]) || dark(a[j])))
                    continue;
                fprintf(stderr, "Mismatch at byte %u, %u vs %u: pose %d %d %d %d %d %d %d %d\n", j,
                        a[j], b[j], v.b, v.x, v.y, v.a, v.p, v.gate, v.e, v.z);
                abort();
            }
    }
    return s;
}
static void desc(result v) {
    printf("peak %u (cast %u grid %u walls %u color %u sprites %u). %d %d %d %d %d %d %d %d, rays "
           "through %u\n",
           v.t, v.geom, v.grid, v.wall, v.tint, v.spr, v.v.b, v.v.x, v.v.y, v.v.a, v.v.p, v.v.gate,
           v.v.e, v.v.z, v.pass);
}
static unsigned mix(unsigned *seed) {
    *seed = *seed * 1664525 + 1013904223;
    return (*seed) >> 8;
}
static viewpoint sample(unsigned i, int group) {
    unsigned s = i * 3141592653u + 875u + group * 37u;
    int b = 1 + mix(&s) % 12;
    unsigned char *m = rooms[b].mem;
    int l = m[0x5f], lo = m[0x5d], hi = m[0x5e];
    int x = 4 + mix(&s) % (l - 8), y = lo + 4 + mix(&s) % (hi - lo - 8), a = mix(&s) % 256;
    int p = (int)(mix(&s) % 7) - 3, z = m[0xee] >= 3 ? 4 * (mix(&s) % 4) : 0;
    int gate = 0, e = 0;
    if (group == 1 || group == 2) {
        e = b == 1 ? 1 : b == 12 ? 2 : 1 + mix(&s) % 2;
        int d = mix(&s) % 31;
        gate = group == 2 ? 16 : 2 * (1 + mix(&s) % 7);
        if (gate < 14 && d < 4)
            d = 4;
        x = e == 1 ? l - 1 - d : d;
        y = d < 4 ? 40 + mix(&s) % 16 : 32 + mix(&s) % 32;
        a = ((e - 1) * 128 + mix(&s) % 95 - 47) & 255;
        p = (mix(&s) & 1) ? 3 : -3;
        z = 0;
    } else if (group == 3) {
        b = (int[]){1, 5, 9}[mix(&s) % 3];
        x = 4 + mix(&s) % (rooms[b].mem[0x5f] - 8);
        y = 4 + mix(&s) % 70;
        a = (129 + mix(&s) % 127) & 255;
        if (b == 5) {
            y = 95 - y;
            a = (a + 128) & 255;
        }
        p = (mix(&s) & 1) ? 3 : -3;
        z = 0;
    }
    /* All headings near the threshold or in the interlock. */
    if (group == 4 || group == 5) {
        int idx = i / 256;
        b = 1 + idx % 11 + (idx / 11) % 2;
        m = rooms[b].mem;
        l = m[0x5f];
        e = 1 + (idx / 11) % 2;
        a = i % 256;
        int d = group == 4 ? mix(&s) % 4 : 4 + mix(&s) % 30;
        gate = group == 4 ? 16 : 2 * (1 + mix(&s) % 8);
        x = e == 1 ? l - 1 - d : d;
        y = group == 4 ? 40 + mix(&s) % 16 : m[0x5d] + 4 + mix(&s) % (m[0x5e] - m[0x5d] - 8);
        p = (mix(&s) & 1) ? 3 : -3;
        z = m[0xee] >= 3 ? 4 * (mix(&s) % 4) : 0;
    }
    /* Walkers on stepped platforms and the ground beyond the stairwell. */
    if (group == 6 || group == 7) {
        b = (int[]){1, 5, 9}[(i / 256) % 3];
        m = rooms[b].mem;
        x = 4 + mix(&s) % (m[0x5f] - 8);
        y = group == 6 ? 4 + mix(&s) % 28 : 32 + mix(&s) % 39;
        a = i % 256;
        if (b == 5)
            y = 95 - y;
        p = mix(&s) & 1 ? 3 : -3;
        gate = e = z = 0;
    }
    /* A flat bay looking through the shutter toward stairs or a lift. */
    if (group == 8 || group == 9) {
        b = (int[]){2, 4, 6, 8, 10, 12}[mix(&s) % 6];
        m = rooms[b].mem;
        e = b == 12 ? 2 : 1 + mix(&s) % 2;
        int d = group == 8 ? 4 + mix(&s) % 10 : mix(&s) % 5;
        x = e == 1 ? m[0x5f] - 1 - d : d;
        a = ((e - 1) * 128 + mix(&s) % 55 - 27) & 255;
        y = 40 + mix(&s) % 16;
        gate = group == 8 ? 2 + 2 * (mix(&s) % 7) : 16;
        p = mix(&s) & 1 ? 3 : -3;
        z = 0;
    }
    return (viewpoint){x, y, a, p, z, gate, e, b};
}
int main(int argc, char **argv) {
    assert(argc >= 4);
    compare = (argc == 6);
    lighting = getenv("LIGHTING") != NULL;
    vault = getenv("VAULT") != NULL;
    if (getenv("ROTATE")) {
        assert(compare);
        warmup = address(argv[2], ".geometry");
    }
    for (int i = 0; i <= compare; i++) {
        prg = i ? previous : primary;
        const char *labels = argv[2 + 3 * i];
        FILE *f = fopen(argv[1 + 3 * i], "rb");
        assert(f && !fseek(f, 16, SEEK_SET) && fread(prg, 1, sizeof primary, f) == sizeof primary);
        fclose(f);
        entry[i] = address(labels, ".startDraw");
        exitpc[i] = address(labels, ".endDraw");
        lift[i] = address(labels, ".writeLift");
    }
    if (lighting && compare && !vault) {
        for (int i = 0; i < 2; i++) {
            const char *name = i ? ".roofCodes" : ".floorCodes";
            unsigned a = address(argv[2], name), b = address(argv[5], name);
            assert(a >= 0xc000 && b >= 0xc000);
            for (int j = 0; j < 256; j++) {
                int x = previous[62 * 8192 + b - 0xc000 + j],
                    y = primary[62 * 8192 + a - 0xc000 + j];
                assert(!translate[x] || translate[x] == y);
                translate[x] = y;
                if (x != y)
                    assert(glow(x) && y >= 144 && y <= 231 && !glow(y));
            }
        }
    }
    select_rom(0);
    for (int bay = 1; bay <= 12; bay++) {
        bus *b = &rooms[bay];
        b->bank[1] = 59;
        b->bank[2] = 62;
        b->bank[3] = 63;
        b->mem[6] = 1;
        b->mem[0xfe] = 7;
        assert(execute(b, address(argv[2], ".fresh"), 0xbfff));
        b->mem[0xa7] = bay;
        assert(execute(b, address(argv[2], ".enterRoom"), 0xbfff));
        b->mem[0x13] = 4;
    }
    if (argc == 11) {
        desc(render((viewpoint){atoi(argv[4]), atoi(argv[5]), atoi(argv[6]), atoi(argv[7]),
                                atoi(argv[10]), atoi(argv[8]), atoi(argv[9]), atoi(argv[3])}));
        return 0;
    }
    unsigned count = atoi(argv[3]);
    for (int group = (getenv("START_GROUP") ? atoi(getenv("START_GROUP")) : 0); group < 10;
         group++) {
        result worst = {0};
        unsigned over68 = 0, over72 = 0, over75 = 0;
        unsigned long long sum = 0, lit = 0, shadow = 0;
#pragma omp parallel reduction(+ : sum, over68, over72, over75, lit, shadow)
        {
            result high = {0};
#pragma omp for schedule(dynamic, 64)
            for (unsigned i = 0; i < count; i++) {
                result r = render(sample(i, group));
                if (r.t > high.t)
                    high = r;
                lit += r.lit;
                shadow += r.shadow;
                sum += r.t;
                over68 += r.t > 45500;
                over72 += r.t > 47500;
                over75 += r.t > 49000;
            }
#pragma omp critical
            if (high.t > worst.t)
                worst = high;
        }
        printf("group %d count %u mean %llu >45.5k %u >47.5k %u >49k %u\n", group, count,
               sum / count, over68, over72, over75);
        if (lighting)
            printf("light writes %llu shadow writes %llu\n", lit, shadow);
        desc(worst);
        fflush(stdout);
    }
    return 0;
}
