#define EMS_FRAME 0xd000
#define EMS_PAGES 80
#define EMS_HANDLES 21 // MAIN uses up to twenty handles. DOS reserves handle zero.
#include "dos_ems.h"
#include "koei.h"

static bool save_file(const char *path) {
    return !SDL_strcasecmp(path, "SAVE.DAT") || !SDL_strcasecmp(path, "END.STA");
}

static void start_image(int id) {
    static const uint16_t entry[] = {0x100, 0x100, 0x479c, 0x47fc, 0x1d48};
    if (id == 0)
        memcpy(memory + 0xf000a, "EMMXXXX0", 8);
    koei_start(id, entry[id]);
}

static bool game_dos(CPU *c) {
    if (c->ah != 0x41)
        return koei_dos(c);

    // Only END may delete the five-byte record written by MAIN.
    unsigned at = seg_off(c->ds, c->dx);
    if (module != 4 || at > MEM_SIZE - sizeof "end.sta" ||
        memcmp(memory + at, "end.sta", sizeof "end.sta") || !SDL_RemovePath("end.sta")) {
        c->flags |= FLAG_CF;
        c->ax = 5;
    }
    return true;
}

static bool game_interrupt(CPU *c, unsigned n) {
    return n == 0x67 ? dos_ems(c) : koei_interrupt(c, n);
}
