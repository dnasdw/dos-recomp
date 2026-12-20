#include "bios_keyboard.h"

static bool allow_path(char *path) {
    if (!SDL_strncasecmp(path, "C:", 2))
        memmove(path, path + 2, strlen(path + 2) + 1);
    if (*path == '\\')
        memmove(path, path + 1, strlen(path));
    return !strpbrk(path, ":/\\");
}

static bool save_file(const char *path) {
    return !SDL_strncasecmp(path, "SAVE_", 5) && path[5] >= '1' && path[5] <= '6' &&
           !SDL_strcasecmp(path + 6, ".DSK");
}

static void start_image(int id) {
    // Colour VGA switch settings for the BASIC display probe.
    mem_write8(&cpu, 0x40, 0x88, 0x09);
    cpu.cs = id ? 0x286a : 0x59a;
    cpu.ip = id ? 0x9d2 : 0x826;
    cpu.ds = cpu.es = psp = images[id].base - 16;
    // QuickBASIC scans the PSP memory control block before RUN. The
    // host tracks the rest of the arena separately from guest memory.
    mem_write8(&cpu, psp - 1, 0, 'Z');
    mem_write16(&cpu, psp, 0x2c, 0x180);
    mem_write16(&cpu, psp, 0x80, 0x0d00);
    mem_write16(&cpu, 0x180, 2, 1);
    strcpy((char *)memory + 0x1804, id ? "C:\\RUN.EXE" : "C:\\SS.EXE");
    mem_write16(&cpu, 0x40, 0x1a, 0x1e);
    mem_write16(&cpu, 0x40, 0x1c, 0x1e);
}

static void execute(CPU *c, const char *path) {
    const char *name = strrchr(path, '\\');
    if (module || c->ax != 0x4b03 || SDL_strcasecmp(name ? name + 1 : path, "RUN.EXE"))
        fail("Unexpected EXEC %s", path);
    load(1);
}

static int code_module(CPU *c) {
    // RUN moves the overlay loader above both images. The stub starts with
    // PUSH CS / POP DS / INT 21h and transfers to the packed entry on success.
    if (!c->ip && c->cs > 0x9000 && c->cs < 0xa000 && c->ax == 0x4b03 &&
        mem_read32(c, c->cs, 0) == 0x21cd1f0e) {
        c->ds = c->cs;
        interrupt(c, 0x21);
    }
    return module;
}

static void terminate(CPU *c) {
    LOG("exit %04x\n", c->ax);
    quit = 1;
}

static bool game_dos(CPU *c) {
    switch (c->ah) {
    case 0x52: // DOS list of lists, first MCB at ES:[BX-2]
        c->es = 0x170;
        c->bx = 2;
        mem_write16(c, c->es, 0, psp - 1);
        return true;
    case 0x36:
        c->ax = 8;
        c->bx = 8192;
        c->cx = 512;
        c->dx = 16384;
        return true;
    case 0x47:
        mem_write8(c, c->ds, c->si, 0);
        return true;
    case 0x29: // RUN has an empty command tail and two blank FCBs.
        c->al = 0;
        return true;
    case 0x67: // The requested 20 handles fit the host table.
    case 0x1a: // Restore PSP transfer area.
    case 0x33:
        return true;
    case 0x06:
        LOG("%c", c->dl);
        return true;
    case 0x44:
        // QuickBASIC checks bits 0 and 1 as well as the device bit.
        // Without CON input/output it reads INKEY$ from a redirected file.
        c->dx = c->bx < 3 ? 0x83 : c->bx < 5 ? 0x80 : 0;
        return true;
    }
    return false;
}

static bool interrupt_hook(CPU *c, unsigned n) {
    // QuickBASIC checks VGA support and the current display combination.
    if (n == 0x10 && c->ah == 0x1b && !c->bx) {
        mem_write16(c, c->es, c->di, 0x100);
        mem_write16(c, c->es, c->di + 2, 0xf000);
        mem_write16(c, 0xf000, 0x100, 0xffff);
        mem_write8(c, 0xf000, 0x102, 0x0f);
        mem_write8(c, c->es, c->di + 0x25, 8);
        mem_write8(c, c->es, c->di + 0x31, 3);
        c->al = 0x1b;
        return true;
    }
    return false;
}

static bool game_interrupt(CPU *c, unsigned n) {
    if (n >= 0x34 && n <= 0x3c) {
        cpu_interrupt16(c, n, c->ip);
        return true;
    }
    if (n == 0x2f && c->ax == 0x4300) {
        c->al = 0;
        return true;
    }
    if (n == 0x11) {
        c->ax = 0;
        return true;
    }
    if (n == 0x2a)
        return true;
    return bios_keyboard(c, n);
}
