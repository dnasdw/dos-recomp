// SWDA stays resident while DOS EXEC runs MEO, RPG or FIG in the child arena.
static CPU launcher;
static uint16_t launcher_heap;

static SDL_IOStream *game_file(const char *, const char *);

static bool slot_available(unsigned slot) {
    static const struct {
        const char *stem;
        int bytes;
    } parts[] = {{"SAVE.ZA", 1665}, {"MAPZ.ZA", 65490}, {"NAME.DA", 514}, {"BOOK.ZA", 30}};
    if (slot >= 5)
        return false;
    for (unsigned i = 0; i < SDL_arraysize(parts); i++) {
        char path[32];
        SDL_snprintf(path, sizeof path, "SAVE/%s%u", parts[i].stem, slot + 1);
        SDL_IOStream *file = game_file(path, "rb");
        if (!file)
            return false;
        Sint64 size = SDL_GetIOSize(file);
        SDL_CloseIO(file);
        if (size < parts[i].bytes)
            return false;
    }
    return true;
}

static int code_module(CPU *c) {
    // RPG ignores the file error at 4D41 and copies stale data to the working
    // files. Use the book's cancel branch before it starts the transfer.
    if (module == 2 && c->cs == images[2].base && c->ip == 0x4d0e &&
        !mem_read8(c, c->ds, 0x78d8) && !slot_available(c->ax)) {
        LOG("cancel incomplete book slot %u\n", (unsigned)c->ax + 1);
        mem_write8(c, c->ds, 0x78d8, 1);
    }
    // INT 61h enters the resident launcher's resource service.
    return c->cs == images[0].base ? 0 : module;
}

static bool game_dos(CPU *c) { return false; }

static bool allow_path(char *path) {
    if (!SDL_strncasecmp(path, "C:", 2))
        memmove(path, path + 2, strlen(path + 2) + 1);
    // Battle background names are space-padded in the original table.
    size_t len = strlen(path);
    while (len && path[len - 1] == ' ')
        path[--len] = 0;
    if (strpbrk(path, ":/"))
        return false;
    char *separator = strchr(path, '\\');
    if (!separator)
        return true;
    if (strchr(separator + 1, '\\') ||
        (SDL_strncasecmp(path, "SAVE\\", 5) && SDL_strncasecmp(path, "RX\\", 3) &&
         SDL_strncasecmp(path, "VC\\", 3) && SDL_strncasecmp(path, "BA\\", 3)))
        return false;
    *separator = '/';
    return true;
}

static bool save_file(const char *path) {
    static const char *prefix[] = {"SAVE/BOOK.ZA", "SAVE/MAPZ.ZA", "SAVE/NAME.DA", "SAVE/SAVE.ZA"};
    for (unsigned i = 0; i < SDL_arraysize(prefix); i++) {
        size_t n = strlen(prefix[i]);
        if (!SDL_strncasecmp(path, prefix[i], n) && path[n] && strchr("12345Q", path[n]) &&
            !path[n + 1])
            return true;
    }
    return false;
}

static void start_image(int id) {
    cpu.ds = cpu.es = psp = images[id].base - 16;
}

static void execute(CPU *c, const char *path) {
    static const char *children[] = {"MEO.EXE", "RPG.EXE", "FIG.EXE"};
    if (!module)
        for (unsigned i = 0; i < SDL_arraysize(children); i++)
            if (!SDL_strcasecmp(path, children[i])) {
                launcher = *c;
                launcher_heap = heap;
                load(i + 1);
                return;
            }
    fail("Unsupported EXEC %s at %04x:%04x", path, c->cs, c->ip);
}

static void terminate(CPU *c) {
    if (!module) {
        quit = 1;
        return;
    }
    LOG("return %d %04x\n", module, mem_read16(c, 0x6000, 0));
    *c = launcher;
    module = 0;
    psp = images[0].base - 16;
    heap = launcher_heap;
    mouse_mask = 0;
}

static bool game_interrupt(CPU *c, unsigned n) {
    if (n == 0x2f && c->ax == 0x4300) {
        c->al = 0; // No XMS manager. Use the launcher's disk-backed resource path.
        return true;
    }
    if (n == 0x61 || n == 0x80) {
        push16(c, c->flags);
        c->flags &= ~FLAG_IF;
        push16(c, c->cs);
        push16(c, c->ip);
        c->cs = mem_read16(c, 0, 4 * n + 2);
        c->ip = mem_read16(c, 0, 4 * n);
        return true;
    }
    return false;
}
