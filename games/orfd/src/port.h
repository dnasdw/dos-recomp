#define DOS_VGA_70HZ
#include "dos_ems.h"
#include "disc.h"

static CPU resident;
static uint16_t resident_heap;

static int code_module(CPU *c) {
    return c->cs < images[1].base ? 0 : module;
}

static bool save_file(const char *path) {
    return strlen(path) == 12 && !SDL_strncasecmp(path, "APPARE0", 7) &&
           path[7] >= '1' && path[7] <= '8' && !SDL_strcasecmp(path + 8, ".SAV");
}

static bool allow_path(char *path) {
    if (!SDL_strncasecmp(path, "C:", 2) || !SDL_strncasecmp(path, "A:", 2))
        memmove(path, path + 2, strlen(path + 2) + 1);
    return !SDL_strcasecmp(path, GAME_ARCHIVE) || save_file(path);
}

static void start_image(int id) {
    cpu.ds = cpu.es = psp = images[id].base - 16;
    if (!id) {
        disc = game_file("ORFD.BIN", "rb");
        if (!disc || SDL_GetIOSize(disc) != (Sint64)tracks[SDL_arraysize(tracks) - 1] * 2352)
            fail("Check ORFD.bin");
        static const char env[] = "BLASTER=A220 I5 D1 T3\0";
        memcpy(memory + 0x1000, env, sizeof env);
        mem_write16(&cpu, psp, 0x2c, 0x100);
    }
}

static void execute(CPU *c, const char *path) {
    static const char *names[] = {"ORTITLE.DAT", "ORFIELD.DAT", "ORBTL.DAT", "SFIGHT.DAT",
                                  "NEKORUN.DAT", "OPENING.DAT", "ENDING.DAT"};
    if (!module)
        for (int i = 0; i < SDL_arraysize(names); ++i)
            if (!SDL_strcasecmp(path, names[i])) {
                resident = *c;
                resident_heap = heap;
                load(i + 1);
                return;
            }
    fail("Unsupported EXEC %s", path);
}

static void terminate(CPU *c) {
    if (!module) {
        quit = 1;
        return;
    }
    *c = resident;
    module = 0;
    psp = images[0].base - 16;
    heap = resident_heap;
    block_count = 0;
}

static bool game_dos(CPU *c) {
    if (c->ah == 0x1a)
        return true;
    if (c->ah == 2) {
        LOG("%c", c->dl);
        return true;
    }
    return false;
}

static bool game_interrupt(CPU *c, unsigned n) {
    if (n == 0x67) {
        // The title unmaps the sample window before owning any EMS handle.
        if (c->ah == 0x44 && c->bx == 0xffff && !c->dx) {
            uint16_t handle = mem_read16(c, 0, 0x3f2);
            ems_int67(c->mem, &c->ax, &c->bx, &handle);
            return true;
        }
        return dos_ems(c);
    }
    if (n == 0x16 && c->ah == 1) {
        c->flags |= FLAG_ZF;
        return true;
    }
    if (n >= 0xf0 && n <= 0xf2) {
        cpu_interrupt16(c, n, c->ip);
        return true;
    }
    if (n == 0x2f && c->ax == 0x1500) {
        c->bx = 1;
        c->cx = 3;
        return true;
    }
    if (n == 0x2f && c->ax == 0x1501) {
        mem_write8(c, c->es, c->bx, 0);
        mem_write32(c, c->es, c->bx + 1, 0xf0001000);
        mem_write16(c, 0xf000, 0x1006, 0x1001);
        mem_write16(c, 0xf000, 0x1008, 0x1002);
        return true;
    }
    return false;
}
