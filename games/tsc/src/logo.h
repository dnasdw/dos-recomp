// T-TIME.EXE uses VESA mode 101h. The outer loop at 02F1h plays
// five rotations, then slides the two captions in from opposite edges.
static void save_picture(const char *name, uint32_t pixels[480][640]) {
    SDL_Surface *s = SDL_CreateSurfaceFrom(640, 480, SDL_PIXELFORMAT_XRGB8888, pixels, 640 * 4);
    if (!s || !SDL_SaveBMP_IO(s, game_file(name, "wb"), true))
        fail("Cannot save %s", name);
    SDL_DestroySurface(s);
}

static void draw_logo(uint32_t pixels[480][640], const uint32_t *palette, int n, int x, int y) {
    int w = n < 30 ? 78 : 197, h = n < 30 ? 73 : n == 30 ? 29 : 16;
    for (int j = 0; j < h; ++j)
        for (int i = SDL_max(0, -x); i < w && x + i < 640; ++i)
            pixels[y + j][x + i] = palette[sprites[n][j * w + i]];
}

static bool publisher_logo(void) {
    static uint32_t pixels[480][640];
    uint32_t palette[256] = {0};
    for (int i = 0; i < 256; ++i)
        for (int j = 0; j < 3; ++j)
            palette[i] = (palette[i] << 8) | (publisher_palette[3 * i + j] & 252);
    uint64_t next = SDL_GetTicks();
    for (int f = 0; f <= 568; ++f) {
        int a = SDL_min(209, -197 + 2 * (f - 150));
        int b = 639 - 2 * (f - 354);
        draw_logo(pixels, palette, f < 150 ? f % 30 : 29, 269, 158);
        if (f >= 150)
            draw_logo(pixels, palette, 30, a, 231);
        if (f >= 354)
            draw_logo(pixels, palette, 31, b, 261);
        if (script) {
            if (f == 568)
                save_picture("publisher.bmp", pixels);
            continue;
        }
        // 0873h is a calibrated DOS delay loop. Keep the millisecond
        // schedule even when several caption positions fit in a refresh.
        next += f < 150 ? 33 + SDL_max(0, f - 60) / 2 :
                f < 354 ? SDL_max(2, a - 168) : SDL_max(2, 252 - b);
        if (f == 568)
            next += 3000;
        if (SDL_GetTicks() >= next)
            continue;
        if (!dos_present(pixels, 640, 480))
            fail("Publisher display failed");
        while (SDL_GetTicks() < next) {
            SDL_Event event;
            while (SDL_PollEvent(&event)) {
                if (event.type == SDL_EVENT_QUIT || event.type == SDL_EVENT_WINDOW_CLOSE_REQUESTED)
                    return false;
                if (event.type == SDL_EVENT_KEY_DOWN || event.type == SDL_EVENT_MOUSE_BUTTON_DOWN)
                    return true;
            }
            SDL_Delay(1);
        }
    }
    return true;
}
