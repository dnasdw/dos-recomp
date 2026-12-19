#define DOS_SVGA_61
#include "bios_keyboard.h"
#define xms xms_service
#include "dos_xms.h"
#undef xms

void xms(CPU *c) {
    if (c->ah != 14) {
        xms_service(c);
        return;
    }
    // MAIN queries the free handle count before caching game resources.
    unsigned h = c->dx;
    c->bl = 0;
    for (unsigned i = 1; i < SDL_arraysize(blocks_xms); i++)
        c->bl += !blocks_xms[i].size;
    c->bh = 0;
    if (h >= SDL_arraysize(blocks_xms) || !blocks_xms[h].size) {
        c->ax = 0;
        c->bl = 0xa2;
    } else {
        c->ax = 1;
        c->dx = blocks_xms[h].size / 1024;
    }
}

static CPU parent;
static uint16_t parent_heap, status;

static int code_module(CPU *c) {
    static unsigned long long next_tick = 54925;
    if (elapsed >= next_tick) {
        next_tick += 54925;
        mem_write32(c, 0x40, 0x6c, mem_read32(c, 0x40, 0x6c) + 1);
    }
    return c->cs < images[1].base ? 0 : module;
}

static bool allow_path(char *path) {
    return !strpbrk(path, ":/\\");
}

static bool save_file(const char *path) {
    return !SDL_strcasecmp(path, "SAVEFILE");
}

static void start_image(int id) {
    static const uint16_t entry[] = {
        0x2ab, 0x110e, 0x1b96, 0xf2e, 0x6d0, 0x391, 0x2d45, 0xa801, 0x5cfa, 0x944};
    cpu.ds = cpu.es = psp = images[id].base - 16;
    cpu.ip = entry[id];
    cpu.ax = 0;
    memset(memory + psp * 16, 0, 256);
    mem_write16(&cpu, psp, 0x2c, 0x180);
    mem_write16(&cpu, psp, 0x80, 0x0d00);
    if (!id) {
        mem_write16(&cpu, 0x180, 2, 1);
        mem_write16(&cpu, 0x40, 0x1a, 0x1e);
        mem_write16(&cpu, 0x40, 0x1c, 0x1e);
        mem_write16(&cpu, 0x40, 0x4a, 80);
        mem_write8(&cpu, 0x40, 0x84, 24);
    }
}

static void execute(CPU *c, const char *path) {
    static const char *names[] = {"TITLE2.EXE", "TITLE3.EXE", "ROLE.EXE", "SHOWNAME.EXE",
                                  "MARKV.EXE", "SANGOKU2.EXE", "FIGHT.EXE", "REVIEW.EXE", "THANK.EXE"};
    for (int i = 0; !module && i < SDL_arraysize(names); i++) {
        if (SDL_strcasecmp(names[i], path))
            continue;
        parent = *c;
        parent_heap = heap;
        uint16_t off = mem_read16(c, c->es, c->bx + 2);
        uint16_t seg = mem_read16(c, c->es, c->bx + 4);
        unsigned len = mem_read8(c, seg, off);
        if (len > 126)
            fail("Bad command tail for %s", path);
        int child = i + 1;
#ifdef DOS_COVERAGE
        // Only the machine-speed-dependent alternate intro needs a special entry.
        if (replay_entry == 1) {
            child = 1;
            replay_entry = 0;
        }
#endif
        load(child);
        for (unsigned j = 0; j < len + 2; j++)
            mem_write8(c, psp, 0x80 + j, mem_read8(c, seg, off + j));
        return;
    }
    fail("Unexpected EXEC %s", path);
}

static void terminate(CPU *c) {
    LOG("exit %d %04x\n", module, c->ax);
    if (!module) {
        quit = 1;
        return;
    }
    status = c->al;
    *c = parent;
    module = 0;
    psp = images[0].base - 16;
    heap = parent_heap;
    mouse_mask = 0;
}

static bool game_dos(CPU *c) {
    switch (c->ah) {
    case 0x29: // Default FCBs are unused. Pascal reads the PSP command tail.
        c->al = 0;
        return true;
    case 0x44:
        c->dx = c->bx < 5 ? 0x80 : 0;
        return true;
    case 0x4d:
        c->ax = status;
        return true;
    }
    return false;
}

static bool game_interrupt(CPU *c, unsigned n) {
    if (n == 0x2f && c->ax == 0x4300) {
        c->al = 0x80;
        return true;
    }
    if (n == 0x2f && c->ax == 0x4310) {
        c->es = 0xf000;
        c->bx = 0x4310;
        return true;
    }
    if (n == 0x61 || n == 0x62 || n == 0x65 || n == 0x66) {
        cpu_interrupt16(c, n, c->ip);
        return true;
    }
    if (n == 0x16 && c->ah == 3)
        return true;
    if (n == 0x16 && !c->ah && c->ip == 0x32a &&
        mem_read16(c, 0x40, 0x1a) == mem_read16(c, 0x40, 0x1c)) {
        c->ip = 0x326; // ReadKey waits for input while the timer and audio run.
        return true;
    }
    return bios_keyboard(c, n);
}
