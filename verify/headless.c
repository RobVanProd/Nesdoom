/* Minimal libretro frontend for NES cores. Inputs are pad-only; RAM is read-only.
   Outputs actual core pixels and snapshots/trace. No host rendering of game objects. */
#include "libretro.h"
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static int top = 40, bottom = 168;
static FILE *audio, *rays;
static unsigned pad, frame, fmt, nvid, fw, fh;
static unsigned char *pixels;
enum { width = 256, height = 240 };
static bool env(unsigned c, void *d) {
    switch (c) {
    case RETRO_ENVIRONMENT_SET_PIXEL_FORMAT:
        fmt = *(enum retro_pixel_format *)d;
        return fmt == RETRO_PIXEL_FORMAT_XRGB8888 || fmt == RETRO_PIXEL_FORMAT_RGB565 ||
               fmt == RETRO_PIXEL_FORMAT_0RGB1555;
    case RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY:
    case RETRO_ENVIRONMENT_GET_SAVE_DIRECTORY:
        *(const char **)d = ".";
        return true;
    case RETRO_ENVIRONMENT_GET_VARIABLE: {
        struct retro_variable *v = d;
        v->value = NULL;
        return false;
    }
    case RETRO_ENVIRONMENT_GET_VARIABLE_UPDATE:
        *(bool *)d = false;
        return true;
    case RETRO_ENVIRONMENT_GET_CORE_OPTIONS_VERSION:
        *(unsigned *)d = 0;
        return true;
    case RETRO_ENVIRONMENT_GET_OVERSCAN:
        *(bool *)d = true;
        return true;
    case RETRO_ENVIRONMENT_SET_VARIABLES:
    case RETRO_ENVIRONMENT_SET_SUPPORT_NO_GAME:
    case RETRO_ENVIRONMENT_SET_INPUT_DESCRIPTORS:
    case RETRO_ENVIRONMENT_SET_CONTROLLER_INFO:
    case RETRO_ENVIRONMENT_SET_GEOMETRY:
    case RETRO_ENVIRONMENT_SET_SYSTEM_AV_INFO:
    case RETRO_ENVIRONMENT_SET_SERIALIZATION_QUIRKS:
        return true;
    case RETRO_ENVIRONMENT_GET_CAN_DUPE:
        *(bool *)d = true;
        return true;
    default:
        return false;
    }
}
static void vid(const void *p, unsigned w, unsigned h, size_t pitch) {
    fw = w;
    fh = h;
    nvid++;
    if (!p)
        return;
    const int sw = w < width ? w : width, sh = h < height ? h : height;
    for (int y = 0; y < sh; y++) {
        const uint32_t *src = (const uint32_t *)((const char *)p + y * pitch);
        uint8_t *dst = pixels + ((y + (height - sh) / 2) * width + (width - sw) / 2) * 3;
        for (int x = 0; x < sw; x++) {
            if (fmt == RETRO_PIXEL_FORMAT_XRGB8888) {
                uint32_t c = src[x];
                *dst++ = c >> 16;
                *dst++ = c >> 8;
                *dst++ = c;
            } else {
                uint16_t c = ((const uint16_t *)src)[x];
                int g = (fmt == RETRO_PIXEL_FORMAT_RGB565) ? 6 : 5;
                *dst++ = ((c >> (g + 5)) & 31) * 255 / 31;
                *dst++ = ((c >> 5) & ((1 << g) - 1)) * 255 / ((1 << g) - 1);
                *dst++ = (c & 31) * 255 / 31;
            }
        }
    }
}
static size_t batch(const int16_t *d, size_t n) {
    return audio ? fwrite(d, 2 * sizeof(*d), n, audio) : n;
}
static void au(int16_t l, int16_t r) {
    int16_t lr[] = {l, r};
    batch(lr, 1);
}
static void poll(void) {
}
static int16_t input(unsigned p, unsigned dev, unsigned i, unsigned id) {
    (void)i;
    if (p || dev != RETRO_DEVICE_JOYPAD)
        return 0;
    switch (id) {
    case RETRO_DEVICE_ID_JOYPAD_A:
        return !!(pad & 128);
    case RETRO_DEVICE_ID_JOYPAD_B:
        return !!(pad & 64);
    case RETRO_DEVICE_ID_JOYPAD_SELECT:
        return !!(pad & 32);
    case RETRO_DEVICE_ID_JOYPAD_START:
        return !!(pad & 16);
    case RETRO_DEVICE_ID_JOYPAD_UP:
        return !!(pad & 8);
    case RETRO_DEVICE_ID_JOYPAD_DOWN:
        return !!(pad & 4);
    case RETRO_DEVICE_ID_JOYPAD_LEFT:
        return !!(pad & 2);
    case RETRO_DEVICE_ID_JOYPAD_RIGHT:
        return !!(pad & 1);
    default:
        return 0;
    }
}
static uint64_t hash(const unsigned char *p, int n) {
    uint64_t h = 14695981039346656037ULL;
    while (n--)
        h = (h ^ *p++) * 1099511628211ULL;
    return h;
}
static uint64_t scenehash(void) {
    uint64_t h = 14695981039346656037ULL;
    int left = top <= 16 ? 105 : 108;
    for (int y = top; y < bottom; y++)
        for (int x = 0; x < 256; x++) {
            if (x >= left && x < 256 - left && y >= 94)
                continue;
            const uint8_t *p = pixels + 3 * (y * 256 + x);
            for (int j = 0; j < 3; j++)
                h = (h ^ p[j]) * 1099511628211ULL;
        }
    return h;
}

// Compare the common field of view at all signed X settings. Only
// unscroll the playfield. The rails and HUD must stay put.
// Omit the possible footprints of the reticle and the bobbing pistol.
static uint64_t alignedhash(int scroll) {
    if (scroll < -8 || scroll > 8)
        return 0;
    uint64_t h = 14695981039346656037ULL;
    for (int y = 0; y < height; y++)
        for (int x = 0; x < width; x++) {
            int dx = 0;
            if (y >= top && y < bottom && x >= 8 && x < 248) {
                if (x < 16 || x >= 240 || (y >= 100 && y < 116 && x >= 116 && x < 140) ||
                    (y >= (top == 8 ? 160 : 144) && x >= 96 && x < 164))
                    continue;
                dx = scroll;
            }
            const uint8_t *p = pixels + 3 * (y * width + x - dx);
            for (int j = 0; j < 3; j++)
                h = (h ^ p[j]) * 1099511628211ULL;
        }
    return h;
}

// Count all OAM entries that the PPU will consider, even transparent ones.
// Pass the actual DMA page. A sector view alternates between $0200 and $0700.
static unsigned sprite_peak(const uint8_t *oam, unsigned *line222) {
    unsigned counts[240] = {0}, peak = 0;
    for (int i = 0; i < 64; i++) {
        unsigned y = oam[4 * i] + 1;
        for (unsigned row = y; row < y + 16 && row < 240; row++) {
            if (++counts[row] > peak)
                peak = counts[row];
        }
    }
    *line222 = counts[222];
    return peak;
}
int main(int argc, char **argv) {
    if (argc < 5) {
        fprintf(stderr,
                "rom pad.bin trace.csv raw.rgb|-|no|last:file.rgb [stereo.s16 [rays.bin]]\n");
        return 2;
    }
    FILE *f = fopen(argv[1], "rb");
    if (!f)
        return 3;
    fseek(f, 0, SEEK_END);
    long n = ftell(f);
    rewind(f);
    if (n < 16)
        return 3;
    uint8_t *rom = malloc(n);
    if (!rom || fread(rom, 1, n, f) != (size_t)n)
        return 3;
    // Within this project only the two-page renderer uses vertical mirroring.
    if (rom[6] & 1) {
        top = 16;
        bottom = 192;
    }
    // Check the layout descriptor in unused reset-bank space. Older
    // builds and NROM do not have this descriptor.
    if (rom[6] == 0x41 && (n == 540688 || n == 589840 || n == 655376) &&
        !memcmp(rom + 16 + 0x7fff0, "VIEW", 4)) {
        top = rom[16 + 0x7fff4];
        bottom = rom[16 + 0x7fff5];
        if (top != 8 || (bottom != 208 && bottom != 192) || rom[16 + 0x7fff6] != 217 ||
            rom[16 + 0x7fff7] * 8 != bottom - top)
            return 3;
    }
    fclose(f);
    FILE *movie = fopen(argv[2], "rb");
    FILE *tr = fopen(argv[3], "w");
    bool last = !strncmp(argv[4], "last:", 5);
    FILE *raw = !strcmp(argv[4], "no")  ? NULL
                : !strcmp(argv[4], "-") ? stdout
                                        : fopen(argv[4] + (last ? 5 : 0), "wb");
    pixels = calloc(width * height, 3);
    if (argc > 5)
        audio = fopen(argv[5], "wb");
    if (argc > 6)
        rays = fopen(argv[6], "wb");
    if ((argc > 6 && !rays) || !movie || !tr || !pixels || (strcmp(argv[4], "no") && !raw) ||
        (argc > 5 && !audio)) {
        perror("opening replay or output");
        return 3;
    }
    retro_set_environment(env);
    // Mesen creates the video and input devices in retro_init().
    retro_init();
    retro_set_video_refresh(vid);
    retro_set_audio_sample(au);
    retro_set_audio_sample_batch(batch);
    retro_set_input_poll(poll);
    retro_set_input_state(input);
    struct retro_game_info game = {argv[1], rom, n, NULL};
    if (!retro_load_game(&game)) {
        fprintf(stderr, "load failed\n");
        return 4;
    }
    retro_set_controller_port_device(0, RETRO_DEVICE_JOYPAD);
    struct retro_system_info info;
    retro_get_system_info(&info);
    struct retro_system_av_info a;
    retro_get_system_av_info(&a);
    fprintf(stderr, "core NTSC=%d %.8f Hz output=%ux%u\n", retro_get_region() == RETRO_REGION_NTSC,
            a.timing.fps, a.geometry.base_width, a.geometry.base_height);
    const uint8_t *m = retro_get_memory_data(RETRO_MEMORY_SYSTEM_RAM);
    fprintf(stderr, "core=%s %s audio=%.1f Hz\n", info.library_name, info.library_version,
            a.timing.sample_rate);
    bool pal = (rom[7] & 12) == 8 && (rom[12] & 3) == 1;
    if (retro_get_region() != (pal ? RETRO_REGION_PAL : RETRO_REGION_NTSC)) {
        fprintf(stderr, "The region selected by the core does not match the cartridge.\n");
        return 5;
    }
    if (!m || retro_get_memory_size(RETRO_MEMORY_SYSTEM_RAM) < 2048)
        return 5;
    bool sectors = rom[6] == 0x41;
    fprintf(tr, "frame,pad,nmi,sim,pub,late,busy,mode,keys,x,y,yaw,hp,ammo,frags,doors,shots,"
                "blocks,rays,maxsteps,target,visible,missed,front,zone,peak_oam,line222,muted,"
                "paused,reticle,map_doors,full_"
                "hash,view_hash,ram_"
                "hash,scenery_hash");
    if (sectors)
        fprintf(
            tr,
            ",cell,sector,eye,feet,use,qx,qy,spans,visits,bad,fault,phase,mob_steps,velocity,reuse_"
            "count,"
            "pitch,armor,items,queue,irq,show_x,show_y,show_yaw,show_cell,show_sector,show_eye,"
            "show_feet,show_pitch,door_1,door_2,door_3,door_4,secret,lift,lift_stage,show_target,"
            "id0,z0,sx0,sy0,id1,z1,sx1,sy1,show_mode,show_map,show_hp,show_ammo,show_frags,show_"
            "doors,only_fx,games,scroll_x,aligned_hash,line218");
    fputc('\n', tr);
    int c;
    for (frame = 0; (c = fgetc(movie)) != EOF; frame++) {
        if (c == 255) {
            retro_reset();
            pad = 0;
        } else
            pad = c;
        unsigned oldv = nvid;
#ifdef TRACE_FRAME
        fprintf(stderr, "FRAME %u\n", frame);
#endif
        retro_run();
        if (nvid != oldv + 1)
            return 6;
        if (raw && !last && fwrite(pixels, 1, width * height * 3, raw) != width * height * 3)
            return 7;
        // Optional read-only trace for the companion ray diagram. Take
        // snapshots in the same callback order as the video and CSV.
        if (rays && (fwrite(m + 0x600, 1, 32, rays) != 32 || fwrite(m + 0x640, 1, 32, rays) != 32 ||
                     fwrite(m + 0x620, 1, 12, rays) != 12))
            return 7;
        unsigned line222;
        const uint8_t *oam = m + (sectors && m[0xfe] == 7 ? 0x700 : 0x200);
        unsigned peak = sprite_peak(oam, &line222);
        unsigned map_doors = 0;
        if (m[0xa1])
            for (int slot = 10; slot < 14; slot++)
                map_doors += oam[4 * slot] < 240;
        fprintf(
            tr,
            "%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%"
            "u,%u,%u,%u,%"
            "016" PRIx64 ",%016" PRIx64 ",%016" PRIx64 ",%016" PRIx64,
            frame, (unsigned)c, m[0] + 256 * m[0x48], m[1] + 256 * m[0x49], m[5] + 256 * m[0x4b],
            m[3], m[4], m[6], m[7], m[10] * 256 + m[11], m[12] * 256 + m[13], m[14], m[15], m[16],
            m[17], m[18], m[20], m[21], m[23], m[0x45], m[0x42], m[0x43], m[0x5c], m[0x57], m[0x86],
            peak, line222, m[0x9c], m[0xa1], oam[29], map_doors, hash(pixels, width * height * 3),
            hash(pixels + width * 3 * top, width * (bottom - top) * 3), hash(m, 2048), scenehash());
        if (sectors)
            fprintf(tr, ",%u,%u,%d,%d,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u", m[0xa6], m[0xa7],
                    ((int)m[0xa8] - 32) * 8, ((int)m[0xa9] - 32) * 8, m[0xab],
                    m[0xac] + 256 * m[0xad], m[0xae] + 256 * m[0xaf], m[0xb9], m[0xc7], m[0xc6],
                    m[0xf5], m[0x4a], m[0x5e0], m[0xeb], m[0x5d9]);
        if (sectors) {
            const uint8_t *v = m + 0x640 + 32 * (m[0x57] & 1);
            fprintf(tr, ",%d,%u,%u,%u,%u,%u,%u", (int8_t)m[0x6f1], m[0x5eb], m[0x5ea], m[0xff],
                    m[0x6f0], v[0] * 256 + v[1], v[2] * 256 + v[3]);
            for (unsigned j = 4; j < 32; j++) {
                bool z = j == 7 || j == 8 || (j >= 10 && j <= 15) || j == 19 || j == 23;
                fprintf(tr, ",%d", z ? (v[j] - 32) * 8 : j == 9 ? (int8_t)v[j] : v[j]);
            }
            fprintf(tr, ",%u,%u,%d,%016" PRIx64, m[0x6f9], m[0x4c], (int8_t)m[0x6d8],
                    alignedhash((int8_t)m[0x6d8]));
            unsigned line218 = 0;
            for (int i = 0; i < 64; i++)
                line218 += oam[4 * i] >= 202 && oam[4 * i] < 218;
            fprintf(tr, ",%u", line218);
        }
        fputc('\n', tr);
    }
    fprintf(stderr, "captured %u callbacks over %u frames (%ux%u)\n", nvid, frame, fw, fh);
    if (raw && last && fwrite(pixels, 1, width * height * 3, raw) != width * height * 3)
        return 7;
    retro_unload_game();
    retro_deinit();
    free(rom);
    free(pixels);
    fclose(movie);
    if (fclose(tr) || (audio && fclose(audio)) || (rays && fclose(rays)))
        return 7;
    if (raw && (raw == stdout ? fflush(raw) : fclose(raw)))
        return 7;
    return 0;
}
