#include "dos_ems.h"

// The music sequencer programs PIT channel 0 with a divisor of 291.
#define DOS_TICKS_PER_MS 5
#define DOS_DSP_F2

static const char *const programs[] = {
    "PLAY.EXE", "UNALIS.SUN", "PSLOGO.SUN", "WSTART.SUN", "ABOUT.SUN", "ACTCEL.SUN", "OVERCEL.SUN"
};
static CPU parent;
static uint16_t parent_heap, dta_seg, dta_off;
static uint8_t tail[128], status;

static int code_module(const CPU *c) {
    return c->cs < images[1].base ? 0 : module;
}

static bool allow_path(char *path) {
    if (!SDL_strncasecmp(path, "C:\\XXWAR\\", 9))
        memmove(path, path + 9, strlen(path + 9) + 1);
    return *path && !strpbrk(path, "/\\:") && !strstr(path, "..");
}

static bool save_file(const char *path) {
    return !SDL_strncasecmp(path, "WDATA-", 6) && SDL_toupper(path[6]) >= 'A' &&
           SDL_toupper(path[6]) <= 'E' && !SDL_strcasecmp(path + 7, ".DAT");
}

static void start_image(int id) {
    cpu.ds = cpu.es = psp = images[id].base - 16;
    dta_seg = psp;
    dta_off = 0x80;
    memset(memory + psp * 16, 0, 256);
    memcpy(memory + psp * 16 + 128, tail, sizeof tail);
    mem_write8(&cpu, psp, 129 + tail[0], 13);
    unsigned env_seg = id ? 0x190 : 0x180;
    mem_write16(&cpu, psp, 0x2c, env_seg);
    static const char env[] = "BLASTER=A220 I7 D1 T3\0\0\1\0C:\\XXWAR\\";
    memcpy(memory + env_seg * 16, env, sizeof env);
    strcpy((char *)memory + env_seg * 16 + sizeof env - 1, programs[id]);
    if (id)
        return;
    mem_write16(&cpu, 0x40, 0x1a, 0x1e);
    mem_write16(&cpu, 0x40, 0x1c, 0x1e);
    memcpy(memory + 0xf000a, "EMMXXXX0", 8);
}

static void execute(CPU *c, const char *path) {
    const char *name = strrchr(path, '\\');
    name = name ? name + 1 : path;
    for (int id = 1; id < IMAGE_COUNT; id++) {
        if (module || SDL_strcasecmp(name, programs[id]))
            continue;
        uint16_t off = mem_read16(c, c->es, c->bx + 2);
        uint16_t seg = mem_read16(c, c->es, c->bx + 4);
        for (int i = 0; i < sizeof tail; i++)
            tail[i] = mem_read8(c, seg, off + i);
        if (tail[0] > 126)
            fail("Invalid command tail for %s", path);
        LOG("exec %s %.*s heap %04x\n", name, tail[0], tail + 1, heap);
        if (heap > images[id].base - 16)
            fail("No room for %s above %04x", name, heap);
        parent = *c;
        parent_heap = heap;
        cpu_init(c);
        c->mem = memory;
        load(id);
        return;
    }
    fail("Unexpected EXEC %s", path);
}

static void terminate(CPU *c) {
    status = c->al;
    LOG("exit %d %04x\n", module, c->ax);
    if (!module) {
        quit = 1;
        return;
    }
    *c = parent;
    module = 0;
    heap = parent_heap;
    block_count = 0;
    dta_seg = psp = images[0].base - 16;
    dta_off = 0x80;
}

static bool game_dos(CPU *c) {
    if (c->ah == 0x4d) {
        c->ax = status;
        return true;
    }
    if (c->ax == 0x2901) {
        // EXEC passes its arguments in the PSP. The players never read FCBs.
        for (int i = 0; i < 16; i++)
            mem_write8(c, c->es, c->di + i, i && i <= 11 ? ' ' : 0);
        c->al = 0;
        return true;
    }
    if (c->ah == 0x2f) {
        c->es = dta_seg;
        c->bx = dta_off;
        return true;
    }
    if (c->ah == 0x1a) {
        dta_seg = c->ds;
        dta_off = c->dx;
        return true;
    }
    if (c->ah == 0x4f) {
        c->ax = 18;
        c->flags |= FLAG_CF;
        return true;
    }
    if (c->ah == 0x47) {
        for (int i = 0; i < sizeof "XXWAR"; i++)
            mem_write8(c, c->ds, c->si + i, "XXWAR"[i]);
        c->ax = 0x100;
        return true;
    }
    if (c->ax == 0x4300 || c->ah == 0x4e) {
        // Borland stat() searches for one exact DOS name via the current DTA.
        char name[64] = {0};
        for (int i = 0; i < sizeof name; i++) {
            name[i] = mem_read8(c, c->ds, c->dx + i);
            if (!name[i])
                break;
        }
        SDL_IOStream *file = memchr(name, 0, sizeof name) && allow_path(name)
                                 ? game_file(name, "rb") : NULL;
        if (file) {
            if (c->ah == 0x4e) {
                mem_write8(c, dta_seg, dta_off + 21, 0x20);
                mem_write16(c, dta_seg, dta_off + 22, 0);
                mem_write16(c, dta_seg, dta_off + 24, 0x1e21);
                mem_write32(c, dta_seg, dta_off + 26, SDL_GetIOSize(file));
                for (int i = 0; i < 13; i++)
                    mem_write8(c, dta_seg, dta_off + 30 + i, i == 12 ? 0 : name[i]);
            } else
                c->cx = 0x20;
            SDL_CloseIO(file);
        } else {
            c->ax = c->ah == 0x4e ? 18 : 2;
            c->flags |= FLAG_CF;
        }
        return true;
    }
    if (c->ah == 0x3b) {
        // This edition stores DATA's contents directly beside PLAY.EXE.
        c->ax = 3;
        c->flags |= FLAG_CF;
        return true;
    }
    if (c->ah == 0x44 && !c->al) {
        c->dx = c->bx < 5 ? 0x80 : 0;
        return true;
    }
    return false;
}

static bool game_interrupt(CPU *c, unsigned n) {
    if (n == 0x16 && c->ah == 3)
        return true; // BIOS typematic rate.
    if (n == 0x11) {
        c->ax = 0; // Borland installs its software floating-point unit.
        return true;
    }
    if (n == 0x1a && !c->ah) {
        unsigned ticks = elapsed / 54925;
        c->cx = ticks >> 16;
        c->dx = ticks;
        c->al = 0;
        return true;
    }
    if (n >= 0x34 && n <= 0x3e) {
        cpu_interrupt16(c, n, c->ip);
        return true;
    }
    if (n == 0x67)
        return dos_ems(c);
    if (n == 0x16 && mem_read16(c, 0, n * 4 + 2) != 0xf000) {
        cpu_interrupt16(c, n, c->ip);
        return true;
    }
    return false;
}
