#include "display.h"
#include "shader.h"
#include <limits.h>

static SDL_Window *window;
static SDL_Renderer *renderer;
static SDL_Texture *texture;
static int width, height;

SDL_Point dos_window_size(int w, int h, int scale, const DosConfig *config, const SDL_Rect *area) {
    if (config->crt)
        h = w * 3 / 4;
    double factor = scale ? scale : config->scale;
    if (config->fullscreen || factor > INT_MAX / SDL_max(w, h))
        factor = 0;
    if (!factor && area) {
        // Leave room for window decorations and cap automatic scaling at 1080p.
        factor = SDL_min((area->w - 16) / w, SDL_min(1080, area->h - 48) / h);
        if (factor < 1) {
            w = SDL_min(w, area->w);
            h = SDL_min(h, area->h);
            factor = 1;
        }
    }
    if (!factor)
        factor = 1;
    return (SDL_Point){SDL_max(1, (int)(w * factor + 0.5)),
                       SDL_max(1, (int)(h * factor + 0.5))};
}

SDL_Rect dos_viewport(int w, int h, bool crt, int output_w, int output_h) {
    if (crt) {
        w = 4;
        h = 3;
    }
    int vw = SDL_min(output_w, (int)((Sint64)output_h * w / h));
    int vh = SDL_min(output_h, (int)((Sint64)output_w * h / w));
    return (SDL_Rect){(output_w - vw) / 2, (output_h - vh) / 2, vw, vh};
}

SDL_Window *dos_open_window(const char *title, int w, int h, int scale) {
    const DosConfig *config = dos_config();
    SDL_WindowFlags flags = SDL_WINDOW_RESIZABLE;
    SDL_Rect area, *bounds = NULL;
#if defined(SDL_PLATFORM_ANDROID) || defined(SDL_PLATFORM_IOS)
    SDL_SetHint(SDL_HINT_ORIENTATIONS, "LandscapeLeft LandscapeRight");
    flags = SDL_WINDOW_FULLSCREEN;
#elif !defined(__EMSCRIPTEN__)
    if (SDL_GetDisplayUsableBounds(SDL_GetPrimaryDisplay(), &area))
        bounds = &area;
    if (config->fullscreen)
        flags |= SDL_WINDOW_FULLSCREEN; // No display mode change.
#endif
    SDL_Point size = dos_window_size(w, h, scale, config, bounds);
#ifdef DOS_OPENGL
    if (*config->shader) {
        window = shader_open(title, size.x, size.y, flags, config->shader);
        if (!window)
            SDL_Log("Shader disabled: %s", SDL_GetError());
    }
#endif
    if (!window && !SDL_CreateWindowAndRenderer(title, size.x, size.y, flags, &window, &renderer))
        return NULL;
    width = w;
    height = h;
    // Repeated INT 33h recentring must not implicitly capture the pointer.
    SDL_SetHint(SDL_HINT_MOUSE_EMULATE_WARP_WITH_RELATIVE, "0");
    SDL_HideCursor();
    return window;
}

SDL_Point dos_frame_size(void) { return (SDL_Point){width, height}; }

// SDL mouse events and warps use window coordinates, renderers use output pixels.
static bool window_viewport(SDL_FRect *rect) {
    int w, h, pw, ph;
    if (!SDL_GetWindowSize(window, &w, &h) || !SDL_GetWindowSizeInPixels(window, &pw, &ph) ||
        w <= 0 || h <= 0)
        return false;
    SDL_Rect dst = dos_viewport(width, height, dos_config()->crt, pw, ph);
    if (dst.w <= 0 || dst.h <= 0)
        return false;
    *rect = (SDL_FRect){(float)dst.x * w / pw, (float)dst.y * h / ph,
                        (float)dst.w * w / pw, (float)dst.h * h / ph};
    return true;
}

static SDL_Point frame_point(SDL_FRect dst, float x, float y) {
    return (SDL_Point){SDL_clamp((int)((x - dst.x) * width / dst.w), 0, width - 1),
                       SDL_clamp((int)((y - dst.y) * height / dst.h), 0, height - 1)};
}

bool dos_window_point(float x, float y, SDL_Point *point) {
    SDL_FRect dst;
    if (!window_viewport(&dst))
        return false;
    *point = frame_point(dst, x, y);
    return true;
}

// Pick an integer near the pixel centre, resolving half-way ties toward
// the lower coordinate so even a 1:1 window maps back to the same pixel.
static int warp_axis(int pixel, int size, float start, float span) {
    float centre = start + (SDL_clamp(pixel, 0, size - 1) + 0.5f) * span / size;
    return SDL_clamp((int)SDL_ceilf(centre - 0.5f), 0, (int)SDL_ceilf(start + span) - 1);
}

bool dos_warp_mouse(int x, int y, SDL_Point *anchor) {
#if !defined(__EMSCRIPTEN__) && !defined(SDL_PLATFORM_ANDROID) && !defined(SDL_PLATFORM_IOS)
    SDL_FRect dst;
    if (!window || SDL_GetMouseFocus() != window || SDL_GetKeyboardFocus() != window ||
        !window_viewport(&dst))
        return false;
    int wx = warp_axis(x, width, dst.x, dst.w);
    int wy = warp_axis(y, height, dst.y, dst.h);
    SDL_WarpMouseInWindow(window, wx, wy);
    // At sub-native sizes the nearest reachable pixel can differ from (x,y).
    *anchor = frame_point(dst, wx, wy);
    return true;
#else
    return false;
#endif
}

bool dos_present(const void *pixels, int w, int h) {
    int pw, ph;
    if (!SDL_GetWindowSizeInPixels(window, &pw, &ph))
        return false;
    width = w;
    height = h;
    SDL_Rect dst = dos_viewport(w, h, dos_config()->crt, pw, ph);
    if (dst.w <= 0 || dst.h <= 0)
        return true;
#ifdef DOS_OPENGL
    if (!renderer) {
        if (shader_draw(pixels, w, h, dst, ph))
            return SDL_GL_SwapWindow(window);
        SDL_Log("Shader disabled: %s", SDL_GetError());
        shader_close();
        renderer = SDL_CreateRenderer(window, NULL);
        if (!renderer)
            return false;
    }
#endif
    if (!texture || texture->w != w || texture->h != h) {
        if (texture)
            SDL_DestroyTexture(texture);
        texture = SDL_CreateTexture(renderer, SDL_PIXELFORMAT_XRGB8888, SDL_TEXTUREACCESS_STREAMING,
                                    w, h);
        if (!texture || !SDL_SetTextureScaleMode(texture, SDL_SCALEMODE_NEAREST))
            return false;
    }
    SDL_FRect rect;
    SDL_RectToFRect(&dst, &rect);
    return SDL_UpdateTexture(texture, NULL, pixels, w * 4) && SDL_RenderClear(renderer) &&
           SDL_RenderTexture(renderer, texture, NULL, &rect) && SDL_RenderPresent(renderer);
}

void dos_close_window(void) {
#ifdef DOS_OPENGL
    if (window && !renderer)
        shader_close();
#endif
    if (renderer)
        SDL_DestroyRenderer(renderer);
    if (window)
        SDL_DestroyWindow(window);
    window = NULL;
    renderer = NULL;
    texture = NULL;
}
