#include "bios_keyboard.h"
#include "dos_ems.h"
#include "music.h"

// The game uses CTMIDI instead of polling an MPU-401 port.
static const bool mpu_present = false;

enum { SIG, OP, MAIN_GAME, ENDING };

static int code_module(const CPU *c) { return c->cs == images[SIG].base ? SIG : module; }

static bool allow_path(char *path) { return !strpbrk(path, ":/\\"); }

static bool save_file(const char *path) {
    return !SDL_strcasecmp(path, "FNAME.DAT") ||
           (!SDL_strncasecmp(path, "GAMEFILE.00", 11) && path[11] >= '0' &&
            path[11] <= '4' && !path[12]);
}

static void start_image(int id) {
    static const char *names[] = {"SIG.COM", "OP.EXE", "MAIN.EXE", "END.EXE"};
    psp = images[id].base - (id == SIG ? 0 : 16);
    cpu.ip = id == SIG ? 0x100 : 0;
    cpu.ds = cpu.es = psp;
    mem_write16(&cpu, psp, 0x2c, 0x180);
    static const char env[] = "SOUND=C:\\SBPRO\0BLASTER=A220 I5 D1 T4\0MIDI=SYNTH:1 MAP:E\0";
    memcpy(memory + 0x1800, env, sizeof env);
    mem_write16(&cpu, 0x180, sizeof env, 1);
    strcpy((char *)memory + 0x1800 + sizeof env + 2, names[id]);
    mem_write8(&cpu, psp, 0x81, 13);
    mem_write16(&cpu, 0x40, 0x1a, 0x1e);
    mem_write16(&cpu, 0x40, 0x1c, 0x1e);
    memcpy(memory + 0xf000a, "EMMXXXX0", 8);
}

static void execute(CPU *c, const char *path) { fail("Unexpected EXEC %s", path); }

static void terminate(CPU *c) {
    LOG("exit %d %04x\n", module, c->ax);
    if (c->al || module == ENDING) {
        quit = 1;
        return;
    }
    for (int i = 5; i < 64; ++i)
        if (handles[i]) {
            SDL_CloseIO(handles[i]);
            handles[i] = NULL;
        }
    mouse_mask = 0;
    memset(memory + 0x1f00, 0, 0xa0000 - 0x1f00);
    cpu_init(c);
    c->mem = memory;
    load(module + 1);
}

static bool game_dos(CPU *c) {
    switch (c->ah) {
    case 0x0b:
        c->al = mem_read16(c, 0x40, 0x1a) != mem_read16(c, 0x40, 0x1c) ? 0xff : 0;
        return true;
    case 0x08:
        c->ah = 0;
        return bios_keyboard(c, 0x16);
    case 0x2a: {
        SDL_Time now;
        SDL_DateTime dt = {.year = 1996, .month = 1, .day = 1, .day_of_week = 1};
        if (!headless && SDL_GetCurrentTime(&now))
            SDL_TimeToDateTime(now, &dt, true);
        c->cx = dt.year;
        c->dh = dt.month;
        c->dl = dt.day;
        c->al = dt.day_of_week;
        return true;
    }
    case 0x31:
        if (module != SIG)
            return false;
        terminate(c);
        return true;
    case 0x43: {
        if (c->al)
            return false;
        unsigned addr = seg_off(c->ds, c->dx);
        const char *path = (const char *)memory + addr;
        SDL_IOStream *f = NULL;
        if (addr <= MEM_SIZE - 64 && strnlen(path, 64) < 64 && !strpbrk(path, ":/\\"))
            f = game_file(path, "rb");
        if (f) {
            SDL_CloseIO(f);
            c->cx = 0x20;
        } else {
            c->flags |= FLAG_CF;
            c->ax = 2;
        }
        return true;
    }
    case 0x44:
        c->dx = c->bx < 5 ? 0x80 : 0;
        return true;
    case 0x63:
        // END falls back to its built-in lead-byte table without a DOS NLS driver.
        if (c->al)
            return false;
        c->flags |= FLAG_CF;
        c->ax = 1;
        return true;
    case 0x58:
    case 0x67:
        return true;
    }
    return false;
}

static bool game_interrupt(CPU *c, unsigned n) {
    switch (n) {
    case 0x16:
        return bios_keyboard(c, n);
    case 0x1a:
        if (c->ah)
            return false;
        c->al = 0;
        c->cx = (elapsed / 54925) >> 16;
        c->dx = elapsed / 54925;
        return true;
    case 0x67:
        return dos_ems(c);
    case 0x81:
        cpu_interrupt16(c, n, c->ip);
        return true;
    }
    return false;
}
