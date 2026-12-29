/* Exhaustive host-side check of the angular traversal. Read the compiled
 * MMC3 tables, including the actual quantized log/atan data and the walk
 * atlas. Open doors recurse the furthest. Closing a door replaces the
 * remaining traversal on its interval with a single terminating span. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "atlas.h"

enum { NEXT = 256, FLAGS = 512, DEST = 768, CHILD = 1024 };
enum { W = 576, H = 352, Size = 8192, Verts = 512 };
static uint8_t prg[64 * Size];
static const uint8_t *table = prg + Size;
typedef struct {
    int x, y, tag;
    uint8_t d[Verts];
    int last[Verts];
} camera;
typedef struct {
    int next, left, right;
} task;
typedef struct {
    int cells, spans, stack, guard;
} stats;

static int endpoint(camera *c, int edge) {
    const uint8_t *p = prg + edge;
    int vertex = p[0] + 256 * (p[FLAGS] >> 7);
    assert(vertex < Verts);
    if (c->last[vertex] == c->tag)
        return c->d[vertex];
    int x = c->x - (table[vertex] + 256 * table[512 + vertex]);
    int y = c->y - (table[1024 + vertex] + 256 * table[1536 + vertex]);
    int a = table[0xf00 + table[0xb00 + y] - table[0xb00 + x]];
    if (x >= 0)
        a = 128 - a;
    if (y >= 0)
        a = -a;
    c->last[vertex] = c->tag;
    return c->d[vertex] = a;
}

static int check(camera *c, int cell, int yaw, int bound, stats *s) {
    const uint8_t *bearings = table + 0x1f00;
    const uint8_t *col = table + 0x1800;
    task stack[32];
    int root = (table[0x1900 + cell] + 256 * table[0x1a00 + cell]) - 0x8000;
    int edge = root, first = -1, min = 256;
    do {
        int d = (uint8_t)(endpoint(c, edge) - yaw - bearings[0] - 1);
        if (d < min) {
            min = d;
            first = edge;
        }
        edge = (edge & ~255) | prg[edge + NEXT];
    } while (edge != root);
    stack[0] = (task){first, 0, 32};
    int nt = 1, cells = 0, spans = 0, final = 0;
    while (nt) {
        task t = stack[--nt];
        edge = t.next;
        int left = t.left;
        if (++cells > 255)
            return 1;
        for (int guard = 1;; guard++) {
            if (guard > 12)
                return 2;
            if (s->guard < guard)
                s->guard = guard;
            const uint8_t *p = prg + edge;
            int a = (uint8_t)(endpoint(c, edge) - yaw);
            int delta = (uint8_t)(a - bearings[left]);
            if (delta && delta <= (cells == 1 ? bound : 128)) {
                int right = delta >= 55 || col[a] >= t.right ? t.right : col[a];
                if (right <= left)
                    return 3;
                if (p[DEST] == 255) {
                    final += right - left;
                    spans++;
                } else {
                    if (p[DEST] < 128)
                        spans++;
                    if (nt >= 32)
                        return 4;
                    int jump = p[CHILD] + 256 * (p[FLAGS] & 24);
                    if (jump < 0 || jump >= Size || (jump & 0x700))
                        return 5;
                    stack[nt++] = (task){jump, left, right};
                    if (s->stack < nt)
                        s->stack = nt;
                }
                left = right;
                if (left == t.right)
                    break;
            }
            edge = (edge & ~255) | p[NEXT];
        }
    }
    if (s->cells < cells)
        s->cells = cells;
    if (s->spans < spans)
        s->spans = spans;
    if (spans > 255 || final != 32)
        return 6;
    return 0;
}

int main(int argc, char **argv) {
    if (argc < 2 || argc > 3) {
        fprintf(stderr, "portal-check Nesdoom.nes [root-limit]\n");
        return 2;
    }
    int bound = argc == 3 ? atoi(argv[2]) : 129;
    FILE *f = fopen(argv[1], "rb");
    assert(f);
    fseek(f, 16, SEEK_SET);
    size_t n = fread(prg, 1, sizeof(prg), f);
    assert(n == sizeof(prg));
    fclose(f);
    int errors = 0, total = 0, columns = 0, pieces = 0, spans = 0, depth = 0, edges = 0;
#pragma omp parallel reduction(+ : total, columns) reduction(max : pieces, spans, depth, edges)
    {
        camera c = {0};
        stats s = {0};
#pragma omp for schedule(dynamic)
        for (int y = 0; y < H; y++)
            for (int x = 0; x < W; x++) {
                int cell = walk_cell(prg, x, y);
                if (cell == 255)
                    continue;
                c.x = x;
                c.y = y;
                c.tag++;
                for (int yaw = 0; yaw < 256; yaw++) {
                    total++;
                    int rc = check(&c, cell, yaw, bound, &s);
                    if (rc) {
#pragma omp critical
                        {
                            if (errors < 6)
                                fprintf(stderr, "error=%d x=%d y=%d cell=%d yaw=%d\n", rc, x, y,
                                        cell, yaw);
                            errors++;
                        }
                    } else
                        columns += 32;
                }
            }
        pieces = s.cells;
        spans = s.spans;
        depth = s.stack;
        edges = s.guard;
    }
    printf("limit %d poses %d resolved columns %d errors %d\n", bound, total, columns, errors);
    printf("peaks: pieces %d, spans %d, stack %d, edges %d\n", pieces, spans, depth, edges);
    return errors != 0;
}
