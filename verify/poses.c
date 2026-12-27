/* Optional CPU microbenchmark of the assembled renderer, separate from the
 * controller-only acceptance replays. No PPU, NMI, input or DMA is emulated
 * here. Synthetic poses deliberately include awkward positions near walls. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CHIPS_IMPL
#include "m6502.h"

static unsigned char rom[65536];
static unsigned label(const char *file, const char *key) {
    FILE *f = fopen(file, "r");
    assert(f);
    unsigned addr;
    char name[256];
    while (fscanf(f, "al %x %255s\n", &addr, name) == 2) {
        if (!strcmp(name, key)) {
            fclose(f);
            return addr;
        }
    }
    fprintf(stderr, "Missing label %s\n", key);
    exit(1);
}

static unsigned cycles(unsigned char *mem, unsigned pc, unsigned stop) {
    m6502_t cpu;
    m6502_init(&cpu, &(m6502_desc_t){.bcd_disabled = true});
    m6502_set_pc(&cpu, pc);
    m6502_set_s(&cpu, 0xff);
    uint64_t p = M6502_SYNC | M6502_RW;
    M6502_SET_ADDR(p, pc);
    M6502_SET_DATA(p, mem[pc]);
    for (unsigned n = 1; n <= 60000; n++) {
        p = m6502_tick(&cpu, p);
        unsigned addr = M6502_GET_ADDR(p);
        if (p & M6502_RW) {
            if ((p & M6502_SYNC) && addr == stop)
                return n;
            assert(addr < 2048 || addr >= 32768);
            M6502_SET_DATA(p, mem[addr]);
        } else {
            assert(addr < 2048);
            mem[addr] = M6502_GET_DATA(p);
        }
    }
    abort();
}

typedef struct {
    unsigned cycles, x, y, angle, doors;
} peak;
int main(int argc, char **argv) {
    if (argc != 5) {
        fprintf(stderr, "poses ROM LABELS stride-angle stride-fraction\n");
        return 1;
    }
    FILE *f = fopen(argv[1], "rb");
    assert(f);
    fseek(f, 16, SEEK_SET);
    size_t bytes = fread(rom + 32768, 1, 32768, f);
    assert(bytes == 32768);
    fclose(f);
    const unsigned world = label(argv[2], ".world");
    const unsigned a = label(argv[2], ".drawLeft"), b = label(argv[2], ".drawRight");
    const unsigned stop = label(argv[2], ".sendHalf");
    const int turn = atoi(argv[3]), step = atoi(argv[4]);
    assert(turn > 0 && turn <= 256 && step > 0 && step <= 8);
    // Calibration against Nestopia: the first phase 2->3 interval of a
    // neutral start excludes the phase 2 store and the JSR to sendHalf.
    unsigned char spawn[65536];
    memcpy(spawn, rom, sizeof(spawn));
    spawn[6] = 1;
    spawn[10] = 29;
    spawn[11] = 128;
    spawn[12] = 25;
    spawn[13] = 128;
    spawn[14] = 192;
    spawn[15] = 99;
    spawn[16] = 40;
    memset(spawn + 0x620, 1, 12);
    unsigned cal = cycles(spawn, a, stop);
    printf("spawn left %u cycles, phase 2 to 3 %u cycles\n", cal, cal - 11);
    fflush(stdout);
    unsigned count = 0, done = 0;
    peak maxima[2] = {0};
#pragma omp parallel reduction(+ : count)
    {
        unsigned char mem[65536];
        memcpy(mem, rom, sizeof(mem));
        peak worst[2] = {0};
#pragma omp for schedule(dynamic)
        for (int id = 0; id < 75 * 64; id++) {
            int cell = mem[world + id];
            if (cell >= 128 && cell < 192)
                continue;
            for (int u = step / 2; u < 8; u += step)
                for (int v = step / 2; v < 8; v += step)
                    for (int doors = (cell >= 192 ? 15 : 0); doors <= 15; doors += 15)
                        for (int yaw = 0; yaw < 256; yaw += turn) {
                            memset(mem, 0, 2048);
                            mem[6] = 1;
                            mem[10] = id / 64;
                            mem[11] = u * 32;
                            mem[12] = id % 64;
                            mem[13] = v * 32;
                            mem[14] = yaw;
                            // Keep every guard alive. Combine a moving weapon, damage
                            // portrait, hit indicator and the sprite restore on resume.
                            // This stresses expensive branches together even when a
                            // particular combination is impossible using a controller.
                            mem[15] = 95;
                            mem[0x7e] = 99;
                            mem[0x9d] = 255;
                            mem[16] = 40;
                            mem[18] = doors;
                            mem[19] = 11;
                            mem[0xa2] = 4;
                            mem[0x200 + 28] = 255;
                            memset(mem + 0x620, 1, 12);
                            count++;
                            for (int k = 0; k < 2; k++) {
                                unsigned n = cycles(mem, k ? b : a, stop);
                                assert(mem[23] == (k ? 32 : 17));
                                if (n > worst[k].cycles)
                                    worst[k] = (peak){n, id / 64 * 256 + u * 32,
                                                      id % 64 * 256 + v * 32, yaw, doors};
                            }
                        }
#pragma omp critical
            {
                if (++done % 100 == 0)
                    fprintf(stderr, "%u cells complete\n", done);
            }
        }
#pragma omp critical
        for (int k = 0; k < 2; k++)
            if (worst[k].cycles > maxima[k].cycles)
                maxima[k] = worst[k];
    }
    printf("%u synthetic poses\n", count);
    for (int k = 0; k < 2; k++) {
        peak w = maxima[k];
        printf("half %d max %u cycles at %u,%u yaw %u doors %u\n", k, w.cycles, w.x, w.y, w.angle,
               w.doors);
    }
}
