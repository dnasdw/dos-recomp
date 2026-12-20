#define DOS_SB16_MONO 1
#include "dos_ems.h"

static int code_module(CPU *c) { return module; }

static bool allow_path(char *path) {
    if (strpbrk(path, ":/"))
        return false;
    char *sep = strchr(path, '\\');
    if (!sep)
        return true;
    if (strchr(sep + 1, '\\') ||
        (SDL_strncasecmp(path, "NPC\\", 4) && SDL_strncasecmp(path, "FIGHT\\", 6) &&
         SDL_strncasecmp(path, "VOC\\", 4)))
        return false;
    *sep = '/';
    return true;
}

static bool save_file(const char *path) {
    return strlen(path) == 9 && !SDL_strncasecmp(path, "SAVE", 4) &&
           path[4] >= '0' && path[4] <= '4' && !SDL_strcasecmp(path + 5, ".DAT");
}

static void start_image(int id) {
    if (id)
        mem_write8(&cpu, 0xd000, 8, 0xcb);
    cpu.ax = 0;
    cpu.ip = id ? 0x10 : 0x38c;
    cpu.ds = cpu.es = psp = images[id].base - 16;
    memset(memory + psp * 16, 0, 256);
    mem_write16(&cpu, psp, 0x2c, 0x180);
    mem_write16(&cpu, psp, 0x80, 0x0d00);
    mem_write16(&cpu, 0x180, 2, 1);
    strcpy((char *)memory + 0x1804, id ? "C:\\MAIN.EXE" : "C:\\TITLE.EXE");
    memcpy(memory + 0xf000a, "EMMXXXX0", 8);
}

static void execute(CPU *c, const char *path) {
    fail("Unexpected EXEC %s at %04x:%04x", path, c->cs, c->ip);
}

static void terminate(CPU *c) {
    LOG("exit %d code %u at %llu\n", module, c->al, elapsed);
    if (module)
        quit = 1;
    else
        load(1);
}

static bool game_dos(CPU *c) {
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
            c->cx = 1997;
            c->dx = 0x0613;
            c->al = 5;
        }
        return true;
    }
    case 0x43: { // Microsoft C checks the read-only bit after opening a file.
        if (c->al)
            return false;
        char path[64];
        unsigned at = seg_off(c->ds, c->dx);
        size_t limit = SDL_min(sizeof path, MEM_SIZE - at);
        size_t len = strnlen((char *)memory + at, limit);
        if (len == limit) {
            c->flags |= FLAG_CF;
            c->ax = 5;
            return true;
        }
        memcpy(path, memory + at, len + 1);
        if (strstr(path, "..") || !allow_path(path)) {
            c->flags |= FLAG_CF;
            c->ax = 5;
            return true;
        }
        SDL_IOStream *file = game_file(path, "rb");
        if (!file) {
            c->flags |= FLAG_CF;
            c->ax = 2;
            return true;
        }
        SDL_CloseIO(file);
        c->cx = save_file(path) ? 0 : 1;
        return true;
    }
    case 0x44:
        c->dx = c->bx < 5 ? 0x80 : 0;
        return true;
    }
    return false;
}

static bool interrupt_hook(CPU *c, unsigned n) {
    // The unchained VGA routines use the BIOS page offset as their draw page.
    // A mode set resets this even if TITLE finished on a different page.
    if (n == 0x10 && !c->ah)
        mem_write16(c, 0x40, 0x4e, 0);
    if (n != 0x2f || c->ax != 0x1510 || c->cx != 3)
        return false;
    uint16_t seg = c->es, off = c->bx;
    // The driver polls the Q channel every BIOS tick to detect track end.
    if (mem_read8(c, seg, off) >= 20 && mem_read8(c, seg, off + 2) == 3 &&
        mem_read16(c, seg, off + 18) >= 11) {
        uint16_t ds = mem_read16(c, seg, off + 16), p = mem_read16(c, seg, off + 14);
        if (mem_read8(c, ds, p) == 12) {
            unsigned track = cd_audio.decoder ? cd_audio.track : 0;
            unsigned pos = cd_audio.position / CD_SAMPLES;
            unsigned rel = track && pos >= cd_tracks[track].start ? pos - cd_tracks[track].start : 0;
            mem_write8(c, ds, p + 1, 1);
            mem_write8(c, ds, p + 2, (track / 10) * 16 + track % 10);
            mem_write8(c, ds, p + 3, 1);
            mem_write8(c, ds, p + 7, 0);
            mem_write8(c, ds, p + 4, rel / 4500);
            mem_write8(c, ds, p + 5, rel / 75 % 60);
            mem_write8(c, ds, p + 6, rel % 75);
            for (int i = 0; i < 3; ++i)
                mem_write8(c, ds, p + 8 + i, cd_msf(pos) >> (16 - i * 8));
            mem_write16(c, seg, off + 3, track ? 0x300 : 0x100);
            return true;
        }
    }
    if (mem_read8(c, seg, off) < 22 || mem_read8(c, seg, off + 2) != 0x84 ||
        mem_read8(c, seg, off + 13) != 1)
        return false;
    // MSCDEX play request in absolute minutes, seconds and frames.
    unsigned msf = mem_read32(c, seg, off + 14);
    unsigned min = (msf >> 16) & 255, sec = (msf >> 8) & 255, frame = msf & 255;
    unsigned start = (min * 60 + sec) * 75 + frame;
    unsigned length = mem_read32(c, seg, off + 18);
    bool ok = sec < 60 && frame < 75 && start >= 150 && cd_play(start - 150, length);
    mem_write16(c, seg, off + 3, ok ? 0x300 : 0x8103);
    return true;
}

static bool game_interrupt(CPU *c, unsigned n) {
    if (n == 0x16 && c->ah == 3)
        return true; // The game reads key state from its IRQ1 handler.
    if (n == 0x2f && c->ax == 0x1501) {
        mem_write8(c, c->es, c->bx, 0);
        mem_write32(c, c->es, c->bx + 1, 0xf0000100);
        c->flags &= ~FLAG_CF;
        return true;
    }
    if (n == 0x67)
        return dos_ems(c);
    if (n >= 0x34 && n <= 0x3c) {
        cpu_interrupt16(c, n, c->ip);
        return true;
    }
    if (n == 0x1a && !c->ah) {
        c->cx = elapsed / 54925 >> 16;
        c->dx = elapsed / 54925;
        c->al = 0;
        return true;
    }
    return false;
}
