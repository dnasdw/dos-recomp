// SWD2 owns the EXEC loop. Children exchange state at 4000:0000 and on disk.
static CPU launcher;
static uint16_t launcher_heap;

static bool complete_slot(unsigned index) {
    static const struct {
        const char *format;
        int size;
    } parts[] = {{"SAVE.DA%u", 1350}, {"MAPZ.DA%u", 38147}, {"NAME%u.DSK", 514}};
    if (index >= 5)
        return false;
    for (unsigned i = 0; i < SDL_arraysize(parts); i++) {
        char name[16];
        SDL_snprintf(name, sizeof name, parts[i].format, index + 1);
        SDL_IOStream *file = game_file(name, "rb");
        if (!file)
            return false;
        Sint64 size = SDL_GetIOSize(file);
        SDL_CloseIO(file);
        if (size < parts[i].size)
            return false;
    }
    return true;
}

static int code_module(CPU *c) {
    // RPG rereads the party over its live data segment, ignoring read errors.
    // Take its cancel branch for a missing component before touching DA0 or Q.
    if (module == 2 && c->cs == images[2].base &&
        (c->ip == 0x0b47 || c->ip == 0x010b || c->ip == 0x4c0a) &&
        mem_read8(c, c->ds, 0x3801) != 1 && !complete_slot(c->al)) {
        LOG("cancel incomplete slot %u\n", (unsigned)c->al + 1);
        mem_write8(c, c->ds, 0x3801, 1);
    }
    return module;
}
static bool game_dos(CPU *c) { return false; }

static bool allow_path(char *path) {
    if (!SDL_strncasecmp(path, "C:", 2))
        memmove(path, path + 2, strlen(path + 2) + 1);
    if (!SDL_strncasecmp(path, "\\SWD2\\", 6))
        memmove(path, path + 6, strlen(path + 6) + 1);
    if (strpbrk(path, ":/"))
        return false;
    char *slash = strchr(path, '\\');
    if (!slash)
        return true;
    if (slash != path + 2 || strchr(slash + 1, '\\'))
        return false;
    *slash = '/';
    return true;
}

static bool save_file(const char *path) {
    if (!SDL_strcasecmp(path, "MAPZ.DA0"))
        return true;
    if (!SDL_strncasecmp(path, "NAME", 4))
        return path[4] && strchr("12345Q", path[4]) && !SDL_strcasecmp(path + 5, ".DSK");
    return strlen(path) == 8 && strchr("12345Q", path[7]) &&
           (!SDL_strncasecmp(path, "SAVE.DA", 7) || !SDL_strncasecmp(path, "MAPZ.DA", 7));
}

static void start_image(int id) {
    cpu.ds = cpu.es = psp = images[id].base - 16;
}

static void execute(CPU *c, const char *path) {
    static const char *children[] = {"MEO.EXE", "RPG.EXE", "FIG.EXE", "DEMO.EXE"};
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
    LOG("return %d %04x\n", module, mem_read16(c, 0x4000, 0));
    *c = launcher;
    module = 0;
    psp = images[0].base - 16;
    heap = launcher_heap;
}

static bool game_interrupt(CPU *c, unsigned n) {
    if (n != 0x80)
        return false;
    cpu_interrupt16(c, n, c->ip);
    return true;
}
