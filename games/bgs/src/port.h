#include "bios_keyboard.h"

// GS tracks program PIT periods down to 124 counts. Poll between ticks
// so MIDI IRQs leave time for mouse and keyboard input.
#define DOS_TICKS_PER_MS 20
#define DOS_IRQ0_EOI
#define DOS_REQUIRE_MPU
static bool mpu_present;
#define VGA_EGA_PALETTE

static const char *programs[] = {
    "BGS.COM", "FLI.EXE", "MUSIC.EXE", "SPIC.EXE", "SHL.EXE", "GSOP.EXE",
    "ICATCH.EXE", "MENU.EXE", "MAIN.EXE", "SELL.EXE", "MEND.EXE", "GSEND.EXE"
};
static struct {
    CPU cpu;
    int id;
    uint16_t psp, heap;
} parents[3];
static int depth, status;
static unsigned char tail[128];

static bool allow_path(char *path) {
    return !strpbrk(path, ":/\\");
}

static bool save_file(const char *path) {
    return !SDL_strcasecmp(path, "SAVEUSER.TMP") ||
           !SDL_strcasecmp(path, "USER00.TBL") || !SDL_strcasecmp(path, "USER01.TBL") ||
           !SDL_strcasecmp(path, "USER02.TBL") || !SDL_strcasecmp(path, "CONFIG.INI");
}

static uint16_t driver_cs;

static int code_module(CPU *c) {
    if (driver_cs && c->cs == driver_cs)
        return 12;
    if (!c->ip && c->cs >= heap && c->cs < 0xa000 &&
        !memcmp(memory + c->cs * 16, images[12].data, images[12].size)) {
        driver_cs = c->cs;
        LOG("CTMIDI at %04x\n", driver_cs);
        return 12;
    }
    return module;
}

static void start_image(int id) {
    driver_cs = 0;
    psp = images[id].base - (id ? 16 : 0);
    cpu.ds = cpu.es = psp;
    cpu.ax = 0;
    heap = cpu.ss + (cpu.sp >> 4) + 1;
    block_count = 0;
    memset(memory + psp * 16, 0, 256);
    mem_write16(&cpu, psp, 0x2c, 0x180);
    memcpy(memory + 0x1800, "PATH=C:\\\0\0\1\0", 12);
    strcpy((char *)memory + 0x180c, programs[id]);
    memcpy(memory + psp * 16 + 128, tail, sizeof tail);
    if (!id) {
        mpu_present = true;
        cpu.ip = 0x100;
        mem_write16(&cpu, 0x40, 0x1a, 0x1e);
        mem_write16(&cpu, 0x40, 0x1c, 0x1e);
    } else if (id == 6) {
        cpu.cs += 0xb7;
        cpu.ip = 0x13c;
    }
}

static void execute(CPU *c, const char *path) {
    for (int id = 1; id < SDL_arraysize(programs); ++id) {
        if (SDL_strcasecmp(path, programs[id]))
            continue;
        if (depth == SDL_arraysize(parents))
            fail("Unexpected nested EXEC %s", path);
        parents[depth].cpu = *c;
        parents[depth].id = module;
        parents[depth].heap = heap;
        parents[depth++].psp = psp;
        uint16_t off = mem_read16(c, c->es, c->bx + 2);
        uint16_t seg = mem_read16(c, c->es, c->bx + 4);
        for (int i = 0; i < 128; ++i)
            tail[i] = mem_read8(c, seg, off + i);
        load(id);
        return;
    }
    fail("Unexpected EXEC %s", path);
}

static void terminate(CPU *c) {
    status = c->al;
    LOG("exit %d status %02x\n", module, status);
    if (!depth) {
        quit = 1;
        return;
    }
    *c = parents[--depth].cpu;
    module = parents[depth].id;
    heap = parents[depth].heap;
    psp = parents[depth].psp;
    block_count = mouse_mask = 0;
}

static bool game_dos(CPU *c) {
    switch (c->ah) {
    case 0x0c:
        mem_write16(c, 0x40, 0x1a, mem_read16(c, 0x40, 0x1c));
        return true;
    case 0x0b:
        c->al = mem_read16(c, 0x40, 0x1a) != mem_read16(c, 0x40, 0x1c) ? 0xff : 0;
        return true;
    case 0x2a:
        c->cx = 1995;
        c->dx = 0x0101;
        c->al = 0;
        return true;
    case 2:
    case 0x33:
    case 0x67:
        return true;
    case 0x43: {
        unsigned addr = seg_off(c->ds, c->dx);
        unsigned limit = SDL_min(64, MEM_SIZE - addr);
        char name[64];
        if (c->al || strnlen((char *)memory + addr, limit) == limit) {
            c->flags |= FLAG_CF;
            c->ax = 5;
            return true;
        }
        SDL_strlcpy(name, (char *)memory + addr, sizeof name);
        SDL_IOStream *f = allow_path(name) && !strstr(name, "..") ? game_file(name, "rb") : NULL;
        if (!f) {
            c->flags |= FLAG_CF;
            c->ax = 2;
            return true;
        }
        SDL_CloseIO(f);
        c->cx = 0x20;
        return true;
    }
    case 0x44:
        c->dx = c->bx < 5 ? 0x80d3 : 0;
        return true;
    case 0x4d:
        c->ax = status;
        return true;
    case 0x58:
        c->flags |= FLAG_CF;
        c->ax = 1;
        return true;
    }
    return false;
}

static bool interrupt_hook(CPU *c, unsigned n) {
    if (n == 0x10 && c->ah == 0)
        LOG("mode %x\n", c->al);
    if (n == 0x21 && c->ah == 0x40 && c->bx < 5) {
        c->ax = c->cx;
        c->flags &= ~FLAG_CF;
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
    if (n == 0x1a && !c->ah) {
        unsigned ticks = elapsed / 54925;
        c->ax = 0;
        c->dx = ticks;
        c->cx = ticks >> 16;
        return true;
    }
    return bios_keyboard(c, n);
}

enum { XMS_BASE = 0x100000, XMS_SIZE = 8 * 1024 * 1024 };
static uint8_t extended[XMS_SIZE];
static struct {
    unsigned start, size;
} blocks_xms[32];

static uint8_t *move_address(CPU *c, unsigned off, unsigned size) {
    unsigned handle = mem_read16(c, c->ds, c->si + off);
    unsigned pos = mem_read32(c, c->ds, c->si + off + 2);
    if (!handle)
        pos = seg_off(pos >> 16, pos);
    if (handle >= SDL_arraysize(blocks_xms))
        fail("Invalid XMS handle %u", handle);
    unsigned limit = handle ? blocks_xms[handle].size : MEM_SIZE;
    if (pos > limit || size > limit - pos)
        fail("Invalid XMS move %u:%x length %u", handle, pos, size);
    return (handle ? extended + blocks_xms[handle].start : memory) + pos;
}

void xms(CPU *c) {
    unsigned h = c->dx;
    switch (c->ah) {
    case 8:
    case 9: {
        // The game allocates its buffers together and releases them on exit.
        unsigned end = 0, slot = 0;
        for (unsigned i = 1; i < SDL_arraysize(blocks_xms); i++) {
            if (blocks_xms[i].size)
                end = SDL_max(end, blocks_xms[i].start + blocks_xms[i].size);
            else if (!slot)
                slot = i;
        }
        unsigned available = (XMS_SIZE - end) / 1024;
        if (c->ah == 8) {
            c->dx = c->ax = available;
            c->bl = 0;
            return;
        }
        if (!slot || h > available) {
            c->ax = 0;
            c->bl = slot ? 0xa0 : 0xa1;
            return;
        }
        blocks_xms[slot].start = end;
        blocks_xms[slot].size = 1024 * h;
        c->dx = slot;
        break;
    }
    case 10:
    case 12:
    case 13:
        if (h >= SDL_arraysize(blocks_xms) || !blocks_xms[h].size)
            fail("Invalid XMS handle %u", h);
        if (c->ah == 10)
            blocks_xms[h].size = 0;
        if (c->ah == 12) {
            unsigned address = XMS_BASE + blocks_xms[h].start;
            c->dx = address >> 16;
            c->bx = address;
        }
        break;
    case 11: {
        unsigned size = mem_read32(c, c->ds, c->si);
        memmove(move_address(c, 10, size), move_address(c, 4, size), size);
        break;
    }
    default:
        fail("Unexpected XMS %04x", c->ax);
    }
    c->ax = 1;
}
