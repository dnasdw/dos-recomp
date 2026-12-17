static CPU parent[2];
static uint16_t child_heap;

static int code_module(const CPU *c) { return module; }

static bool game_dos(CPU *c) {
    // GO immediately copies and fixes up the PSP itself.
    return c->ah == 0x26;
}

static bool save_file(const char *path) {
    const char *ext = strrchr(path, '.');
    return ext && !SDL_strcasecmp(ext, ".TST");
}

static bool allow_path(const char *path) {
    return !strpbrk(path, "/\\:");
}

static void start_image(int id) {
    cpu.ip = id ? 0 : 0x100;
    cpu.ds = cpu.es = psp = id ? images[id].base - 16 : images[id].base;
    if (id == 1) {
        // GO expects an environment MCB. Its 17 paragraphs, the executable
        // and GO's persistent allocations put the child image at 0960:0000.
        mem_write16(&cpu, psp, 0x2c, 0x150);
        mem_write16(&cpu, 0x14f, 3, 0x11);
    }
}
void enter_overlay(CPU *c) {
    if (c->es != images[21].base - 16)
        fail("Unexpected child PSP %04x", c->es);
    parent[1] = *c;
    child_heap = mem_read16(c, c->ds, 0x73c); // GO allocated the child environment first.
#ifdef DOS_COVERAGE
    if (replay_entry == 37 || replay_entry == 44) {
        load(replay_entry);
        replay_entry = 0;
        return;
    }
#endif
    load(mem_read16(c, c->ds, 0x4a));
}

static void execute(CPU *c, const char *path) {
    parent[0] = *c;
    load(1);
}

static void terminate(CPU *c) {
    if (module > 1) {
        *c = parent[1];
        module = 1;
        heap = child_heap;
        mouse_mask = 0;
    } else {
        *c = parent[0];
        module = 0;
    }
}

static bool game_interrupt(CPU *c, unsigned n) {
    if (n != 0x67)
        return false;
    c->ah = 0x80; // Select GO's file-backed, non-EMS resource path.
    return true;
}
