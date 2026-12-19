#pragma once
#include <SDL3/SDL.h>

typedef struct {
    bool fullscreen, crt;
    double scale;
    char shader[4096];
    int volume;
} DosConfig;

// Split a mutable INI buffer in place. The base path includes a trailing separator.
DosConfig dos_parse_config(char *file, const char *base);
const DosConfig *dos_config(void);
