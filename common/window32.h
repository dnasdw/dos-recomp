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

static int presented_mode = -1;
static int mouse_buttons;
static SDL_Point mouse_anchor, mouse_target;
static SDL_Rect mouse_range;
static bool warp_pending, mouse_warped;

static void position_mouse(void) {
    // When switching video modes the old viewport may still be on screen.
    warp_pending = presented_mode != dos32_video_mode();
    if (warp_pending)
        return;
    SDL_Point size = dos_frame_size();
    // Mode 13h has 640 horizontal driver units for 320 pixels.
    int w = mouse_range.w ? mouse_range.w : (presented_mode == 0x13 ? 640 : size.x);
    int h = mouse_range.h ? mouse_range.h : size.y;
    int px = (mouse_target.x - mouse_range.x) * size.x / w;
    int py = (mouse_target.y - mouse_range.y) * size.y / h;
    mouse_warped = dos_warp_mouse(px, py, &mouse_anchor);
}

// Observe INT 33h after the port's own services, leaving the DOS/4GW driver
// in charge of the guest position, button state, mickeys and callbacks.
static int window_service(int n, dos32_regs *r) {
    if (service(n, r))
        return 1;
    if (n != 0x33 || script || !window)
        return 0;
    int x = (Sint16)r->ecx, y = (Sint16)r->edx;
    switch ((Uint16)r->eax) {
    case 0:
    case 0x21:
        mouse_range = (SDL_Rect){0};
        warp_pending = mouse_warped = false;
        break;
    case 4:
        // A retrace can submit an absolute sample before the driver polls it.
        // Keep the buttons but cancel that position before AX=04h takes effect.
        dos32_mouse_move(0, 0, mouse_buttons);
        mouse_target = (SDL_Point){x, y};
        position_mouse();
        break;
    case 7:
        mouse_range.x = SDL_min(x, y);
        mouse_range.w = SDL_abs(y - x) + 1;
        break;
    case 8:
        mouse_range.y = SDL_min(x, y);
        mouse_range.h = SDL_abs(y - x) + 1;
        break;
    }
    return 0;
}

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
    if (presented_mode != dos32_video_mode()) {
        presented_mode = dos32_video_mode();
        mouse_warped = false;
        if (warp_pending)
            position_mouse();
    }
}

static void frame(void) {
    ++tick;
    mix_frame();
    if (script) {
        replay();
        return;
    }
    present(false);
    SDL_Event e;
    while (SDL_PollEvent(&e)) {
        if (e.type == SDL_EVENT_WINDOW_MOUSE_LEAVE || e.type == SDL_EVENT_WINDOW_RESIZED)
            mouse_warped = false;
        if (e.type == SDL_EVENT_QUIT || e.type == SDL_EVENT_WINDOW_CLOSE_REQUESTED)
            dos32_quit = 1;
        if (e.type == SDL_EVENT_WINDOW_FOCUS_LOST) {
            warp_pending = mouse_warped = false;
            mouse_buttons = 0;
            dos32_mouse_move(0, 0, 0);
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
    if (!warp_pending && SDL_GetMouseFocus() == window && SDL_GetKeyboardFocus() == window &&
        dos_window_point(x, y, &p)) {
        mouse_buttons = (b & SDL_BUTTON_LMASK ? 1 : 0) | (b & SDL_BUTTON_RMASK ? 2 : 0);
        if (mouse_warped) {
            // Absolute polling would undo AX=04h even on a stationary click.
            dos32_mouse_move(p.x - mouse_anchor.x, p.y - mouse_anchor.y, mouse_buttons);
            mouse_anchor = p;
        } else {
            dos32_mouse(p.x, p.y, mouse_buttons);
        }
    }
}
