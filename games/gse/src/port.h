#include "bios_keyboard.h"
#include "dos_ems.h"
#include "dos_xms.h"

#define DOS_DSP_IRQ 15
#define DOS_VGA_READ
#define DOS_TICKS_PER_MS 5
#define DOS_PIC_MASK
#define DOS_IRQ0_EOI
#define VGA_EGA_PALETTE

enum { SIM98, N18, FONT, CDSHELL, TALK, CD, GAME, MUSIC = 25 };
static const char *programs[] = {
    "SIM98.EXE", "N18.EXE", "TSR.EXE", "CDSHELL.EXE", "TALKDRV.EXE", "CDDRV.COM",
    "GAME.EXE", "LOGO.EXE", "ICATCH.EXE", "SELECT.EXE", "OPEN.EXE", "MENU.EXE",
    "MAIN.EXE", "SETENV.EXE", "VA.EXE", "VB.EXE", "END0.EXE", "END1.EXE",
    "END2.EXE", "END3.EXE", "END4.EXE", "END5.EXE", "END6.EXE", "END7.EXE",
    "PROTCD.EXE", "SB207.EXE"
};

static CPU parent;
static int shell, status;
static uint16_t parent_psp, parent_heap;
static uint8_t tail[128] = {0, 13};

#define DOS_LOCAL_PATH local_path
static void local_path(char *path) {
    // The game refers to its own directory from C:\GSE.
    if (!SDL_strncasecmp(path, "..\\GSE\\", 7) || !SDL_strncasecmp(path, "C:\\GSE\\", 7))
        memmove(path, path + 7, strlen(path + 7) + 1);
}

static bool allow_path(char *path) {
    for (char *p = path; *p; ++p)
        if (*p == '\\')
            *p = '/';
    return *path != '/' && !strchr(path, ':');
}

static bool save_file(const char *path) {
    if (!SDL_strcasecmp(path, "DATA/SAVEUSER.TMP") || !SDL_strcasecmp(path, "GAME.ENV") ||
        !SDL_strcasecmp(path, "EMS.ENV"))
        return true;
    return !SDL_strncasecmp(path, "DATA/USER", 9) &&
           ((path[9] == '0' && path[10] >= '1' && path[10] <= '9') ||
            (path[9] == '1' && path[10] >= '0' && path[10] <= '2')) &&
           !SDL_strcasecmp(path + 11, ".DAT");
}

#define DOS_OPEN_TIME open_time
static SDL_DateTime dates[64];

static void open_time(unsigned h, const char *path) {
    // Save slots show the filesystem timestamp. Replays use a fixed DOS date.
    SDL_PathInfo info;
    if (headless || !SDL_GetPathInfo(path, &info) ||
        !SDL_TimeToDateTime(info.modify_time, &dates[h], true))
        dates[h] = (SDL_DateTime){.year = 1996, .month = 8, .day = 24};
}

static int code_module(CPU *c) {
    if (c->cs == images[MUSIC].base)
        return MUSIC;
    if (c->cs >= images[GAME].base)
        return module;
    for (int i = SIM98; i <= CD; ++i)
        if (c->cs == images[i].base)
            return i;
    return module;
}

static void start_image(int id) {
    if (id == SIM98) {
        mem_write16(&cpu, 0x40, 0x1a, 0x1e);
        mem_write16(&cpu, 0x40, 0x1c, 0x1e);
        memcpy(memory + 0xf000a, "EMMXXXX0", 8);
    }
    psp = images[id].base - (id == CD ? 0 : 16);
    cpu.ds = cpu.es = psp;
    cpu.ax = cpu.di = 0;
    cpu.ip = id == CD ? 0x100 : id == TALK ? 0x773 : id == MUSIC ? 0x1a8e : 0;
    heap = cpu.ss + (cpu.sp >> 4) + 1;
    block_count = 0;
    memset(memory + psp * 16, 0, 256);
    static const char env[] = "COMSPEC=C:\\COMMAND.COM\0PATH=C:\\GSE\0\0\1\0C:\\GSE\\";
    mem_write16(&cpu, psp, 0x2c, 0x180);
    memcpy(memory + 0x1800, env, sizeof env);
    strcpy((char *)memory + 0x1800 + sizeof env - 1, programs[id]);
    memcpy(memory + psp * 16 + 128, tail, sizeof tail);
    tail[0] = 0;
    tail[1] = 13;
}

static void execute(CPU *c, const char *path) {
    uint16_t off = mem_read16(c, c->es, c->bx + 2);
    uint16_t seg = mem_read16(c, c->es, c->bx + 4);
    for (int i = 0; i < 128; ++i)
        tail[i] = mem_read8(c, seg, off + i);
    LOG("exec %s %.*s\n", path, tail[0] & 127, tail + 1);
    if (module == CDSHELL && !SDL_strcasecmp(path, "C:\\COMMAND.COM")) {
        tail[tail[0] < 127 ? tail[0] + 1 : 127] = 0;
        if (!SDL_strcasecmp((char *)tail + 1, "/c lh TALKDRV.EXE"))
            path = programs[TALK];
        else if (!SDL_strcasecmp((char *)tail + 1, "/c lh CDDRV.COM"))
            path = programs[CD];
        else
            fail("Unexpected command %s", tail + 1);
        tail[0] = 0;
        tail[1] = 13;
    }
    if (!SDL_strncasecmp(path, "..\\GSE\\", 7))
        path += 7;
    for (int id = TALK; id < IMAGE_COUNT; ++id) {
        if (SDL_strcasecmp(path, programs[id]))
            continue;
        if (module != GAME && module != CDSHELL)
            fail("Unexpected nested EXEC %s", path);
        parent = *c;
        shell = module;
        parent_heap = heap;
        parent_psp = psp;
        load(id);
        return;
    }
    if (!SDL_strcasecmp(path, "MUSIC.COM") || !SDL_strcasecmp(path, "PCM.COM")) {
        c->flags |= FLAG_CF;
        c->ax = 2;
        return;
    }
    fail("Unexpected EXEC %s", path);
}

static void terminate(CPU *c) {
    status = c->al;
    LOG("%llu exit %d status %02x\n", elapsed, module, status);
    if (module == FONT) {
        load(MUSIC);
    } else if (module == MUSIC) {
        load(CDSHELL);
    } else if (module <= CDSHELL) {
        load(module == CDSHELL ? GAME : module + 1);
    } else if (module == GAME) {
        quit = 1;
    } else {
        *c = parent;
        module = shell;
        heap = parent_heap;
        psp = parent_psp;
        block_count = mouse_mask = 0;
    }
}

static bool game_dos(CPU *c) {
    switch (c->ah) {
    case 0x0c:
        mem_write16(c, 0x40, 0x1a, mem_read16(c, 0x40, 0x1c));
        return true;
    case 0x31:
        terminate(c);
        return true;
    case 0x2a:
        c->cx = 1996;
        c->dx = 0x0818;
        c->al = 0;
        return true;
    case 0x34:
        c->es = 0x170;
        c->bx = 0;
        return true;
    case 0x29:
        c->al = 0;
        return true;
    case 0x37:
        c->dl = '/';
        c->al = 0;
        return true;
    case 0x43:
        c->cx = 0x20;
        return true;
    case 0x44:
        c->dx = c->bx < 5 ? 0x80d3 : 0;
        return true;
    case 0x4d:
        c->ax = status;
        return true;
    case 0x52:
        // Without MSCDEX the CD driver has no resident block to release.
        c->es = 0x170;
        c->bx = 4;
        mem_write16(c, c->es, 2, 0x171);
        mem_write8(c, 0x171, 0, 'Z');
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
        c->flags |= FLAG_CF;
        c->ax = 1;
        return true;
    }
    return false;
}

static bool interrupt_hook(CPU *c, unsigned n) {
    if (n == 0x21 && c->ah == 0x40 && c->bx < 5) {
        c->ax = c->cx;
        c->flags &= ~FLAG_CF;
        return true;
    }
    return false;
}

static bool game_interrupt(CPU *c, unsigned n) {
    switch (n) {
    case 0x0a:
    case 0x18:
    case 0x61:
    case 0x62:
    case 0x65:
    case 0x66:
    case 0x7b:
    case 0xc8:
    case 0xf0:
        cpu_interrupt16(c, n, c->ip);
        return true;
    case 0x67:
        if (module == GAME && c->ah == 0x45) {
            // SELECT already released these handles on Quit. GAME replays
            // EMS.ENV and ignores the resulting EMS invalid-handle status.
            ems_int67(c->mem, &c->ax, &c->bx, &c->dx);
            LOG("EMS cleanup %u status %02x\n", c->dx, c->ah);
            return true;
        }
        return dos_ems(c);
    case 0x15:
        if (c->ah == 0x4f) {
            bios_key(c->al);
            return true;
        }
        break;
    case 0x16:
        if (c->ah == 2) {
            c->al = 0;
            return true;
        }
        return bios_keyboard(c, n);
    case 0x1a:
        if (!c->ah) {
            unsigned ticks = elapsed / 54925;
            c->ax = 0;
            c->dx = ticks;
            c->cx = ticks >> 16;
            return true;
        }
        break;
    case 0x2f:
        switch (c->ax) {
        case 0x4300:
            c->al = 0x80;
            return true;
        case 0x4310:
            c->es = 0xf000;
            c->bx = 0x4310;
            return true;
        case 0x1501:
        case 0x1500:
            c->bx = 0;
            return true;
        }
    }
    return false;
}
