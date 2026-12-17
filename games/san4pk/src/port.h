#define DOS_MOUSE_CHAIN 1
#define KOEI_GRAPHICS_DRIVER "GRP600C.EXE"
#include "koei.h"
#include "dos_ems.h"

static bool save_file(const char *path) {
    return !SDL_strcasecmp(path, "SAVEDAT.S4") || !SDL_strcasecmp(path, "SWAPFILE.S4") ||
           !SDL_strcasecmp(path, "NBDATA.S4");
}

static void start_image(int id) {
    static const uint16_t entry[] = {0x100, 0x100, 0, 0x1050, 0x377c, 0x122e};
    if (!id)
        memcpy(memory + 0xf000a, "EMMXXXX0", 8);
    if (id == 2) {
        // GRP600C uninstalls itself on the second EXEC. Reloading into
        // the same slot overwrites its saved INT 18h vector at CS:0014.
        static uint32_t previous;
        if (mem_read16(&cpu, 0, 4 * 0x18 + 2) == images[id].base)
            mem_write32(&cpu, images[id].base, 0x14, previous);
        else
            previous = mem_read32(&cpu, 0, 4 * 0x18);
    }
    koei_start(id, entry[id]);
}

static bool game_dos(CPU *c) {
    switch (c->ah) {
    case 0x0c:
        if (c->al)
            return false;
        mem_write16(c, 0x40, 0x1a, mem_read16(c, 0x40, 0x1c));
        return true;
    case 0x36:
        c->ax = 8;
        c->bx = 8192;
        c->cx = 512;
        c->dx = 16384;
        return true;
    case 0x38:
        c->bx = 886; // Taiwan
        return true;
    }
    return koei_dos(c);
}

static bool game_interrupt(CPU *c, unsigned n) {
    if (n == 0x2f && c->ax == 0x1500) {
        c->bx = 0; // No MSCDEX drives.
        return true;
    }
    if (n == 0x67)
        return dos_ems(c);
    if (n == 0x15 && c->ax == 0x5000) {
        c->flags |= FLAG_CF; // Use the graphics driver's built-in glyphs.
        return true;
    }
    if (n == 0x16) {
        if (c->ah == 0x13)
            return true;
        if (c->ah == 0x12) {
            c->ax = 0;
            return true;
        }
        if (c->ah == 0x10 || c->ah == 0x11)
            c->ah &= 1;
    }
    return koei_interrupt(c, n);
}
