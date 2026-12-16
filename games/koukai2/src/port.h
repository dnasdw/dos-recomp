// KOUKAI2.COM and FMDRV stay below the arena shared by OPEN, MAIN and END.
static CPU launcher;
static uint16_t result, parent_heap;

static int code_module(const CPU *c) {
    if (c->cs == images[0].base)
        return 0;
    if (c->cs == images[1].base)
        return 1;
    return module;
}

static bool allow_path(char *path) {
    if (!SDL_strncasecmp(path, "C:", 2))
        memmove(path, path + 2, strlen(path + 2) + 1);
    return !strpbrk(path, ":/\\");
}

static bool save_file(const char *path) { return !SDL_strcasecmp(path, "KOUKAI2.DAT"); }

static void start_image(int id) {
    static const uint16_t entry[] = {0x100, 0x100, 0x2d1e, 0x3374, 0x6734};
    if (id == 0) {
        mem_write16(&cpu, 0x40, 0x1a, 0x1e);
        mem_write16(&cpu, 0x40, 0x1c, 0x1e);
    }
    cpu.ip = entry[id];
    cpu.ds = cpu.es = psp = images[id].base - (id < 2 ? 0 : 16);
    if (id >= 2)
        memset(memory + psp * 16, 0, 256);
    mem_write16(&cpu, psp, 0x2c, 0x180);
    mem_write16(&cpu, psp, 0x80, 0x0d00);
    mem_write16(&cpu, 0x180, 2, 1);
    cpu.ax = 0;
    // DOS restores these PSP vectors on child exit.
    for (int i = 0; i < 3; i++)
        mem_write32(&cpu, psp, 0x0a + 4 * i, mem_read32(&cpu, 0, (0x22 + i) * 4));
}

static void execute(CPU *c, const char *path) {
    static const char *children[] = {"FMDRV.COM", "OPEN.EXE", "MAIN.EXE", "END.EXE"};
    for (int i = 0; !module && i < 4; i++) {
        if (!SDL_strcasecmp(path, children[i])) {
            launcher = *c;
            parent_heap = heap;
            load(i + 1);
            return;
        }
    }
    fail("Unexpected EXEC %s at %04x:%04x", path, c->cs, c->ip);
}

static void terminate(CPU *c) {
    LOG("exit %d %04x\n", module, c->ax);
    if (!module) {
        quit = 1;
        return;
    }
    for (int i = 0; i < 3; i++)
        mem_write32(c, 0, (0x22 + i) * 4, mem_read32(c, psp, 0x0a + 4 * i));
    for (int i = 5; i < 64; i++) {
        if (handles[i]) {
            SDL_CloseIO(handles[i]);
            handles[i] = NULL;
        }
    }
    result = c->al;
    *c = launcher;
    module = 0;
    heap = parent_heap;
    psp = images[0].base;
    mouse_mask = 0;
}

static bool game_dos(CPU *c) {
    switch (c->ah) {
    case 0x06:
        LOG("console %02x\n", c->dl);
        return true;
    case 0x31:
        terminate(c);
        return true;
    case 0x44:
        c->dx = c->bx < 5 ? 0x80 : 0;
        return true;
    case 0x4d:
        c->ax = result;
        return true;
    }
    return false;
}

// MAIN also reads the BIOS keyboard ring directly.
static unsigned next_key(unsigned offset) { return offset == 0x3c ? 0x1e : offset + 2; }

static void bios_key(unsigned scan) {
    static const char ascii[] =
        "\0\0331234567890-=\b\tqwertyuiop[]\r\0asdfghjkl;'\x60\0\\zxcvbnm,./\0*\0 ";
    unsigned tail = mem_read16(&cpu, 0x40, 0x1c);
    if (scan >= 128 || scan == 29 || scan == 42 || scan == 54 || scan == 56 ||
        next_key(tail) == mem_read16(&cpu, 0x40, 0x1a))
        return;
    mem_write16(&cpu, 0x40, tail, scan << 8 | (scan < sizeof ascii ? ascii[scan] : 0));
    mem_write16(&cpu, 0x40, 0x1c, next_key(tail));
}

static bool game_interrupt(CPU *c, unsigned n) {
    if (n == 0x65 || n == 0x66) {
        push16(c, c->flags);
        c->flags &= ~FLAG_IF;
        push16(c, c->cs);
        push16(c, c->ip);
        c->cs = mem_read16(c, 0, 4 * n + 2);
        c->ip = mem_read16(c, 0, 4 * n);
        return true;
    }
    if (n == 0x16 && c->ah <= 1) {
        unsigned head = mem_read16(c, 0x40, 0x1a);
        if (head == mem_read16(c, 0x40, 0x1c)) {
            c->flags |= FLAG_ZF;
            return true;
        }
        if (!c->ah)
            mem_write16(c, 0x40, 0x1a, next_key(head));
        c->flags &= ~FLAG_ZF;
        c->ax = mem_read16(c, 0x40, head);
        return true;
    }
    return false;
}
