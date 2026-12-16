static void queue_key(int code) {
    if (last - first < 256)
        keys[last++ & 255] = code;
}
static void mouse_input(int x, int y, int state) {
#ifdef DOS_MOUSE_CURSOR
    x = SDL_clamp(x, mouse_left / MOUSE_SCALE, mouse_right / MOUSE_SCALE);
    y = SDL_clamp(y, mouse_top / MOUSE_SCALE, mouse_bottom / MOUSE_SCALE);
#endif
    if (mx != x * MOUSE_SCALE || my != y * MOUSE_SCALE)
        events |= 1;
    mouse_dx += x * MOUSE_SCALE - mx;
    mouse_dy += y * MOUSE_SCALE - my;
    mx = x * MOUSE_SCALE;
    my = y * MOUSE_SCALE;
    for (int i = 0; i < 2; ++i) {
        if ((buttons ^ state) & (1 << i)) {
            unsigned edge = !(state & (1 << i));
            mouse_changes[edge][i].count++;
            mouse_changes[edge][i].x = mx;
            mouse_changes[edge][i].y = my;
        }
    }
    if ((buttons ^ state) & 1)
        events |= (state & 1) ? 2 : 4;
    if ((buttons ^ state) & 2)
        events |= (state & 2) ? 8 : 16;
    buttons = state;
}
static SDL_Renderer *renderer;
static SDL_Texture *texture;
static bool pressed[128], paused, touching;
static Uint64 touch_release, escape_release;
static SDL_FingerID finger;
static Uint64 previous, next_frame, touch_start;

// Convert USB physical key positions to DOS set 1 make codes.
static int scan_code(SDL_Scancode key) {
    static const uint8_t codes[] = {
        0,  0,  0,  0,  30, 48, 46, 32, 18, 33, 34, 35, 23, 36, 37, 38, 50, 49, 24, 25,
        16, 19, 31, 20, 22, 47, 17, 45, 21, 44, 2,  3,  4,  5,  6,  7,  8,  9,  10, 11,
        28, 1,  14, 15, 57, 12, 13, 26, 27, 43, 43, 39, 40, 41, 51, 52, 53, 58, 59, 60,
        61, 62, 63, 64, 65, 66, 67, 68, 87, 88, 0,  70, 0,  82, 71, 73, 83, 79, 81, 77,
        75, 80, 72, 69, 53, 55, 74, 78, 28, 79, 80, 81, 75, 76, 77, 71, 72, 73, 82, 83};
    switch (key) {
    case SDL_SCANCODE_AC_BACK:
        return 1;
    case SDL_SCANCODE_LCTRL:
    case SDL_SCANCODE_RCTRL:
        return 29;
    case SDL_SCANCODE_LSHIFT:
        return 42;
    case SDL_SCANCODE_RSHIFT:
        return 54;
    case SDL_SCANCODE_LALT:
    case SDL_SCANCODE_RALT:
        return 56;
    default:
        return (unsigned)key < SDL_arraysize(codes) ? codes[key] : 0;
    }
}

static void deliver(int state) {
    mouse_input(mx / MOUSE_SCALE, my / MOUSE_SCALE, state);
    // Don't merge make/break when both arrive within a single frame.
    if ((events & mouse_mask & 30) && (cpu.flags & FLAG_IF))
        callback(0);
}

static void point(float x, float y) {
    float u, v;
    if (SDL_RenderCoordinatesFromWindow(renderer, x, y, &u, &v))
        mouse_input(SDL_clamp((int)u, 0, SCREEN_WIDTH - 1),
                    SDL_clamp((int)v, 0, SCREEN_HEIGHT - 1), buttons);
}

SDL_AppResult SDL_AppEvent(void *state, SDL_Event *e) {
    switch (e->type) {
    case SDL_EVENT_QUIT:
    case SDL_EVENT_WINDOW_CLOSE_REQUESTED:
        return SDL_APP_SUCCESS;
    case SDL_EVENT_WINDOW_MINIMIZED:
        paused = true;
        break;
    case SDL_EVENT_WINDOW_RESTORED:
        previous = SDL_GetTicks();
        paused = false;
        break;
    case SDL_EVENT_WINDOW_FOCUS_LOST:
        for (int n = 0; n < 128; ++n)
            if (pressed[n]) {
                pressed[n] = false;
                queue_key(n + 128);
            }
        if (escape_release) {
            queue_key(129);
            escape_release = 0;
        }
        touching = false;
        touch_release = 0;
        deliver(0);
        break;
    case SDL_EVENT_KEY_DOWN:
    case SDL_EVENT_KEY_UP: {
        int code = scan_code(e->key.scancode);
        if (code == 87 || (code == 28 && (e->key.mod & SDL_KMOD_ALT))) {
            if (e->key.down && !e->key.repeat)
                SDL_SetWindowFullscreen(window,
                                        !(SDL_GetWindowFlags(window) & SDL_WINDOW_FULLSCREEN));
#ifdef BIOS_KEYBOARD
        } else if (code && e->key.down && e->key.repeat) {
            queue_key(code);
#endif
        } else if (code && pressed[code] != e->key.down) {
            pressed[code] = e->key.down;
            queue_key(code + (e->key.down ? 0 : 128));
        }
        break;
    }
    case SDL_EVENT_MOUSE_MOTION:
        point(e->motion.x, e->motion.y);
        break;
    case SDL_EVENT_MOUSE_BUTTON_DOWN:
    case SDL_EVENT_MOUSE_BUTTON_UP: {
        // INT 33h/04h may have repositioned the cursor since the last move.
        int bit = e->button.button == SDL_BUTTON_LEFT    ? 1
                  : e->button.button == SDL_BUTTON_RIGHT ? 2
                                                         : 0;
        deliver(e->button.down ? buttons | bit : buttons & ~bit);
        break;
    }
    case SDL_EVENT_FINGER_DOWN:
    case SDL_EVENT_FINGER_MOTION:
    case SDL_EVENT_FINGER_UP:
    case SDL_EVENT_FINGER_CANCELED: {
        if (e->type == SDL_EVENT_FINGER_DOWN) {
            if (touch_release) {
                deliver(0);
                touch_release = 0;
            }
            if (touching) {
                touching = false;
                // Let the DOS polling loop observe Escape before its break code.
                if (!escape_release)
                    queue_key(1);
                escape_release = SDL_GetTicks() + 100;
                break;
            }
            touching = true;
            finger = e->tfinger.fingerID;
            touch_start = SDL_GetTicks();
        }
        if (!touching || finger != e->tfinger.fingerID)
            break;
        int w, h;
        SDL_GetWindowSize(window, &w, &h);
        point(e->tfinger.x * w, e->tfinger.y * h);
        if (e->type == SDL_EVENT_FINGER_UP) {
            deliver(SDL_GetTicks() - touch_start >= 500 ? 2 : 1);
            touch_release = SDL_GetTicks() + 100;
            touching = false;
        } else if (e->type == SDL_EVENT_FINGER_CANCELED)
            touching = false;
        break;
    }
    }
    return SDL_APP_CONTINUE;
}

static void open_window(int scale) {
    SDL_WindowFlags flags = SDL_WINDOW_RESIZABLE;
    int width = SCREEN_WIDTH, height = SCREEN_HEIGHT;
#if defined(SDL_PLATFORM_ANDROID) || defined(SDL_PLATFORM_IOS)
    SDL_SetHint(SDL_HINT_ORIENTATIONS, "LandscapeLeft LandscapeRight");
    flags = SDL_WINDOW_FULLSCREEN;
#elif !defined(__EMSCRIPTEN__)
    SDL_Rect area;
    if (!scale && SDL_GetDisplayUsableBounds(SDL_GetPrimaryDisplay(), &area)) {
        // Reserve space for window decorations before capping the client height.
        int max_height = SDL_min(1080, area.h - 48);
        scale = SDL_min((area.w - 16) / width, max_height / height);
        if (scale < 1) {
            // Let SDL letterbox the image if even the native size won't fit.
            width = SDL_min(width, area.w);
            height = SDL_min(height, area.h);
        }
    }
#endif
    scale = SDL_max(1, scale);
    if (!SDL_CreateWindowAndRenderer(GAME_TITLE, width * scale, height * scale, flags,
                                     &window, &renderer))
        fail("Window creation failed: %s", SDL_GetError());
#ifdef SETUP_WINDOW
    extern void SETUP_WINDOW(SDL_Window *window);
    SETUP_WINDOW(window);
#endif
    texture = SDL_CreateTexture(renderer, SDL_PIXELFORMAT_XRGB8888, SDL_TEXTUREACCESS_STREAMING,
                                SCREEN_WIDTH, SCREEN_HEIGHT);
    if (!texture || !SDL_SetTextureScaleMode(texture, SDL_SCALEMODE_NEAREST) ||
        !SDL_SetRenderLogicalPresentation(renderer, SCREEN_WIDTH, SCREEN_HEIGHT,
                                          SDL_LOGICAL_PRESENTATION_LETTERBOX))
        fail("Renderer setup failed: %s", SDL_GetError());
    SDL_HideCursor();
    previous = SDL_GetTicks();
}

SDL_AppResult SDL_AppIterate(void *state) {
    Uint64 now = SDL_GetTicks();
    if (paused || now == previous) {
#ifndef __EMSCRIPTEN__
        SDL_Delay(paused ? 16 : 1);
#endif
        return SDL_APP_CONTINUE;
    }
    if (escape_release && now >= escape_release) {
        queue_key(129);
        escape_release = 0;
    }
    if (touch_release && now >= touch_release) {
        deliver(0);
        touch_release = 0;
    }
    // Drop the backlog after sleep, resize or a breakpoint.
    Uint64 ms = now - previous;
    if (ms > 250)
        ms = 1;
    else if (ms > 50)
        ms = 50;
    previous = now;
    for (unsigned i = 0; i < ms && !quit; ++i)
        run_ms();
    if (now >= next_frame) {
        render();
        SDL_UpdateTexture(texture, NULL, pixels, sizeof pixels[0]);
        SDL_RenderClear(renderer);
        SDL_RenderTexture(renderer, texture, NULL, NULL);
        SDL_RenderPresent(renderer);
        next_frame = now + 16;
    }
    return quit ? SDL_APP_SUCCESS : SDL_APP_CONTINUE;
}
