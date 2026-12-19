#pragma once
#include <SDL3/SDL.h>

#if !defined(SDL_PLATFORM_ANDROID) && !defined(SDL_PLATFORM_IOS) && !defined(__EMSCRIPTEN__)
#define DOS_OPENGL
SDL_Window *shader_open(const char *title, int w, int h, SDL_WindowFlags flags, const char *path);
bool shader_draw(const void *pixels, int w, int h, SDL_Rect viewport, int output_h);
void shader_close(void);
#endif
