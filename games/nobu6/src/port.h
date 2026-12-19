#include "koei.h"
#include "dos_ems.h"

// MAIN polls INT 33h for coordinates but leaves the DOS pointer hidden.
#define SETUP_WINDOW nobu6_window
void nobu6_window(SDL_Window *window) {
    (void)window;
    SDL_ShowCursor();
}

static bool save_file(const char *path) {
    return !SDL_strcasecmp(path, "SAVEDAT.NB6");
}

static void start_image(int id) {
    static const uint16_t entry[] = {0x100, 0x100, 0, 0x2dba, 0xe44, 0x4ec};
    if (!id)
        memcpy(memory + 0xf000a, "EMMXXXX0", 8);
    if (id == 2) {
        // GRPDRV uninstalls itself on the second EXEC. Reloading into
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
    case 0x2a: {
        SDL_DateTime dt;
        SDL_Time now = 788918400000000000LL + elapsed * 1000; // Replay epoch 1995-01-01 UTC.
        if ((!headless && !SDL_GetCurrentTime(&now)) || !SDL_TimeToDateTime(now, &dt, !headless))
            fail("DOS date unavailable");
        c->cx = dt.year;
        c->dh = dt.month;
        c->dl = dt.day;
        c->al = dt.day_of_week;
        return true;
    }
    case 0x44:
        if (c->al != 8)
            return koei_dos(c);
        c->ax = 1; // IOCTL 4408h: the current drive is fixed.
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
    if (n == 0x67 && c->ah == 0x44) {
        ems_int67(c->mem, &c->ax, &c->bx, &c->dx);
        // The last group of four windows may extend past the handle.
        // The DOS caller receives status 8Ah for each unused window.
        if (c->ah && c->ah != 0x8a)
            fail("EMS map error %x page %u handle %u", c->ah, c->bx, c->dx);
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
