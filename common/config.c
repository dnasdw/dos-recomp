#include "config.h"
#include <limits.h>
#include <stdlib.h>
#include <string.h>

static char *trim(char *s) {
    while (SDL_isspace(*s))
        ++s;
    char *end = s + strlen(s);
    while (end > s && SDL_isspace(end[-1]))
        *--end = 0;
    return s;
}

static bool setting(DosConfig *config, const char *base, const char *key, const char *value) {
    char *end;
    if (!SDL_strcasecmp(key, "window_mode")) {
        if (SDL_strcasecmp(value, "windowed") && SDL_strcasecmp(value, "borderless"))
            return false;
        config->fullscreen = !SDL_strcasecmp(value, "borderless");
    } else if (!SDL_strcasecmp(key, "scale")) {
        double scale = strtod(value, &end);
        if (end == value || *end || !(scale >= 0 && scale <= INT_MAX))
            return false;
        config->scale = scale;
    } else if (!SDL_strcasecmp(key, "crt_4_3")) {
        if (!SDL_strcasecmp(value, "true") || !strcmp(value, "1"))
            config->crt = true;
        else if (!SDL_strcasecmp(value, "false") || !strcmp(value, "0"))
            config->crt = false;
        else
            return false;
    } else if (!SDL_strcasecmp(key, "shader")) {
        bool absolute = value[0] == '/';
#ifdef _WIN32
        absolute = absolute || value[0] == '\\' || (SDL_isalpha(value[0]) && value[1] == ':');
#endif
        const char *prefix = !*value || absolute ? "" : base;
        if (strlen(prefix) + strlen(value) >= sizeof config->shader)
            return false;
        SDL_snprintf(config->shader, sizeof config->shader, "%s%s", prefix, value);
    } else if (!SDL_strcasecmp(key, "volume")) {
        long volume = strtol(value, &end, 10);
        if (end == value || *end || volume < 0 || volume > 100)
            return false;
        config->volume = (int)volume;
    } else {
        return false;
    }
    return true;
}

DosConfig dos_parse_config(char *file, const char *base) {
    DosConfig config = {.volume = 100};
    if (!file)
        return config;

    char *start = file, *next = NULL;
    if (!strncmp(start, "\xef\xbb\xbf", 3))
        start += 3;
    for (char *line = SDL_strtok_r(start, "\r\n", &next); line;
         line = SDL_strtok_r(NULL, "\r\n", &next)) {
        line = trim(line);
        if (!*line || *line == ';' || *line == '#')
            continue;
        char *eq = strchr(line, '=');
        if (eq)
            *eq++ = 0;
        if (!eq || !setting(&config, base, trim(line), trim(eq)))
            SDL_Log("dosports.ini: ignoring invalid setting '%s'", line);
    }
    return config;
}

const DosConfig *dos_config(void) {
    static DosConfig config = {.volume = 100};
#if !defined(SDL_PLATFORM_ANDROID) && !defined(SDL_PLATFORM_IOS) && !defined(__EMSCRIPTEN__)
    static bool loaded;
    if (!loaded) {
        const char *base = SDL_GetBasePath();
        char *path = NULL;
        if (base && SDL_asprintf(&path, "%sdosports.ini", base) >= 0) {
            char *file = SDL_LoadFile(path, NULL);
            config = dos_parse_config(file, base);
            SDL_free(file);
            SDL_free(path);
        }
        loaded = true;
    }
#endif
    return &config;
}
