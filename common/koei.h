// The KOEI shell and resident drivers stay below the arena shared by OPEN, MAIN and END.
static CPU launcher;
static uint16_t result, parent_heap;

static int code_module(const CPU *c) {
    if (c->cs == images[0].base)
        return 0;
    if (c->cs == images[1].base)
        return 1;
#ifdef KOEI_GRAPHICS_DRIVER
    if (c->cs == images[2].base)
        return 2;
#endif
    return module;
}

static bool allow_path(char *path) {
    if (!SDL_strncasecmp(path, "C:", 2))
        memmove(path, path + 2, strlen(path + 2) + 1);
    return !strpbrk(path, ":/\\");
}

static void koei_start(int id, uint16_t ip) {
    if (id == 0) {
        mem_write16(&cpu, 0x40, 0x1a, 0x1e);
        mem_write16(&cpu, 0x40, 0x1c, 0x1e);
    }
    cpu.ip = ip;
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
    static const char *children[] = {
        "FMDRV.COM",
#ifdef KOEI_GRAPHICS_DRIVER
        KOEI_GRAPHICS_DRIVER,
#endif
        "OPEN.EXE", "MAIN.EXE", "END.EXE"};
    for (int i = 0; !module && i < SDL_arraysize(children); i++) {
        if (!SDL_strcasecmp(path, children[i])) {
#ifdef DOS_COVERAGE
            // Simulate MAIN returning the ending status. The DOS shell still
            // tests AL and starts END with the installed resident drivers.
            if (replay_entry && !SDL_strcasecmp(path, "MAIN.EXE")) {
                result = 1;
                return;
            }
#endif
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

static bool koei_dos(CPU *c) {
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

#include "bios_keyboard.h"

static bool koei_interrupt(CPU *c, unsigned n) {
    if (n == 0x65 || n == 0x66) {
        push16(c, c->flags);
        c->flags &= ~FLAG_IF;
        push16(c, c->cs);
        push16(c, c->ip);
        c->cs = mem_read16(c, 0, 4 * n + 2);
        c->ip = mem_read16(c, 0, 4 * n);
        return true;
    }
    return bios_keyboard(c, n);
}
