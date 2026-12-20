#include "quickbasic.h"
#define DOS_INTERRUPT_HOOK
static bool interrupt_hook(CPU *c, unsigned n) {
    return module == DOS_PRELUDE_IMAGE && quickbasic_video(c, n);
}

static int code_module(CPU *c) {
    if (module && quickbasic_run(c))
        interrupt(c, 0x21);
    return module;
}

static bool allow_path(char *path) {
    // PLAY.BAT and the launcher map A: to the game directory.
    if (!SDL_strncasecmp(path, "A:", 2) || !SDL_strncasecmp(path, "C:", 2))
        memmove(path, path + 2, strlen(path + 2) + 1);
    if (*path == '\\')
        memmove(path, path + 1, strlen(path));
    return !strpbrk(path, ":/\\");
}

static bool save_file(const char *path) {
    return !SDL_strcasecmp(path, "SETUP.DAT") ||
           (path[0] >= '1' && path[0] <= '6' && !SDL_strcasecmp(path + 1, ".SAV"));
}

static void release_xms(void);
static void start_image(int id) {
    if (id) {
        mem_write8(&cpu, 0x40, 0x88, 9);  // Colour VGA switches at 0744:2122.
        mem_write8(&cpu, images[id].base - 17, 0, 'Z');
    } else
        release_xms();
    cpu.cs = id ? 0x5ca : 0x2e15;
    cpu.ip = id ? 0x32c : 0x42c;
    cpu.ds = cpu.es = psp = images[id].base - 16;
    mem_write16(&cpu, psp, 0x2c, 0x180);
    mem_write16(&cpu, psp, 0x80, 0x0d00);
    mem_write16(&cpu, 0x180, 2, 1);
    strcpy((char *)memory + 0x1804, id ? "C:\\SS.EXE" : "C:\\RICH3.DAT");
}

static void execute(CPU *c, const char *path) {
    const char *name = strrchr(path, '\\');
    if (!module || c->ax != 0x4b03 || SDL_strcasecmp(name ? name + 1 : path, "RICH3.EXE"))
        fail("Unexpected EXEC %s", path);
    LOG("RUN %s\n", path);
    quit = 1;
}

static void terminate(CPU *c) {
    LOG("exit %04x\n", c->ax);
    quit = 1;
}

static bool game_dos(CPU *c) {
    if (module && quickbasic_dos(c))
        return true;
    switch (c->ah) {
    case 0x2a: {
        SDL_Time now;
        SDL_DateTime date;
        if (!headless && SDL_GetCurrentTime(&now) && SDL_TimeToDateTime(now, &date, true)) {
            c->cx = date.year;
            c->dh = date.month;
            c->dl = date.day;
            c->al = date.day_of_week;
        } else {
            c->cx = 1995;
            c->dx = 0x0101;
            c->al = 0;
        }
        return true;
    }
    case 0x33:
        return true;
    case 0x06:
        LOG("%c", c->dl);
        return true;
    case 0x44:
        c->dx = c->bx < 5 ? 0x80 : 0;
        return true;
    }
    return false;
}

static bool game_interrupt(CPU *c, unsigned n) {
    if (n >= 0x34 && n <= 0x3c) {
        cpu_interrupt16(c, n, c->ip);
        return true;
    }
    if (n == 0x11) { // No hardware coprocessor. Use the linked MSEM87 code.
        c->ax = 0;
        return true;
    }
    if (n == 0x2a)
        return true;
    if (n == 0x2f) {
        // RICH3.EXE exposes one drive at A: and returns from MSCDEX requests.
        switch (c->ax) {
        case 0x4300:
            c->al = 0x80;
            return true;
        case 0x4310:
            c->es = 0xf000;
            c->bx = 0x4310;
            return true;
        case 0x1500:
            c->bx = 1;
            c->cx = 0;
            return true;
        case 0x1510:
            return true;
        }
    }
    return false;
}

// The original Sound Blaster driver uses a 24-bit physical DMA address
// obtained by locking the VOC buffer. Keep each XMS allocation stationary.
enum { XMS_BASE = 0x100000, XMS_SIZE = 8 * 1024 * 1024 };
static uint8_t extended[XMS_SIZE];
static struct {
    unsigned start, size;
} blocks_xms[32];

static void release_xms(void) {
    memset(blocks_xms, 0, sizeof blocks_xms);
    memset(extended, 0, sizeof extended);
}

static uint8_t dma_read(unsigned addr) {
    if (addr < XMS_BASE)
        return memory[addr];
    if (addr >= XMS_BASE + XMS_SIZE)
        fail("Invalid DMA address %x", addr);
    return extended[addr - XMS_BASE];
}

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
