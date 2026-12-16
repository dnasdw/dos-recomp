// Desktop saves live beside the executable. Mobile bundles are read-only.
static void open_directory(void) {
#if defined(SDL_PLATFORM_ANDROID) || defined(__EMSCRIPTEN__)
    // SDL resolves relative names against Android internal storage and APK assets.
#elif defined(_WIN32)
    const char *base = SDL_GetBasePath();
    wchar_t *path =
        base ? (wchar_t *)SDL_iconv_string("UTF-16LE", "UTF-8", base, strlen(base) + 1) : NULL;
    if (!path || _wchdir(path))
        fail("Cannot open game directory");
    SDL_free(path);
#else
    const char *base = SDL_GetBasePath();
    if (!base || chdir(base))
        fail("Cannot open game directory");
#endif
}

static SDL_EnumerationResult SDLCALL match_name(void *data, const char *dir, const char *name) {
    if (SDL_strcasecmp(data, name))
        return SDL_ENUM_CONTINUE;
    SDL_strlcpy(data, name, 64);
    return SDL_ENUM_SUCCESS;
}

static SDL_IOStream *game_file(const char *path, const char *mode) {
    char name[64];
    SDL_strlcpy(name, path, sizeof name);
#if defined(SDL_PLATFORM_IOS) || defined(__EMSCRIPTEN__)
    if (SDL_strcasestr(name, ".TST")) {
        char *full = NULL;
#ifdef __EMSCRIPTEN__
        SDL_asprintf(&full, "/saves/%s", SDL_strupr(name));
#else
        char *dir = SDL_GetPrefPath("DOSPorts", "Angel2");
        if (dir)
            SDL_asprintf(&full, "%s%s", dir, SDL_strupr(name));
        SDL_free(dir);
#endif
        SDL_IOStream *file = full ? SDL_IOFromFile(full, mode) : NULL;
        SDL_free(full);
        return file;
    }
#endif
#if defined(SDL_PLATFORM_ANDROID) || defined(SDL_PLATFORM_IOS) || defined(__EMSCRIPTEN__)
    SDL_strupr(name);
#elif !defined(_WIN32)
    // DOS lookup ignores case, including when replacing an existing save.
    if (!SDL_GetPathInfo(name, NULL))
        SDL_EnumerateDirectory(".", match_name, name);
#endif
    return SDL_IOFromFile(name, mode);
}
