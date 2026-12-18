#define EMS_PAGES 12
#define EMS_HANDLES 2
#include "dos_ems.h"

enum { SHELL = 0x200, MAIN = 0x8ac4 };
static CPU parent;

static int code_module(const CPU *c) {
    // Compare the original text routine's oversized clear after a stat message.
    if (trace && c->cs == MAIN && c->ip == 0xb2e && c->cx > 80)
        LOG("%llu clear %04x x %04x\n", elapsed, c->cx, c->dx);
    return module;
}

static bool allow_path(char *path) {
    if (!SDL_strncasecmp(path, "C:\\DRA4\\", 8))
        memmove(path, path + 8, strlen(path + 8) + 1);
    return !strpbrk(path, ":/\\");
}

static bool save_file(const char *path) {
    if (strlen(path) < 5 || path[4] < '0' || path[4] > '4')
        return false;
    return (!SDL_strncasecmp(path, "FLAG", 4) && !path[5]) ||
           (!SDL_strncasecmp(path, "UNIT", 4) && !SDL_strcasecmp(path + 5, ".DAT"));
}

static void start_image(int id) {
    if (!id) {
        psp = SHELL;
        cpu.ip = 0x100;
        memcpy(memory + 0xf000a, "EMMXXXX0", 8);
    } else {
        psp = images[id].base - 16;
        cpu.cs = MAIN;
        // EXEC uses the command tail that DRA4.COM copied to its own PSP.
        memcpy(memory + psp * 16 + 0x80, memory + SHELL * 16 + 0x80, 128);
    }
    cpu.ds = cpu.es = psp;
}

static void execute(CPU *c, const char *path) {
    if (module == 0 && !SDL_strcasecmp(path, "Pclogo.exe")) {
        c->flags |= FLAG_CF; // Optional logo absent from this release.
        c->ax = 2;
        return;
    }
    if (module || SDL_strcasecmp(path, "dra4.exe"))
        fail("Unexpected EXEC %s", path);
    parent = *c;
    cpu_init(c);
    c->mem = memory;
    load(1);
}

static void terminate(CPU *c) {
    LOG("%llu exit %d %04x\n", elapsed, module, c->ax);
    if (!module) {
        quit = 1;
        return;
    }
    *c = parent;
    module = 0;
    psp = SHELL;
}

// The font engine has a single 240 KiB XMS block. Handle zero names a
// conventional segment:offset pair in the XMS move descriptor.
static uint8_t font[240 * 1024];

static uint8_t *font_address(CPU *c, unsigned off, uint32_t size) {
    unsigned handle = mem_read16(c, c->ds, c->si + off);
    uint32_t pos = mem_read32(c, c->ds, c->si + off + 2);
    if (!handle)
        pos = seg_off(pos >> 16, pos & 0xffff);
    unsigned limit = handle ? sizeof font : MEM_SIZE;
    if (handle > 1 || pos > limit || size > limit - pos)
        fail("Invalid font move %u:%x length %u", handle, pos, size);
    return (handle ? font : memory) + pos;
}

void xms(CPU *c) {
    switch (c->ah) {
    case 9:
        if (c->dx > sizeof font / 1024)
            fail("Unexpected XMS allocation %u", c->dx);
        c->dx = 1;
        break;
    case 10:
        break;
    case 11: {
        unsigned size = mem_read32(c, c->ds, c->si);
        memmove(font_address(c, 10, size), font_address(c, 4, size), size);
        break;
    }
    default:
        fail("Unexpected XMS call %04x", c->ax);
    }
    c->ax = 1;
}

static bool interrupt_hook(CPU *c, unsigned n) {
    if (n == 0x10 && c->ax == 0x1800 && mem_read16(c, 0, 0x42) == MAIN) {
        cpu_interrupt16(c, n, c->ip);
        return true;
    }
    // Run the resident launcher up to its saved DOS vector. It changes the
    // child image once, on the first query for the BIOS tick callback.
    if (n == 0x21 && mem_read16(c, 0, 0x86) == SHELL) {
        cpu_interrupt16(c, n, c->ip);
        for (int i = 0; c->cs == SHELL; ++i) {
            if (i == 16)
                fail("Launcher stuck at %04x", c->ip);
            images[0].step(c);
        }
        if (c->cs != 0xf000 || c->ip != 0x21)
            missing(c);
        c->ip = pop16(c);
        c->cs = pop16(c);
        c->flags = pop16(c);
    }
    return false;
}

static bool game_dos(CPU *c) {
    if (c->ah == 0x0c) {
        keycode = 0;
        return true;
    }
    // The file error path restores text mode, prints DS:DX and waits for
    // acknowledgement. The caller discards AL and runs its normal cleanup.
    if (c->ah == 7 && c->cs == MAIN && c->ip == 0x6bf5) {
        if (headless && (!keycode || keycode >= 128)) {
            c->ip = 0x6bf1;
            return true;
        }
        unsigned addr = seg_off(c->ds, c->dx);
        char msg[96];
        SDL_snprintf(msg, sizeof msg, "File error in %.*s", (int)SDL_min(64, MEM_SIZE - addr),
                     (const char *)memory + addr);
        LOG("%llu %s\n", elapsed, msg);
        if (!headless)
            SDL_ShowSimpleMessageBox(SDL_MESSAGEBOX_ERROR, GAME_TITLE, msg, window);
        c->al = 13;
        return true;
    }
    return false;
}

static bool game_interrupt(CPU *c, unsigned n) {
    if (n == 0x67)
        return dos_ems(c);
    if (n == 0x2f) {
        switch (c->ax) {
        case 0x4300:
            c->al = 0x80;
            return true;
        case 0x4310:
            c->es = 0xf000;
            c->bx = 0x4300;
            return true;
        case 0x150b:
            c->ax = 0;
            c->bx = 0xadad;
            return true;
        case 0x1508:
            c->ax = 15;
            c->flags |= FLAG_CF;
            return true;
        }
    }
    if (n == 0x16) {
        switch (c->ah) {
        case 1:
            mem_write32(c, 0x40, 0x6c, elapsed / 54925);
            if (keycode && keycode < 128)
                c->flags &= ~FLAG_ZF;
            else
                c->flags |= FLAG_ZF;
            return true;
        case 0x11: // Main uses its own IRQ1 key state and drains the BIOS queue.
            c->flags |= FLAG_ZF;
            return true;
        case 0x13:
        case 0x14:
            c->dx = c->al = 0;
            return true;
        }
    }
    if (n == 0x29) {
        LOG("console %02x\n", c->al);
        return true;
    }
    return false;
}
