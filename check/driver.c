/* Input authoring only. The validation binaries use verify/headless.c
   unchanged and have no connection to this feedback controller. */
#define main verification_frontend
#include "../verify/headless.c"
#undef main
static uint8_t *data;
static const uint8_t *view;
static void skip_pixels(const void *p, unsigned w, unsigned h, size_t pitch) {
    (void)p;
    (void)w;
    (void)h;
    (void)pitch;
}
int open_cart(const char *path) {
    FILE *f = fopen(path, "rb");
    if (!f)
        return -1;
    fseek(f, 0, SEEK_END);
    long n = ftell(f);
    rewind(f);
    data = malloc(n);
    if (!data || fread(data, 1, n, f) != (size_t)n)
        return -2;
    fclose(f);
    retro_set_environment(env);
    retro_init();
    retro_set_video_refresh(skip_pixels);
    retro_set_audio_sample(au);
    retro_set_audio_sample_batch(batch);
    retro_set_input_poll(poll);
    retro_set_input_state(input);
    struct retro_game_info game = {path, data, n, NULL};
    if (!retro_load_game(&game))
        return -3;
    retro_set_controller_port_device(0, RETRO_DEVICE_JOYPAD);
    view = retro_get_memory_data(RETRO_MEMORY_SYSTEM_RAM);
    return view && retro_get_memory_size(RETRO_MEMORY_SYSTEM_RAM) >= 2048 ? 0 : -4;
}
void sample(unsigned key, uint8_t *copy) {
    pad = key;
    retro_run();
    memcpy(copy, view, 2048);
}
void close_cart(void) {
    retro_unload_game();
    retro_deinit();
    free(data);
}
