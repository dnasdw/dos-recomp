#pragma once
#include "display.h"
#include "scancode.h"
#include <limits.h>

static SDL_Window *window;
static int tick;
static bool pressed[128];
static FILE *script, *trace;
extern const char notices[];

static void replay(void);

static void present(bool dump) {
    static uint32_t pixels[FRAME_WIDTH * FRAME_HEIGHT];
    int w, h;
    if (!dos32_frame(pixels, FRAME_WIDTH, FRAME_HEIGHT, &w, &h))
        return;
    if (dump) {
        char name[32];
        snprintf(name, sizeof name, "frame%d.bmp", tick);
        SDL_Surface *s = SDL_CreateSurfaceFrom(w, h, SDL_PIXELFORMAT_XRGB8888, pixels, w * 4);
        if (!s || !SDL_SaveBMP_IO(s, game_file(name, "wb"), true))
            fail("%s", SDL_GetError());
        SDL_DestroySurface(s);
        return;
    }
    if (!dos_present(pixels, w, h))
        fail("Presentation failed: %s", SDL_GetError());
}

static void frame(void) {
    ++tick;
    mix_frame();
    if (script) {
        replay();
        return;
    }
    SDL_Event e;
    while (SDL_PollEvent(&e)) {
        if (e.type == SDL_EVENT_QUIT || e.type == SDL_EVENT_WINDOW_CLOSE_REQUESTED)
            dos32_quit = 1;
        if (e.type == SDL_EVENT_WINDOW_FOCUS_LOST) {
            for (int i = 1; i < 128; i++) {
                if (pressed[i])
                    dos32_key(i, 0);
                pressed[i] = false;
            }
        }
        if (e.type == SDL_EVENT_KEY_DOWN || e.type == SDL_EVENT_KEY_UP) {
            int sc = scan_code(e.key.scancode);
            if (sc == 87 || (sc == 28 && (e.key.mod & SDL_KMOD_ALT))) {
                if (e.key.down && !e.key.repeat)
                    SDL_SetWindowFullscreen(window,
                                            !(SDL_GetWindowFlags(window) & SDL_WINDOW_FULLSCREEN));
            } else if (sc && pressed[sc] != e.key.down) {
                pressed[sc] = e.key.down;
                dos32_key(sc, e.key.down);
            }
        }
    }
    float x, y;
    Uint32 b = SDL_GetMouseState(&x, &y);
    SDL_Point p;
    if (dos_window_point(x, y, &p))
        dos32_mouse(p.x, p.y, (b & SDL_BUTTON_LMASK ? 1 : 0) | (b & SDL_BUTTON_RMASK ? 2 : 0));
    present(false);
}
