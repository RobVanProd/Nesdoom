/* SPDX-License-Identifier: GPL-2.0-or-later
 * A small libretro host for the optional local player. Nestopia emulates the
 * console. Only the controller callback supplies input after power-on.
 */
#include "libretro.h"
#include <emscripten/emscripten.h>
#include <stdint.h>
#include <string.h>

#define EXPORT EMSCRIPTEN_KEEPALIVE

static uint8_t cartridge[16 + 512 * 1024 + 128 * 1024], rgba[240 * 256 * 4];
static int16_t sound[2048 * 2];
static size_t frames, pictures;
static unsigned pad, format;
static const uint8_t *ram;
static bool bad;

static bool environment(unsigned cmd, void *data) {
    switch (cmd) {
    case RETRO_ENVIRONMENT_SET_PIXEL_FORMAT:
        format = *(enum retro_pixel_format *) data;
        return format == RETRO_PIXEL_FORMAT_XRGB8888 || format == RETRO_PIXEL_FORMAT_RGB565 ||
               format == RETRO_PIXEL_FORMAT_0RGB1555;
    case RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY:
    case RETRO_ENVIRONMENT_GET_SAVE_DIRECTORY:
        *(const char **) data = ".";
        return true;
    case RETRO_ENVIRONMENT_GET_VARIABLE:
        ((struct retro_variable *) data)->value = NULL;
        return false;
    case RETRO_ENVIRONMENT_GET_VARIABLE_UPDATE:
        *(bool *) data = false;
        return true;
    case RETRO_ENVIRONMENT_GET_CORE_OPTIONS_VERSION:
        *(unsigned *) data = 0;
        return true;
    case RETRO_ENVIRONMENT_GET_OVERSCAN:
    case RETRO_ENVIRONMENT_GET_CAN_DUPE:
        *(bool *) data = true;
        return true;
    case RETRO_ENVIRONMENT_SET_VARIABLES:
    case RETRO_ENVIRONMENT_SET_SUPPORT_NO_GAME:
    case RETRO_ENVIRONMENT_SET_INPUT_DESCRIPTORS:
    case RETRO_ENVIRONMENT_SET_CONTROLLER_INFO:
    case RETRO_ENVIRONMENT_SET_GEOMETRY:
    case RETRO_ENVIRONMENT_SET_SYSTEM_AV_INFO:
    case RETRO_ENVIRONMENT_SET_SERIALIZATION_QUIRKS:
        return true;
    default:
        return false;
    }
}

static void video(const void *data, unsigned width, unsigned height, size_t pitch) {
    ++pictures;
    if (!data)
        return;
    if (width != 256 || height != 240) {
        bad = true;
        return;
    }
    uint8_t *dst = rgba;
    for (unsigned y = 0; y < height; y++) {
        const uint8_t *src = (const uint8_t *) data + pitch * y;
        for (unsigned x = 0; x < width; x++) {
            if (format == RETRO_PIXEL_FORMAT_XRGB8888) {
                uint32_t c = ((const uint32_t *) src)[x];
                *dst++ = c >> 16;
                *dst++ = c >> 8;
                *dst++ = c;
            } else {
                uint16_t c = ((const uint16_t *) src)[x];
                int g = format == RETRO_PIXEL_FORMAT_RGB565 ? 6 : 5;
                *dst++ = ((c >> (g + 5)) & 31) * 255 / 31;
                *dst++ = ((c >> 5) & ((1 << g) - 1)) * 255 / ((1 << g) - 1);
                *dst++ = (c & 31) * 255 / 31;
            }
            *dst++ = 255;
        }
    }
}

static size_t audio(const int16_t *data, size_t count) {
    if (frames + count > 2048) {
        bad = true;
        return 0;
    }
    memcpy(sound + frames * 2, data, count * 2 * sizeof(int16_t));
    frames += count;
    return count;
}

static void sample(int16_t left, int16_t right) {
    int16_t pair[] = {left, right};
    audio(pair, 1);
}

static void poll(void) {}

static int16_t input(unsigned port, unsigned device, unsigned index, unsigned id) {
    static const uint8_t mask[] = {
        [RETRO_DEVICE_ID_JOYPAD_A] = 0x80, [RETRO_DEVICE_ID_JOYPAD_B] = 0x40,
        [RETRO_DEVICE_ID_JOYPAD_SELECT] = 0x20, [RETRO_DEVICE_ID_JOYPAD_START] = 0x10,
        [RETRO_DEVICE_ID_JOYPAD_UP] = 8, [RETRO_DEVICE_ID_JOYPAD_DOWN] = 4,
        [RETRO_DEVICE_ID_JOYPAD_LEFT] = 2, [RETRO_DEVICE_ID_JOYPAD_RIGHT] = 1
    };
    return port == 0 && device == RETRO_DEVICE_JOYPAD && index == 0 && id < sizeof(mask) &&
           (pad & mask[id]) != 0;
}

EXPORT uint8_t *rom_buffer(void) { return cartridge; }
EXPORT uint8_t *picture(void) { return rgba; }
EXPORT int16_t *pcm(void) { return sound; }

EXPORT double boot(unsigned size) {
    if (ram || size > sizeof cartridge || memcmp(cartridge, "NES\032\040", 5) || cartridge[6] != 0x41 ||
        cartridge[7] != 8 || cartridge[12] != 0 ||
        (cartridge[5] != 2 && cartridge[5] != 8 && cartridge[5] != 16) ||
        size != 16 + 512 * 1024 + cartridge[5] * 8192)
        return 0;
    retro_set_environment(environment);
    retro_init();
    retro_set_video_refresh(video);
    retro_set_audio_sample(sample);
    retro_set_audio_sample_batch(audio);
    retro_set_input_poll(poll);
    retro_set_input_state(input);
    struct retro_game_info game = {"Mapper4.nes", cartridge, size, NULL};
    if (!retro_load_game(&game))
        return 0;
    retro_set_controller_port_device(0, RETRO_DEVICE_JOYPAD);
    struct retro_system_av_info av;
    retro_get_system_av_info(&av);
    if (retro_get_region() != RETRO_REGION_NTSC || av.timing.sample_rate != 48000 ||
        retro_get_memory_size(RETRO_MEMORY_SYSTEM_RAM) < 2048)
        return 0;
    ram = retro_get_memory_data(RETRO_MEMORY_SYSTEM_RAM);
    return ram ? av.timing.fps : 0;
}

EXPORT void shutdown_core(void) {
    if (ram) {
        retro_unload_game();
        retro_deinit();
        ram = NULL;
    }
}

EXPORT int frame(unsigned buttons) {
    if (!ram)
        return -1;
    pad = buttons & 255;
    frames = pictures = 0;
    retro_run();
    return bad || pictures != 1 ? -1 : (int) frames;
}

/* Snapshot the record of the nametable facing the TV, exactly as headless.c does.
 * Never use this to decide what inputs to supply. */
EXPORT int reading(unsigned id) {
    if (!ram)
        return -1;
    const uint8_t *view = ram + 0x640 + 32 * (ram[0x57] & 1);
    switch (id) {
    case 0: return ram[5] + 256 * ram[0x4b];
    case 1: return view[6];                     /* sector */
    case 2: return (view[7] - 32) * 8;          /* eye */
    case 3: return (view[10] - 32) * 8;         /* door */
    case 4: return view[30];                    /* kills */
    case 5: return ram[21];                     /* blocked attempts */
    case 6: return view[0] * 256 + view[1];
    case 7: return view[2] * 256 + view[3];
    case 8: return view[4];                     /* heading */
    case 9: return ram[0x5c] | ram[3] | ram[0xc6] | ram[0xf5];
    case 10: return (int8_t)view[9];           /* vertical look */
    case 11: return view[8] - 32;            /* floor in map units */
    case 12: return view[15];                /* elevator */
    case 13: return view[26];                /* mode */
    case 14: return view[27];                /* map */
    case 15: return view[28];                /* HP */
    case 16: return view[29];                /* ammo */
    case 17: return view[31];                /* interlocks */
    case 18: return ram[0x57] & 1;           /* visible nametable */
    case 19: return view[12];                /* relay or door */
    case 20: return view[13];                /* wave or door */
    case 21: return view[16];                /* lift phase */
    default: return -1;
    }
}
