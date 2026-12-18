#define DOS_IRQ0_EOI
static void resolve_name(char *);

static int code_module(CPU *c) {
    if (module == 8)
        return 8;
    if (c->cs == images[0].base)
        return 0;
    if (c->cs == images[1].base)
        return 1;
    // The launcher runs at 0400:0000 with SS=0400 before it relocates.
    // After that, calls to the same CS enter the resident DATA10 services.
    if (c->cs == images[3].base && (module != 2 || c->ss != images[2].ss))
        return 3;
    if (module == 5 && c->cs == images[9].base) {
        uint16_t map = mem_read16(c, c->ss, 0x12);
        return map == 0 || map == 0x4019 ? 9 : 5;
    }
    return module;
}

static bool save_file(const char *path) {
    return !SDL_strcasecmp(path, "SAVE/ED4_98.CFG") ||
           (strlen(path) == 17 && !SDL_strncasecmp(path, "SAVE/ED4_S", 10) &&
            SDL_isdigit(path[10]) && SDL_isdigit(path[11]) &&
            (SDL_isdigit(path[12]) || path[12] == '_') &&
            !SDL_strcasecmp(path + 13, ".DAT"));
}

static bool allow_path(char *path) {
    char *slash = strchr(path, '\\');
    if (slash)
        *slash = '/';
    if (strchr(path, ':') || strchr(path, '\\'))
        return false;
    slash = strchr(path, '/');
    return !slash || (!strchr(slash + 1, '/') &&
                      (!SDL_strncasecmp(path, "EFFECT/", 7) || !SDL_strncasecmp(path, "SAVE/", 5)));
}

static void start_image(int id) {
    if (id == FIRST_IMAGE) {
        if (cd_last != 58)
            fail("ED4 requires a 58-track CD. Check %s.", GAME_ARCHIVE);
        char dir[64] = "SAVE";
        resolve_name(dir);
        if (!SDL_CreateDirectory(dir))
            fail("Cannot open the ED4 save directory: %s", SDL_GetError());
    }
    cpu.ip = id < 2 ? 0x100 : 0;
    cpu.ax = 0;
    cpu.ds = cpu.es = psp = images[id].base - (id < 2 ? 0 : 16);
    memset(memory + psp * 16, 0, 256);
    mem_write16(&cpu, psp, 0x2c, 0x180);
    mem_write16(&cpu, psp, 0x80, 0x0d00);
}

static void execute(CPU *c, const char *path) { fail("Unexpected EXEC %s", path); }

static void terminate(CPU *c) {
    LOG("exit %d %04x\n", module, c->ax);
    if (module == 8) {
        load(0);
        return;
    }
    quit = 1;
}

static bool local_path(unsigned addr, char name[64]) {
    if (addr > MEM_SIZE - 64 || !memchr(memory + addr, 0, 64))
        return false;
    char *path = (char *)memory + addr;
    if (cd_path(&path) != 2 || !*path || strstr(path, ".."))
        return false;
    SDL_strlcpy(name, path, 64);
    return allow_path(name);
}

static bool game_dos(CPU *c) {
    char name[64];
    switch (c->ah) {
    case 0x31:
        if (module < 2) {
            load(module + 1);
            return true;
        }
        return false;
    case 0x41:
        if (local_path(seg_off(c->ds, c->dx), name) && save_file(name) &&
            !SDL_strncasecmp(name, "SAVE/", 5)) {
            resolve_name(name);
            if (SDL_RemovePath(name))
                return true;
        }
        c->flags |= FLAG_CF;
        c->ax = 5;
        return true;
    case 0x43:
        c->cx = 0x20;
        return true;
    case 0x44:
        c->dx = c->bx < 5 ? 0x80 : 0;
        return true;
    case 0x4e: {
        SDL_IOStream *file = local_path(seg_off(c->ds, c->dx), name) ? game_file(name, "rb") : NULL;
        if (file) {
            SDL_CloseIO(file);
        } else {
            c->flags |= FLAG_CF;
            c->ax = 18;
        }
        return true;
    }
    case 0x52:
        // DOS 6 list of lists, a single local DPB (C:) and the CDS array.
        c->es = 0x100;
        c->bx = 0;
        mem_write16(c, c->es, 0, 0x20);
        mem_write16(c, c->es, 2, c->es);
        mem_write16(c, c->es, 0x20, 2);
        mem_write16(c, c->es, 0x39, 0xffff);
        mem_write16(c, c->es, 0x16, 0x40);
        mem_write16(c, c->es, 0x18, c->es);
        mem_write16(c, c->es, 0x40 + 2 * 0x58 + 0x43, 0x4000);
        return true;
    case 0x57: {
        // DATA10 keeps the just-opened slot name here while reading its timestamp.
        c->cx = 0;
        c->dx = 0x2021;
        SDL_PathInfo info;
        SDL_DateTime date;
        if (!headless && local_path(seg_off(images[3].base, 0x1346), name) && save_file(name)) {
            resolve_name(name);
            if (SDL_GetPathInfo(name, &info) && SDL_TimeToDateTime(info.modify_time, &date, true)) {
                c->cx = (date.hour << 11) | (date.minute << 5) | (date.second / 2);
                c->dx = (SDL_clamp(date.year - 1980, 0, 127) << 9) | (date.month << 5) | date.day;
            }
        }
        return true;
    }
    case 0xff:
        // The menu's optional driver notification has no return value.
        return true;
    }
    return false;
}

static bool game_interrupt(CPU *c, unsigned n) {
    if (n == 0x2f && c->ax == 0x0600)
        return true; // No ASSIGN driver installed (AL = 0).
    if (n == 0x1a && !c->ah) {
        c->cx = elapsed / 54925 >> 16;
        c->dx = elapsed / 54925;
        c->al = 0;
        return true;
    }
    if (n < 0x60 || n > 0x68)
        return false;
    static int overlay;
    if (n == 0x65 && c->ah == 0x11 && !c->di) {
        if (c->dx == 0x7000) overlay = 6;
        if (c->dx == 0xb000) overlay = 5;
    }
    if (n == 0x65 && (c->ah & 0x1f) == 1) {
        // Service 81h loads the menu. Service 01h uses the member staged
        // by 11h, then returns into it with IRET.
        module = c->ah == 0x81 ? (c->dx == 0x8000 ? 7 : 4) : overlay;
        LOG("%llu overlay %d %04x:%04x\n", elapsed, module, c->cx, c->di);
    }
    cpu_interrupt16(c, n, c->ip);
    return true;
}
