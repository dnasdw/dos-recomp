// The shell and three resident services stay below the shared EXE arena.
static CPU launcher;
static uint16_t result, parent_heap;

static int code_module(const CPU *c) {
    for (int i = 0; i < 4; ++i)
        if (c->cs == images[i].base)
            return i;
    return module;
}

static bool allow_path(char *path) {
    if (!SDL_strncasecmp(path, "C:", 2))
        memmove(path, path + 2, strlen(path + 2) + 1);
    return !strpbrk(path, ":/\\");
}

static bool save_file(const char *path) {
    return (!SDL_strncasecmp(path, "MSAVE", 5) || !SDL_strncasecmp(path, "ESAVE", 5)) &&
           path[5] >= '0' && path[5] <= '4' && !SDL_strcasecmp(path + 6, ".R3S");
}

static void start_image(int id) {
    static const uint16_t entry[] = {0x100, 0x100, 0, 0x100, 0xabe, 0xbce6, 0xe36};
    if (id == 0) {
        mem_write16(&cpu, 0x40, 0x1a, 0x1e);
        mem_write16(&cpu, 0x40, 0x1c, 0x1e);
    }
    cpu.ip = entry[id];
    bool mz = id == 2 || id >= 4;
    cpu.ds = cpu.es = psp = images[id].base - (mz ? 16 : 0);
    if (mz)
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
    static const char *children[] = {"SBOPL2.COM", "GRPDRV.EXE", "TFDED.COM",
                                     "OPEN.EXE",   "MAIN.EXE",   "END.EXE"};
    if (!SDL_strncasecmp(path, "C:", 2))
        path += 2;
    for (int i = 0; !module && i < 6; i++) {
        if (!SDL_strcasecmp(path, children[i])) {
            launcher = *c;
            parent_heap = heap;
            uint16_t off = mem_read16(c, c->es, c->bx + 2);
            uint16_t seg = mem_read16(c, c->es, c->bx + 4);
            // On shutdown DOS runs a second copy of each uninstaller.
            // Our fixed load slots overlap the resident copies, so carry
            // their previous INT 18h and 62h pointers across the reload.
            int id = i + 1;
            uint16_t slot = id == 2 ? 0x14 : id == 3 ? 0x25e : 0;
            uint16_t vector = id == 2 ? 0x18 : 0x62;
            uint16_t base = images[id].base;
            bool unload = slot && mem_read16(c, 0, 4 * vector + 2) == base;
            uint32_t previous = unload ? mem_read32(c, base, slot) : 0;
            load(id);
            if (unload)
                mem_write32(c, base, slot, previous);
            unsigned len = mem_read8(c, seg, off);
            if (len > 126)
                fail("Bad command tail");
            for (unsigned j = 0; j < len + 2; ++j)
                mem_write8(c, psp, 0x80 + j, mem_read8(c, seg, off + j));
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

static bool calendar(SDL_DateTime *dt) {
    // Replays start on 1 January 1995 UTC.
    SDL_Time now = 788918400000000000LL + elapsed * 1000;
    return (headless || SDL_GetCurrentTime(&now)) && SDL_TimeToDateTime(now, dt, !headless);
}

static bool game_dos(CPU *c) {
    SDL_DateTime dt;
    switch (c->ah) {
    case 0x06:
        LOG("console %02x\n", c->dl);
        return true;
    case 0x2a:
        if (!calendar(&dt))
            fail("DOS date unavailable");
        c->cx = dt.year;
        c->dh = dt.month;
        c->dl = dt.day;
        c->al = dt.day_of_week;
        return true;
    case 0x31:
        terminate(c);
        return true;
    case 0x36:
        c->ax = 8;
        c->bx = 8192;
        c->cx = 512;
        c->dx = 16384;
        return true;
    case 0x38:
        c->bx = 886; // Taiwan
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

static unsigned bcd(unsigned value) { return (value / 10) * 16 + value % 10; }

static bool game_interrupt(CPU *c, unsigned n) {
    if (n == 0x1a && (c->ah == 2 || c->ah == 4)) {
        SDL_DateTime dt;
        if (!calendar(&dt)) {
            c->flags |= FLAG_CF;
            return true;
        }
        c->flags &= ~FLAG_CF;
        if (c->ah == 4) {
            c->ch = bcd(dt.year / 100);
            c->cl = bcd(dt.year % 100);
            c->dh = bcd(dt.month);
            c->dl = bcd(dt.day);
        } else {
            c->ch = bcd(dt.hour);
            c->cl = bcd(dt.minute);
            c->dh = bcd(dt.second);
            c->dl = 0;
        }
        return true;
    }
    if (n == 0x62 || n == 0x65 || n == 0x66) {
        push16(c, c->flags);
        c->flags &= ~FLAG_IF;
        push16(c, c->cs);
        push16(c, c->ip);
        c->cs = mem_read16(c, 0, 4 * n + 2);
        c->ip = mem_read16(c, 0, 4 * n);
        return true;
    }
    if (n == 0x15 && c->ax == 0x5000) {
        c->flags |= FLAG_CF; // GRPDRV falls back to its built-in glyphs.
        return true;
    }
    if (n == 0x16 && c->ah == 0x12) {
        c->ax = 0;
        return true;
    }
    if (n == 0x16 && c->ah == 0x13)
        return true;
    if (n == 0x16 && (c->ah & ~0x10) <= 1) {
        unsigned head = mem_read16(c, 0x40, 0x1a);
        if (head == mem_read16(c, 0x40, 0x1c)) {
            c->flags |= FLAG_ZF;
            return true;
        }
        if (!(c->ah & 1))
            mem_write16(c, 0x40, 0x1a, next_key(head));
        c->flags &= ~FLAG_ZF;
        c->ax = mem_read16(c, 0x40, head);
        return true;
    }
    return false;
}
