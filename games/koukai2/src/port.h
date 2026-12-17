#include "koei.h"

static bool save_file(const char *path) { return !SDL_strcasecmp(path, "KOUKAI2.DAT"); }

static void start_image(int id) {
    static const uint16_t entry[] = {0x100, 0x100, 0x2d1e, 0x3374, 0x6734};
#ifdef DOS_COVERAGE
    if (id == 4 && replay_entry) {
        // INT 65h preserves the name and three MAIN result words for END.
        unsigned captain = replay_entry - 1;
        memset(memory + 0x21f3, ' ', 21);
        mem_write16(&cpu, 0x200, 0x208, captain);
        mem_write16(&cpu, 0x200, 0x20a, captain);
        mem_write16(&cpu, 0x200, 0x20c, ((captain << 7) | captain) ^ 0x1565);
    }
#endif
    koei_start(id, entry[id]);
}

static bool game_dos(CPU *c) { return koei_dos(c); }

static bool game_interrupt(CPU *c, unsigned n) { return koei_interrupt(c, n); }
