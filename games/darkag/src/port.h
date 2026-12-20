#define EMS_FRAME 0xd000
#define EMS_PAGES 256
#define EMS_HANDLES 12
#include "dos_ems.h"

enum { FONT = 0x200, MAIN = 0x746, OVERLAY = 0x3381 };

// Mode 12h has 60 retraces per second. Both ASV programs time text by
// counting these pulses. Keep each pulse visible for one host tick.
uint8_t retrace(void) { return elapsed * 60 % 1000000 < 60000 ? 9 : 0; }

// Capture only the two combatants and their random number generator state.
// The DOS reference replays the damage roll from these inputs.
static void trace_bytes(uint16_t seg, uint16_t off, unsigned count) {
    static const char digits[] = "0123456789abcdef";
    for (unsigned i = 0; i < count; ++i) {
        uint8_t value = mem_read8(&cpu, seg, off + i);
        fputc(digits[value >> 4], trace);
        fputc(digits[value & 15], trace);
    }
}

// Observe the translated routines only during replay. Record HP on both
// sides of the subtraction, including the path that clamps it to zero.
static void trace_game(const CPU *c) {
    switch (c->ip) {
    case 0x5cf4:
        LOG("map %04x\n", mem_read16(&cpu, c->ds, 0x9124));
        break;
    case 0xe138:
        LOG("script %04x\n", c->ax);
        break;
    case 0xf38c:
        LOG("branch %04x\n", c->bx);
        break;
    case 0xc5af:
        LOG("dialogue %u\n", c->ax);
        break;
    case 0x68f3: {
        // The buy and sell routines refresh the display after updating
        // both the purse and the stack. Other callers are not trades.
        uint16_t caller = mem_read16(&cpu, c->ss, c->sp);
        if (mem_read16(&cpu, c->ss, c->sp + 2) == 0x172c &&
            (caller == 0x3081 || caller == 0x3342)) {
            unsigned item = caller == 0x3081 ? c->di - 0x9129 : mem_read8(&cpu, c->es, 0x2e60);
            LOG("trade %u %u %u\n", item, mem_read8(&cpu, c->ds, 0x9129 + item),
                mem_read16(&cpu, c->ds, 0x9227));
        }
        break;
    }
    case 0x0238: {
        static uint16_t last_x, last_y;
        uint16_t x = mem_read16(&cpu, c->ds, 0xa9a);
        uint16_t y = mem_read16(&cpu, c->ds, 0xa9c);
        if (x != last_x || y != last_y) {
            LOG("position %llu %u %u\n", elapsed / 1000, x, y);
            last_x = x;
            last_y = y;
        }
        break;
    }
    case 0x1d77:
        LOG("roll ");
        trace_bytes(c->ds, c->si, 0x60);
        trace_bytes(c->ds, c->di, 0x60);
        trace_bytes(c->ss, mem_read16(&cpu, c->ds, c->si + 0x12) + 0x15, 2);
        trace_bytes(c->ss, mem_read16(&cpu, c->ds, c->di + 0x12) + 0x14, 2);
        trace_bytes(c->ds, 0xa3c, 6);
        trace_bytes(c->ss, 0x3a44, 256);
        LOG("\n");
        break;
    case 0x1db6:
    case 0x3783:
        LOG("damage %llu %s %04x %04x %u %u\n", elapsed / 1000,
            c->ip == 0x1db6 ? "melee" : "special", c->si, c->di,
            mem_read16(&cpu, c->ds, c->di + 14), c->ip == 0x1db6 ? c->al : c->ax);
        break;
    case 0x1de2:
    case 0x1df4:
    case 0x3795:
        LOG("hp %04x %u\n", c->di, mem_read16(&cpu, c->ds, c->di + 14));
        break;
    }
}

static int code_module(const CPU *c) {
    if (module == DOS_PRELUDE_IMAGE)
        return module;
    if (trace && c->cs == MAIN)
        trace_game(c);
    if (c->cs == FONT)
        return 0;
    if (c->cs == OVERLAY) {
        // Both ASVs use 3381:0100. Identify the complete expanded image once,
        // before the overlay starts modifying its own data.
        static int active;
        if (c->ip == 0x100) {
            for (int i = 2; i < DOS_PRELUDE_IMAGE; ++i) {
                const Image *im = &images[i];
                if (!memcmp(memory + OVERLAY * 16 + 0x100, im->data + 0x100, im->size - 0x100)) {
                    LOG("%llu overlay %d\n", elapsed, i);
                    active = i;
                    return active;
                }
            }
            fail("Unsupported ASV at %04x:%04x", c->cs, c->ip);
        }
        if (!active)
            fail("Unexpected ASV entry at %04x:%04x", c->cs, c->ip);
        return active;
    }
    return 1;
}

static bool allow_path(char *path) {
    if (path[0] && path[1] == ':' && strchr("ABC", path[0])) {
        const char *name = path + 2;
        if (*name == '\\')
            ++name;
        memmove(path, name, strlen(name) + 1);
    }
    return !strpbrk(path, ":/\\");
}

static bool save_file(const char *path) {
    return !SDL_strncasecmp(path, "DKGD.", 5) && path[5] >= '0' && path[5] <= '3' && !path[6];
}

static void start_image(int id) {
    if (id == DOS_PRELUDE_IMAGE) {
        memcpy(memory + 0xf000a, "EMMXXXX0", 8);
        mem_write16(&cpu, 0x40, 0x1a, 0x1e);
        mem_write16(&cpu, 0x40, 0x1c, 0x1e);
        cpu.ds = cpu.es = psp = images[id].base - 16;
        mem_write16(&cpu, psp, 0x2c, 0x180);
        mem_write16(&cpu, psp, 0x80, 0x0d00);
        mem_write16(&cpu, 0x180, 2, 1);
        strcpy((char *)memory + 0x1804, "LOGO.EXE");
        return;
    }
    if (!id) {
        static const char args[] = " -f:fontchi.chr -tt\r";
        psp = FONT;
        cpu.ip = 0x100;
        mem_write8(&cpu, psp, 0x80, sizeof args - 2);
        memcpy(memory + psp * 16 + 0x81, args, sizeof args);
    } else {
        psp = images[id].base - 16;
        cpu.cs = MAIN;
        // DARKS leaves ADh + the zero-based game drive in the BIOS data area.
        memory[0x4ff] = 0xad + 2;
        memcpy(memory + 0xf000a, "EMMXXXX0", 8);
    }
    cpu.ds = cpu.es = psp;
}

static void execute(CPU *c, const char *path) { fail("Unexpected EXEC %s", path); }

static void terminate(CPU *c) {
    if (!module)
        fail("FONT.COM could not install FONTCHI.CHR");
    LOG("exit %d %04x\n", module, c->ax);
    quit = 1;
}

static bool game_dos(CPU *c) {
    if (module == DOS_PRELUDE_IMAGE && c->ax == 0x4400) {
        c->dx = c->bx < 5 ? 0x80 : 0;
        return true;
    }
    if (!module && c->ax == 0x6300) {
        c->flags |= FLAG_CF; // No Japanese DOS lead-byte table.
        return true;
    }
    if (!module && c->ax == 0x3100) {
        // Keep the driver's PSP, font entry points and XMS allocation resident.
        cpu_init(c);
        c->mem = memory;
        load(1);
        return true;
    }
    return false;
}

// FONT.COM streams the whole font in 4 KiB chunks, beyond its nominal 400 KiB.
static uint8_t extended[512 * 1024];

static uint8_t *move_address(CPU *c, unsigned off, unsigned size) {
    unsigned handle = mem_read16(c, c->ds, c->si + off);
    unsigned pos = mem_read32(c, c->ds, c->si + off + 2);
    if (!handle)
        pos = seg_off(pos >> 16, pos & 65535);
    unsigned limit = handle ? sizeof extended : MEM_SIZE;
    // 8140h padding in the original menus maps beyond the Big5 font.
    // XMS returns an invalid source offset. MAIN has already cleared the glyph.
    if (handle > 1 || pos > limit || size > limit - pos) {
        if (off == 4 && handle == 1)
            return NULL;
        fail("Invalid XMS move %u:%x length %u", handle, pos, size);
    }
    return (handle ? extended : memory) + pos;
}

void xms(CPU *c) {
    switch (c->ah) {
    case 9:
        if (c->dx > sizeof extended / 1024)
            fail("XMS request for %u KiB", c->dx);
        c->dx = 1;
        break;
    case 10:
        break;
    case 11: {
        unsigned size = mem_read32(c, c->ds, c->si);
        uint8_t *src = move_address(c, 4, size);
        if (!src) {
            c->ax = 0;
            c->bl = 0xa4;
            return;
        }
        memmove(move_address(c, 10, size), src, size);
        break;
    }
    default:
        fail("Unexpected XMS %04x", c->ax);
    }
    c->ax = 1;
}

#define bios_key logo_key
#include "bios_keyboard.h"
#undef bios_key
static void bios_key(unsigned scan) {
    if (module == DOS_PRELUDE_IMAGE) {
        logo_key(scan);
        return;
    }
    if (mem_read16(&cpu, 0, 0x56) == MAIN) {
        CPU saved = cpu;
        cpu.ax = 0x4f00 | scan;
        cpu.cs = 0xffff;
        cpu_interrupt16(&cpu, 0x15, 0xffff);
        for (int i = 0; cpu.cs != 0xffff; ++i) {
            if (i == 64)
                fail("Keyboard handler stalled at %04x:%04x", cpu.cs, cpu.ip);
            images[1].step(&cpu);
        }
        cpu = saved;
    }
}

static bool game_interrupt(CPU *c, unsigned n) {
    if (module == DOS_PRELUDE_IMAGE) {
        if (n == 0x1a) {
            c->cx = c->al = 0;
            c->dx = elapsed / 54925;
            return true;
        }
        if (bios_keyboard(c, n))
            return true;
    }
    if (n == 0x67)
        return dos_ems(c);
    if (n == 0x15 && c->ax == 0x5000) {
        cpu_interrupt16(c, n, c->ip);
        return true;
    }
    if (n == 0x2f && c->ax == 0x4300) {
        c->al = 0x80;
        return true;
    }
    if (n == 0x2f && c->ax == 0x4310) {
        c->es = 0xf000;
        c->bx = 0x4300;
        return true;
    }
    return false;
}
