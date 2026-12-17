#pragma once
#include <SDL3/SDL.h>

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
