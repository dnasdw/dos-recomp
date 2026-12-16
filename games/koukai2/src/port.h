#include "koei.h"

static bool save_file(const char *path) { return !SDL_strcasecmp(path, "KOUKAI2.DAT"); }

static void start_image(int id) {
    static const uint16_t entry[] = {0x100, 0x100, 0x2d1e, 0x3374, 0x6734};
    koei_start(id, entry[id]);
}

static bool game_dos(CPU *c) { return koei_dos(c); }

static bool game_interrupt(CPU *c, unsigned n) { return koei_interrupt(c, n); }
