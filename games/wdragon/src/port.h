#include "bios_keyboard.h"

static CPU shell;
static unsigned status;

static bool map_coordinates;
static void mouse_input(int x, int y, int state);

static bool interrupt_hook(CPU *c, unsigned n) {
    if (n == 0x33 && (c->ax == 7 || !c->ax))
        map_coordinates = module == 6 && c->ax == 7 && c->dx == 0x17ff;
    return false;
}

// The map scrolls a 640x400 viewport within the DOS mouse driver's range.
// Menu coordinates are relative to the same viewport, 40 rows below the top.
static void game_mouse_point(int x, int y, int state) {
    x = SDL_clamp(x, 0, 639);
    if (module == 6) {
        y = SDL_clamp(y - 40, 0, 399);
        if (map_coordinates) {
            x += mem_read16(&cpu, images[6].base, 0x9882);
            y += mem_read16(&cpu, images[6].base, 0x9884);
        }
    }
    mouse_input(SDL_clamp(x, 0, 0x17ff), SDL_clamp(y, 0, module == 6 ? 0x101f : 479), state);
}

static int code_module(CPU *c) {
    for (int id = 0; id <= 3; ++id)
        if (c->cs == images[id].base)
            return id;
    return module;
}

static bool allow_path(char *path) {
    if (strpbrk(path, ":/\\"))
        return false;
    char *out = path;
    for (char *s = path; *s; ++s)
        if (*s != ' ')
            *out++ = *s;
    *out = 0;
    return true;
}

static bool save_file(const char *path) { return !SDL_strcasecmp(path, "SAVE.DAT"); }

static void start_image(int id) {
    // EXEC replaces the transient arena. Resident drivers have fixed segments.
    block_count = 0;
    bool com = id == 0 || id == 3;
    psp = cpu.cs - (com ? 0 : 16);
    cpu.ds = cpu.es = psp;
    cpu.ip = com ? 0x100 : id == 2 ? 0x11e : 0;
    memset(memory + psp * 16, 0, 256);
    mem_write16(&cpu, psp, 0x2c, 0x260);
    heap = cpu.cs + ((images[id].size + 15) >> 4) + 2;
    if (!com && cpu.ss + (cpu.sp >> 4) >= heap)
        heap = cpu.ss + (cpu.sp >> 4) + 1;
    if (!id) {
        mem_write16(&cpu, 0x40, 0x1a, 0x1e);
        mem_write16(&cpu, 0x40, 0x1c, 0x1e);
    }
}

static void execute(CPU *c, const char *path) {
    static const char *names[] = {"", "YNFONT.EXE", "STR.EXE", "YNSOUND.COM", "LOGO.EXE",
                                  "D7OPEN.EXE", "KI.EXE", "D7END.EXE", "D7OVER.EXE"};
    char name[64];
    SDL_strlcpy(name, path, sizeof name);
    if (!module && allow_path(name)) {
        for (int i = 1; i < IMAGE_COUNT; ++i) {
            if (SDL_strcasecmp(name, names[i]))
                continue;
            shell = *c;
            unsigned tail = mem_read16(c, c->es, c->bx + 2);
            cpu_init(c);
            c->mem = memory;
            // The second EXEC removes the resident driver. Both copies share
            // a dispatch address, so retain the resident's saved vector and PSP.
            bool uninstall = (i == 2 && mem_read16(c, 0, 4 * 0x15 + 2) == images[i].base) ||
                             (i == 3 && mem_read16(c, 0, 4 * 0x61 + 2) == images[i].base);
            uint16_t seg = images[i].base, offset = i == 2 ? 4 : 0xb5e;
            uint32_t vector = mem_read32(c, seg, offset);
            uint32_t owner = mem_read32(c, seg, 0x10);
            load(i);
            if (uninstall) {
                mem_write32(c, seg, offset, vector);
                if (i == 2)
                    mem_write32(c, seg, 0x10, owner);
            }
            if (tail) {
                const uint8_t *line = memory + shell.cs * 16 + tail;
                memcpy(memory + psp * 16 + 128, line, SDL_min(line[0], 126) + 2);
            }
            return;
        }
    }
    fail("Unexpected EXEC %s", name);
}

static void terminate(CPU *c) {
    LOG("%llu exit %d %04x\n", elapsed, module, c->ax);
    if (!module) {
        quit = 1;
        return;
    }
    status = c->al;
    *c = shell;
    module = 0;
    psp = shell.cs;
    mouse_mask = 0;
}

static bool game_dos(CPU *c) {
    switch (c->ah) {
    case 0x2a:
        c->cx = 1995;
        c->dx = 0x0412;
        c->al = 2;
        break;
    case 0x44:
        if (c->al != 0)
            return false;
        c->dx = c->bx < 5 ? 0x80d3 : 2;
        break;
    case 0x31: terminate(c); break;
    case 0x4d: c->ax = status; break;
    default: return false;
    }
    return true;
}

static bool game_interrupt(CPU *c, unsigned n) {
    if (n == 0x15 || n == 0x50 || n == 0x61) {
        cpu_interrupt16(c, n, c->ip);
        return true;
    }
    if (n == 0x1a && c->ah == 2) {
        unsigned seconds = elapsed / 1000000;
        c->ch = 0x12;
        c->cl = ((seconds / 600) % 6) * 16 + (seconds / 60) % 10;
        c->dh = ((seconds / 10) % 6) * 16 + seconds % 10;
        c->dl = 0;
        c->flags &= ~FLAG_CF;
        return true;
    }
    if (n == 0x1a && c->ah == 0) {
        c->cx = 0;
        c->dx = elapsed / 54925;
        c->al = 0;
        c->flags &= ~FLAG_CF;
        return true;
    }
    return (n == 0x16 && c->ah == 3) || bios_keyboard(c, n);
}
