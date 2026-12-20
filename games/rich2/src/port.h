#include "bios_keyboard.h"
#include "quickbasic.h"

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
    if (quickbasic_run(c))
        interrupt(c, 0x21);
    return module;
}

static void terminate(CPU *c) {
    LOG("exit %04x\n", c->ax);
    quit = 1;
}

static bool game_dos(CPU *c) {
    if (quickbasic_dos(c))
        return true;
    switch (c->ah) {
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

#define interrupt_hook quickbasic_video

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
