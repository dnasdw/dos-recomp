#include "dos_ems.h"
#include "bios_keyboard.h"

static int code_module(CPU *c) {
    if (module == DOS_PRELUDE_IMAGE)
        return module;
    // The original loader fills DS:345A and DS:350E with driver segments.
    if (c->cs == 0x200 || c->cs == psp)
        return 0;
    if (c->cs && c->cs == mem_read16(c, 0x11f6, 0x345a))
        return 1;
    if (c->cs && c->cs == mem_read16(c, 0x11f6, 0x350e))
        return 2;
    missing(c);
    return 0;
}

static bool save_file(const char *path) {
    return !SDL_strncasecmp(path, "DUNE23S", 7) && path[7] >= '0' && path[7] <= '9' &&
           !SDL_strcasecmp(path + 8, ".SAV");
}

static bool allow_path(const char *path) {
    return !strpbrk(path, "/\\:");
}

static void start_image(int id) {
    static const char tail[] = " CHI VGA SDB2227 EMS 386\r";
    if (id == DOS_PRELUDE_IMAGE) {
        cpu.ds = cpu.es = psp = images[id].base - 16;
        mem_write8(&cpu, psp, 0x81, 13);
    } else {
        cpu.ds = cpu.es = psp = images[id].base;
        cpu.cs = psp + 16;
        memory[psp * 16 + 0x80] = sizeof tail - 2;
        memcpy(memory + psp * 16 + 0x81, tail, sizeof tail - 1);
    }
    mem_write16(&cpu, 0x40, 0x1a, 0x1e);
    mem_write16(&cpu, 0x40, 0x1c, 0x1e);
    mem_write16(&cpu, 0x40, 0x63, 0x3d4);
}

static void execute(CPU *c, const char *path) { fail("Unexpected EXEC %s", path); }
static void terminate(CPU *c) { quit = 1; }

static bool bios_service(CPU *c) {
    if (c->ip == 9)
        bios_key(keycode);
    if (c->ip != 0xfff0)
        return false;
    quit = 1;
    return true;
}

static bool game_dos(CPU *c) {
    switch (c->ah) {
    case 0x0e: // Select the local DOS drive.
        c->al = 3;
        return true;
    case 0x33: // No DOS Ctrl-Break processing.
        return true;
    case 0x34: // InDOS flag, clear outside DOS.
        c->es = 0x100;
        c->bx = 0;
        return true;
    case 0x0c:
        first = last;
        c->flags |= FLAG_ZF;
        return true;
    }
    return false;
}

static bool game_interrupt(CPU *c, unsigned n) {
    if (n == 0x67)
        return dos_ems(c);
    // Re-enter blocking INT 16h reads until IRQ1 delivers a key.
    if (bios_keyboard(c, n)) {
        if (!c->ah && (c->flags & FLAG_ZF))
            c->ip -= 2;
        return true;
    }
    return false;
}
