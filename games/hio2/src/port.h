#include "dos_ems.h"

static int code_module(const CPU *c) {
    if (trace && c->cs == 0x6b1) {
        switch (c->ip) {
        case 0x5c8a:
            LOG("%llu click %u,%u button %u target %04x\n", elapsed, c->cx, c->dx, c->bx,
                mem_read16(&cpu, c->cs, 0x6dfe));
            break;
        case 0xff2a:
            LOG("%llu game over\n", elapsed);
            break;
        case 0xfeb4:
            LOG("%llu next map\n", elapsed);
            break;
        }
    }
    if (c->cs == 0x200)
        return 0;
    if (c->cs == 0x5020)
        return 4;
    return module;
}

static bool allow_path(char *path) {
    if (!SDL_strncasecmp(path, "C:", 2))
        memmove(path, path + 2, strlen(path + 2) + 1);
    return !strpbrk(path, ":/\\");
}

static bool save_file(const char *path) {
    if (!SDL_strcasecmp(path, "DATA.ATR") || !SDL_strcasecmp(path, "SWF_FUN.LCK"))
        return true;
    if (!SDL_strncasecmp(path, "MAP", 3))
        path += 3;
    else if (!SDL_strncasecmp(path, "WIND", 4))
        path += 4;
    else
        return false;
    return (*path && strchr("0123456789A", *path) &&
            (!SDL_strcasecmp(path + 1, ".HIO") || (*path != '0' && !SDL_strcasecmp(path + 1, ".INI")))) ||
           !SDL_strcasecmp(path, "0.TMP");
}

static void start_image(int id) {
    psp = cpu.cs - 16;
    cpu.ds = cpu.es = psp;
    memcpy(memory + 0xf000a, "EMMXXXX0", 8);
}

static void execute(CPU *c, const char *path) { fail("Unexpected EXEC %s", path); }
static void terminate(CPU *c) {
    LOG("exit %04x\n", c->ax);
    quit = 1;
}

static bool game_dos(CPU *c) {
    switch (c->ah) {
    case 0x1a:
        return true;
    case 0x2a: {
        SDL_Time now;
        SDL_DateTime date;
        if (!headless && SDL_GetCurrentTime(&now) && SDL_TimeToDateTime(now, &date, true)) {
            c->cx = date.year;
            c->dh = date.month;
            c->dl = date.day;
            c->al = date.day_of_week;
        } else {
            c->cx = 1996;
            c->dh = c->dl = c->al = 1; // Monday
        }
        return true;
    }
    case 0x4e: // No volume label on drive F.
        c->flags |= FLAG_CF;
        c->ax = 18;
        return true;
    }
    return false;
}

static bool game_interrupt(CPU *c, unsigned n) {
    // The VOC mapper at 17A2h increments AL without reloading AH.
    // Return the EMS unsupported-function status for its remaining calls.
    if (n == 0x67 && c->cs == 0x200 && c->ip == 0x17b4 && c->ah != 0x44) {
        c->ah = 0x84;
        return true;
    }
    if (n == 0x67)
        return dos_ems(c);
    if (n == 0x2f && c->ax == 0x1510)
        return true; // No MSCDEX driver to process the periodic audio request.
    if (n == 0x2f && c->ax == 0x1500) {
        c->bx = 0;
        return true;
    }
    if (mem_read16(c, 0, 4 * n + 2) != 0x200)
        return false;
    if (n == 0x8e) {
        switch (c->ax) {
        case 0x13: module = 1; break;
        case 0x4410: module = 2; break;
        case 0x4211: module = 3; break;
        default: fail("Unknown HIOSYS program %04x", c->ax);
        }
        LOG("%llu overlay %d\n", elapsed, module);
    }
    cpu_interrupt16(c, n, c->ip);
    return true;
}
