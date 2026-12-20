// Exercise the battle cursor setter and the SDL event path that replays bypass.
#include "host.h"
#include "display.h"
#include <stdio.h>

SDL_AppResult SDL_AppEvent(void *state, SDL_Event *event);
static uint8_t ram[MEM_SIZE];
static CPU c;

static void motion(int x, int y, Uint64 timestamp) {
    SDL_Event event = {.motion = {.type = SDL_EVENT_MOUSE_MOTION, .timestamp = timestamp,
                                  .x = x, .y = y}};
    SDL_AppEvent(NULL, &event);
}

static bool position(int x, int y, int buttons) {
    c.ax = 3;
    interrupt(&c, 0x33);
    if (c.cx == x && c.dx == y && c.bx == buttons)
        return true;
    fprintf(stderr, "Expected mouse (%d,%d) buttons %d, got (%d,%d) buttons %d\n",
            x, y, buttons, c.cx, c.dx, c.bx);
    return false;
}

int main(void) {
    // SDL still processes warps and queues motion without moving a real pointer.
    SDL_SetHintWithPriority(SDL_HINT_VIDEO_DRIVER, "dummy", SDL_HINT_OVERRIDE);
    SDL_Window *window = SDL_Init(SDL_INIT_VIDEO) ? dos_open_window("Mouse test", 640, 350, 1) : NULL;
    if (!window) {
        fprintf(stderr, "%s\n", SDL_GetError());
        return 1;
    }
    cpu_init(&c);
    c.mem = ram;
    motion(100, 70, SDL_GetTicksNS());
    if (!position(800, 560, 0))
        return 1;

    Uint64 queued = SDL_GetTicksNS() - 1;
    c.cs = images[29].base;
    c.ip = 0xfb38;
    c.ds = 0x281a;
    c.cx = 320;
    c.dx = 175;
    images[29].step(&c);
    motion(101, 69, queued);
    if (!position(2560, 1400, 0))
        return 1;
    float x, y;
    SDL_GetMouseState(&x, &y);
    if (x != 320 || y != 175) {
        fprintf(stderr, "Expected SDL pointer at (320,175), got (%g,%g)\n", x, y);
        return 1;
    }
    motion(x + 3, y - 2, SDL_GetTicksNS());
    if (!position(2584, 1384, 0))
        return 1;

    // A button transition must preserve even a subpixel DOS position.
    c.ax = 4;
    c.cx = 1283;
    c.dx = 727;
    interrupt(&c, 0x33);
    SDL_Event event;
    while (SDL_PollEvent(&event))
        if (event.type == SDL_EVENT_MOUSE_MOTION)
            SDL_AppEvent(NULL, &event);
    SDL_Event click = {.button = {.type = SDL_EVENT_MOUSE_BUTTON_DOWN,
                                  .button = SDL_BUTTON_LEFT, .down = true}};
    SDL_AppEvent(NULL, &click);
    if (!position(1283, 727, 1))
        return 1;
    c.ax = 5;
    c.bx = 0;
    interrupt(&c, 0x33);
    if (c.cx != 1283 || c.dx != 727 || c.bx != 1)
        return 1;

    // Fractional scaling with black bars above and below the game image.
    if (!SDL_SetWindowSize(window, 800, 600))
        return 1;
    c.ax = 4;
    c.cx = c.dx = 8;
    interrupt(&c, 0x33);
    SDL_GetMouseState(&x, &y);
    SDL_Point pixel;
    if (!dos_window_point(x, y, &pixel) || pixel.x != 1 || pixel.y != 1)
        return 1;
    if (!SDL_SetWindowSize(window, 960, 625))
        return 1;
    c.ax = 4;
    c.cx = 639 * 8;
    c.dx = 349 * 8;
    interrupt(&c, 0x33);
    SDL_GetMouseState(&x, &y);
    if (x != 959 || y != 574) {
        fprintf(stderr, "Expected scaled pointer at (959,574), got (%g,%g)\n", x, y);
        return 1;
    }
    // Without mouse focus, keep the last physical anchor and use deltas.
    if (!SDL_HideWindow(window))
        return 1;
    c.ax = 4;
    c.cx = 320 * 8;
    c.dx = 175 * 8;
    interrupt(&c, 0x33);
    motion(x - 3, y - 6, SDL_GetTicksNS());
    if (!position(318 * 8, 171 * 8, 1))
        return 1;
    dos_close_window();
    SDL_Quit();
    puts("Verified ANGEL2 battle cursor positioning and SDL input");
    return 0;
}
