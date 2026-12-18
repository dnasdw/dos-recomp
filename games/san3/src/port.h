#include "koei.h"
#include "dos_ems.h"

static bool save_file(const char *path) {
    return !SDL_strcasecmp(path, "SANGOKU3.SAV") || !SDL_strcasecmp(path, "NBDATA.DAT");
}

static void start_image(int id) {
    static const uint16_t entry[] = {0x100, 0x100, 0x31c6, 0x41cc, 0x3352};
    if (!id)
        memcpy(memory + 0xf000a, "EMMXXXX0", 8);
    koei_start(id, entry[id]);
}

static bool game_dos(CPU *c) {
#ifdef DOS_COVERAGE
    // The shared KOEI replay skips MAIN with result 1. SAN3 starts END on zero.
    if (replay_entry && !module && c->ah == 0x4d && result == 1)
        result = 0;
#endif
    if (c->ax == 0x0c00) {
        mem_write16(c, 0x40, 0x1a, mem_read16(c, 0x40, 0x1c));
        return true;
    }
    return koei_dos(c);
}

static uint8_t bcd(unsigned n) { return (n / 10) * 16 + n % 10; }

static bool game_interrupt(CPU *c, unsigned n) {
    // FMDRV copies the DOS service vector to INT 3 before installing itself.
    if (n == 3) {
        interrupt(c, 0x21);
        return true;
    }
    if (n == 0x16 && c->ah == 0x13)
        return true;
    if (n == 0x67 && c->ah == 0x44 && !c->dx) {
        // MAIN 28B5:5BFF maps a portrait page even when its buffer is in
        // conventional memory. The caller ignores the invalid-handle status.
        ems_int67(c->mem, &c->ax, &c->bx, &c->dx);
        return true;
    }
    if (n == 0x67)
        return dos_ems(c);
    if (n == 0x1a && c->ah == 2) {
        unsigned seconds = elapsed / 1000000;
        SDL_Time now;
        if (!headless && SDL_GetCurrentTime(&now))
            seconds = now / 1000000000;
        c->ch = bcd(seconds / 3600 % 24);
        c->cl = bcd(seconds / 60 % 60);
        c->dh = bcd(seconds % 60);
        c->dl = 0;
        c->flags &= ~FLAG_CF;
        return true;
    }
    return koei_interrupt(c, n);
}
