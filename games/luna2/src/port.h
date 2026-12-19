#include "dos_ems.h"
#include "bios_keyboard.h"
#include "xmidi.h"

static unsigned rate;
static const bool mpu_present = false;
static const uint8_t *song, *sample;
static unsigned song_size, sample_size, sample_clock, sample_rate;
static bool repeat_song;

static void mix_audio(int *left, int *right);
#define DOS_PCM_MIX mix_audio

static bool driver(CPU *c) {
    unsigned addr = seg_off(c->ds, c->si);
    switch (c->ax) {
    case 0x68a:
        break;
    case 0x68b:
        if (addr > MEM_SIZE - 12)
            return false;
        sample_size = mem_read16(c, c->ds, c->si + 4);
        addr = seg_off(mem_read16(c, c->ds, c->si + 2), mem_read16(c, c->ds, c->si));
        if (sample_size > MEM_SIZE - addr)
            return false;
        sample = memory + addr;
        sample_clock = 0;
        sample_rate = mem_read16(c, c->ds, c->si + 10);
        if (sample_size >= 44 && !memcmp(sample, "RIFF", 4) && !memcmp(sample + 36, "data", 4)) {
            uint32_t size;
            memcpy(&size, sample + 40, sizeof size);
            sample_size = SDL_min(sample_size - 44, SDL_Swap32LE(size));
            sample += 44;
        }
        LOG("sample %u at %u Hz\n", sample_size, sample_rate);
        break;
    case 0x68f:
        sample_size = 0;
        break;
    case 0x702:
        music.playing = music.p && music.p < music.end;
        break;
    case 0x703:
        repeat_song = c->cx == 0xffff;
        break;
    case 0x704:
        addr = seg_off(c->cx, c->bx);
        song_size = ((uint32_t)c->di << 16) | c->si;
        if (song_size > MEM_SIZE - addr)
            return false;
        song = memory + addr;
        sequence(song, song_size);
        break;
    case 0x705:
        repeat_song = false;
        stop_music();
        break;
    case 0x70c:
        c->ax = music.playing;
        return true;
    case 0x70f:
        music.volume = SDL_min(100, c->bx);
        break;
    case 0x710:
        break;
    default:
        return false;
    }
    c->ax = 0;
    return true;
}

static void mix_audio(int *left, int *right) {
    if (music.playing && (music.clock += 120) >= rate) {
        music.clock -= rate;
        sequence_tick();
        if (repeat_song && !music.playing) {
            sequence(song, song_size);
            music.playing = music.p && music.p < music.end;
        }
    }
    if (sample_size) {
        int value = (*sample - 128) * 160;
        *left += value;
        *right += value;
        if ((sample_clock += sample_rate) >= rate) {
            sample_clock -= rate;
            ++sample;
            --sample_size;
        }
    }
}

static int code_module(CPU *c) { return 0; }

static bool save_file(const char *path) {
    // The game restores these working files on both new game and load.
    static const char *const models[] = {
        "P/CHRITEM.MDL", "P/HIST.MDL", "F/SHOPITEM.MDL",
        "F/TOWNITEM.MDL", "I/VDD.MDL", "I/VDDKEY.MDL",
    };
    for (unsigned i = 0; i < SDL_arraysize(models); ++i)
        if (!SDL_strcasecmp(path, models[i]))
            return true;
    return !SDL_strcasecmp(path, "TEMPFILE") || !SDL_strcasecmp(path, "TMP0.SAV") ||
           !SDL_strcasecmp(path, "TMP0.LOD") || !SDL_strcasecmp(path, "LUNA2.$$$") ||
           (!SDL_strncasecmp(path, "USER", 4) && path[4] >= '0' && path[4] <= '9' &&
            path[5] == '/' && !strchr(path + 6, '/') && strlen(path) >= 11 &&
            !SDL_strcasecmp(path + strlen(path) - 4, ".SAV"));
}

static bool allow_path(char *path) {
    if (!SDL_strncasecmp(path, "C:", 2))
        memmove(path, path + 2, strlen(path + 2) + 1);
    for (char *p = path; *p; ++p)
        if (*p == '\\')
            *p = '/';
    if (!SDL_strncmp(path, "./", 2))
        memmove(path, path + 2, strlen(path + 2) + 1);
    if (strchr(path, ':') || *path == '/')
        return false;
    const char *slash = strchr(path, '/');
    return !slash || (slash == path + 1 && !strchr(slash + 1, '/')) || save_file(path);
}

static void start_image(int id) {
    cpu.ds = cpu.es = psp = images[id].base - 16;
    cpu.cs = 0x2151;
    cpu.ip = 0x48c6;
    static const char env[] = "PATH=C:\\\0\0\1\0C:\\LUNA2.EXE";
    memcpy(memory + 0x1000, env, sizeof env);
    mem_write16(&cpu, psp, 0x2c, 0x100);
    mem_write8(&cpu, psp, 0x81, 13);
    mem_write16(&cpu, 0x40, 0x1a, 0x1e);
    mem_write16(&cpu, 0x40, 0x1c, 0x1e);
    memcpy(memory + 0xf000a, "EMMXXXX0", 8);
}

static void execute(CPU *c, const char *path) { fail("Unexpected EXEC %s", path); }
static void terminate(CPU *c) { LOG("quit %d\n", c->al); quit = 1; }

static bool game_dos(CPU *c) {
    switch (c->ah) {
    case 0x2a: {
        SDL_Time now;
        SDL_DateTime date = {.year = 1996, .month = 1, .day = 1, .day_of_week = 1};
        if (!headless && SDL_GetCurrentTime(&now))
            SDL_TimeToDateTime(now, &date, true);
        c->cx = date.year;
        c->dx = date.month << 8 | date.day;
        c->al = date.day_of_week;
        return true;
    }
    case 0x43: {
        unsigned addr = seg_off(c->ds, c->dx);
        char path[64];
        unsigned limit = SDL_min(sizeof path, MEM_SIZE - addr);
        if (c->al || strnlen((char *)memory + addr, limit) >= limit)
            return false;
        SDL_strlcpy(path, (char *)memory + addr, sizeof path);
        SDL_IOStream *f = !strstr(path, "..") && allow_path(path) ? game_file(path, "rb") : NULL;
        if (!f) {
            c->flags |= FLAG_CF;
            c->ax = 2;
        } else {
            SDL_CloseIO(f);
            c->cx = 0x20;
        }
        return true;
    }
    case 0x44:
        c->dx = c->bx < 5 ? 0x80 : 0;
        return true;
    case 0x36:
        c->ax = 8;
        c->bx = 8192;
        c->cx = 512;
        c->dx = 16384;
        return true;
    case 0x0b:
    case 0x29:
        c->al = 0;
        return true;
    case 0x58:
    case 0x67:
        return true;
    }
    return false;
}

static bool game_interrupt(CPU *c, unsigned n) {
    if (n == 0xf1) {
        c->ax = 0;
        return true;
    }
    if (n == 0x66)
        return driver(c);
    if (n == 3 || n == 0x3d)
        return true;
    if (n >= 0x34 && n <= 0x3c) {
        cpu_interrupt16(c, n, c->ip);
        return true;
    }
    if (n == 0x67)
        return dos_ems(c);
    if (n == 0x1a) {
        c->cx = elapsed / 54925 >> 16;
        c->dx = elapsed / 54925;
        c->al = 0;
        return true;
    }
    return bios_keyboard(c, n);
}
