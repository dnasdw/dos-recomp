#include "bios_keyboard.h"
#include "dos_ems.h"
#include "dos_xms.h"
#include "tcb.h"

#define DOS_DSP_IRQ 15
#define DOS_TICKS_PER_MS 4
#define DOS_IRQ0_EOI
#define DOS_BIOS_TIMER
#define DOS_VGA_READ
#define DOS_VGA_70HZ

// SFMDRV streams unsigned mono through an SB16 double buffer. Use the
// shared DMA player for each half and let the guest IRQ refill the other.
static uint8_t mixer_index, pcm_low, pcm_high;
static bool streaming;
static void video_out8(CPU *, uint16_t, uint8_t);
void port_out8(CPU *c, uint16_t port, uint8_t value) {
    if (port == 0x224)
        mixer_index = value;
    static unsigned param;
    if (port == 0x226) {
        streaming = false;
        param = 0;
    }
    if (port == 0x22c) {
        if (param == 1) {
            if (value != 4)
                fail("Unexpected SFMDRV mode %02x", value);
            param = 2;
            return;
        }
        if (param == 2) {
            pcm_low = value;
            param = 3;
            return;
        }
        if (param == 3) {
            pcm_high = value;
            param = 0;
            streaming = true;
            video_out8(c, port, 0x14);
            video_out8(c, port, pcm_low);
        } else if (value == 0xc6) {
            param = 1;
            return;
        } else if (value == 0xda || value == 0xd5) {
            streaming = false;
            value = 0xd0;
        }
    }
    video_out8(c, port, value);
}
#define port_out8 video_out8
static uint8_t video_in8(CPU *, uint16_t);
uint8_t port_in8(CPU *c, uint16_t port) {
    static uint8_t refresh;
    if (port == 0x225 && mixer_index == 0x82) {
        if (streaming) {
            video_out8(c, 0x22c, 0x14);
            video_out8(c, 0x22c, pcm_low);
            video_out8(c, 0x22c, pcm_high);
        }
        return 1;
    }
    // AT refresh bit used to pace OPL writes.
    if (port == 0x61)
        return refresh ^= 0x10;
    return video_in8(c, port);
}
#define port_in8 video_in8

// INT 16h/02h reads held modifiers independently of the BIOS key ring.
static void amakh_key(unsigned scan) {
    static const uint8_t modifiers[128] = {[54] = 1, [42] = 2, [29] = 4, [56] = 8};
    uint8_t bit = modifiers[scan & 127];
    if (bit) {
        uint8_t flags = mem_read8(&cpu, 0x40, 0x17);
        mem_write8(&cpu, 0x40, 0x17, scan & 128 ? flags & ~bit : flags | bit);
    } else
        bios_key(scan);
}
#define bios_key amakh_key

enum { SFM, INIT, AMYA, TERM, SAD };
static bool closing;

static int code_module(CPU *c) {
    static unsigned long long next_tick = 54925;
    if (elapsed >= next_tick) {
        next_tick += 54925;
        mem_write32(c, 0x40, 0x6c, elapsed / 54925);
    }
    return c->cs == images[SFM].base ? SFM : module;
}

static bool save_file(const char *path) {
    return !SDL_strncasecmp(path, "GAME", 4) && path[4] >= '1' && path[4] <= '6' &&
           !SDL_strcasecmp(path + 5, ".DAT");
}

static bool allow_path(char *path) {
    if (path[0] && path[1] == ':')
        memmove(path, path + 2, strlen(path + 2) + 1);
    return *path && !strstr(path, "..") && !strpbrk(path, "/\\:");
}

#define DOS_OPEN_TIME open_time
static SDL_DateTime dates[64];

static void open_time(unsigned h, const char *path) {
    SDL_PathInfo info;
    if (headless || !SDL_GetPathInfo(path, &info) ||
        !SDL_TimeToDateTime(info.modify_time, &dates[h], true))
        dates[h] = (SDL_DateTime){.year = 1996, .month = 1, .day = 1};
}

static void start_image(int id) {
    static const char *names[] = {"SFMDRV.COM", "KH_INIT.EXE", "AMYA.EXE", "KH_TERM.EXE", "SAD.EXE"};
    static const char env[] = "BLASTER=A220 I7 D1 T4\0COMSPEC=C:\\COMMAND.COM\0\0\1\0C:\\AMAKH\\";
    static const uint16_t cs[] = {0x200, 0x859, 0x1df1, 0x826, 0x701};
    static const uint16_t ip[] = {0x100, 0x1b9c, 0x4197, 0x1205, 0};
    if (id == SFM) {
        mem_write16(&cpu, 0x40, 0x1a, 0x1e);
        mem_write16(&cpu, 0x40, 0x1c, 0x1e);
        memcpy(memory + 0xf000a, "EMMXXXX0", 8);
        // SETTCB publishes 16 records of 16 bytes via vector 52h.
        mem_write16(&cpu, 0, 0x148, 0);
        mem_write16(&cpu, 0, 0x14a, 0x170);
        memcpy(memory + 0x1700, tcb, sizeof tcb);
        mem_write16(&cpu, 0x170, 4, 0x52);
        mem_write16(&cpu, 0x170, 6, 0xf000);
    }
    cpu.cs = cs[id];
    cpu.ip = ip[id];
    cpu.ds = cpu.es = psp = id ? 0x6f0 : 0x200;
    cpu.ax = cpu.di = 0;
    heap = cpu.ss + (cpu.sp >> 4) + 1;
    block_count = mouse_mask = 0;
    memset(memory + psp * 16, 0, 256);
    mem_write8(&cpu, psp - 1, 0, 'Z');
    mem_write16(&cpu, psp - 1, 3, 0xa000 - psp);
    mem_write16(&cpu, psp, 0x2c, 0x180);
    memcpy(memory + 0x1800, env, sizeof env);
    strcpy((char *)memory + 0x1800 + sizeof env - 1, names[id]);
    mem_write8(&cpu, psp, 0x81, 13);
    if (id == SAD) {
        const char *tail = closing ? " KHEND 4 C:SFM.BND\r" : " KHOPEN 4 C:SFM.BND\r";
        mem_write8(&cpu, psp, 0x80, strlen(tail) - 1);
        memcpy(memory + psp * 16 + 0x81, tail, strlen(tail));
    }
}

static void terminate(CPU *c) {
    LOG("exit %d status %u\n", module, c->al);
    if (module == TERM)
        quit = 1;
    else if (module == SAD)
        load(closing ? TERM : AMYA);
    // KH.EXE at 0128h tests the word at +2 in TCB record 10 before KHEND.
    // The 16-byte header precedes the records at interrupt vector 52h.
    else if (module == INIT || (module == AMYA && mem_read16(c, 0x170, 0xb2))) {
        closing = module == AMYA;
        load(SAD);
    } else
        load(module + 1);
}

static void execute(CPU *c, const char *path) {
    fail("Unexpected EXEC %s", path);
}

static bool game_dos(CPU *c) {
    switch (c->ah) {
    case 0x06:
        if (c->dl == 0xff) {
            c->al = 0;
            c->flags |= FLAG_ZF;
        } else
            c->al = c->dl;
        return true;
    case 0x33:
        c->dl = 0;
        return true;
    case 0x0c:
        mem_write16(c, 0x40, 0x1a, mem_read16(c, 0x40, 0x1c));
        return true;
    case 0x0b:
        c->al = mem_read16(c, 0x40, 0x1a) != mem_read16(c, 0x40, 0x1c) ? 0xff : 0;
        return true;
    case 0x43: {
        char path[64];
        unsigned at = seg_off(c->ds, c->dx);
        size_t limit = SDL_min(sizeof path, MEM_SIZE - at);
        size_t len = strnlen((char *)memory + at, limit);
        if (len == limit)
            return false;
        memcpy(path, memory + at, len + 1);
        if (!c->al && allow_path(path) && SDL_GetPathInfo(path, NULL))
            c->cx = 0;
        else {
            c->flags |= FLAG_CF;
            c->ax = 2;
        }
        return true;
    }
    case 0x55:
        if (module != SFM || c->dx != 0x637)
            return false;
        memcpy(memory + c->dx * 16, memory + psp * 16, 256);
        return true;
    case 0x57: {
        if (c->al || c->bx >= SDL_arraysize(handles) || !handles[c->bx]) {
            c->flags |= FLAG_CF;
            c->ax = 6;
            return true;
        }
        SDL_DateTime t = dates[c->bx];
        c->cx = (t.hour << 11) | (t.minute << 5) | (t.second >> 1);
        c->dx = (SDL_clamp(t.year - 1980, 0, 127) << 9) | (t.month << 5) | t.day;
        return true;
    }
    case 0x58:
        // The Borland CRT queries and temporarily selects last fit.
        c->ax = 0;
        return true;
    case 0x67:
        return true;
    case 0x31:
        terminate(c);
        return true;
    case 0x44:
        c->dx = c->bx < 5 ? 0x80d3 : 2;
        return true;
    default:
        return false;
    }
}

// Both the waveform bank and the fallback font allocator obtain a far
// entry point via INT 2Fh. The guest CALL supplies a real return frame.
#define DOS_BIOS_SERVICE
static bool bios_service(CPU *c) {
    if (c->ip != 0x4310)
        return false;
    xms(c);
    c->ip = pop16(c);
    c->cs = pop16(c);
    return true;
}

#define DOS_INTERRUPT_HOOK
static bool interrupt_hook(CPU *c, unsigned n) {
    if (n == 0x33 && c->ax == 11) {
        c->cx = mouse_dx;
        c->dx = mouse_dy;
        mouse_dx = mouse_dy = 0;
        return true;
    }
    if (n == 0x16 && c->ah == 2) {
        c->al = mem_read8(c, 0x40, 0x17);
        return true;
    }
    return false;
}

static bool game_interrupt(CPU *c, unsigned n) {
    switch (n) {
    case 0xd3:
        cpu_interrupt16(c, n, c->ip);
        return true;
    case 0x67:
        // AMYA maps four pages at once, even for the partial final bank.
        if (c->ah == 0x43)
            c->bx = (c->bx + 3) & ~3;
        return dos_ems(c);
    case 0x1a: {
        unsigned ticks = elapsed / 54925;
        c->cx = ticks >> 16;
        c->dx = ticks;
        c->al = 0;
        return true;
    }
    case 0x2f:
        if (c->ax == 0x4300) {
            c->al = 0x80;
            return true;
        }
        if (c->ax == 0x4310) {
            c->es = 0xf000;
            c->bx = 0x4310;
            return true;
        }
        return false;
    default:
        return bios_keyboard(c, n);
    }
}
