#pragma once
#include "config.h"

SDL_Point dos_window_size(int w, int h, int scale, const DosConfig *config, const SDL_Rect *area);
SDL_Rect dos_viewport(int w, int h, bool crt, int output_w, int output_h);

SDL_Window *dos_open_window(const char *title, int w, int h, int scale);
SDL_Point dos_frame_size(void);
bool dos_window_point(float x, float y, SDL_Point *point);
bool dos_warp_mouse(int x, int y, SDL_Point *anchor);
bool dos_present(const void *pixels, int w, int h);
void dos_close_window(void);
