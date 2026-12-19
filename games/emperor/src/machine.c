#include "port.h"
#include "step.h"
#include <stdarg.h>
#include "screen.h"

int direction = 1, fpu_cmp = 1;
#ifdef DOS_COVERAGE
uint8_t hits[BLOCK_COUNT];
unsigned last_hit;
#endif

uint32_t missing_pc(uint32_t pc) {
    fail("SKING.EXE missing %08x from %08x esp=%08x", pc, g_cur_func, g_esp);
    return 0;
}

void run_guest(uint32_t pc) {
    int df = direction, cmp = fpu_cmp;
    direction = 1;
    while (pc != RECOMP_RETADDR) {
        g_cur_func = pc;
        pc = step(pc);
        // INT 1Ch chains to the saved vector with PUSHFD / CALL FAR.
        if (pc == 0xfff001c0u) {
            uint32_t resume = MEM32(g_esp);
            recomp_lookup_manual(pc)();
            recomp_set_if(MEM32(g_esp) & 512);
            g_esp += 4;
            pc = resume;
        }
        if (pc != RECOMP_RETADDR && pc - 0x400000u >= 0x94d49u)
            fail("Unexpected target %08x from %08x", pc, g_cur_func);
        if (++g_backedges == 512) {
            g_backedges = 0;
            dos32_advance(dos32_virtual_clock ? 0.0001 : 0);
        }
    }
    direction = df;
    fpu_cmp = cmp;
}

static SDL_IOStream *files[64];
static char save_names[64][10];

void close_files(void) {
    for (unsigned i = 5; i < SDL_arraysize(files); ++i)
        if (files[i]) {
            SDL_CloseIO(files[i]);
            files[i] = NULL;
        }
}

static bool local_path(char *path, size_t size, const char *name) {
    int n = SDL_snprintf(path, size, "%s%s", SDL_GetBasePath(), name);
    return n >= 0 && (size_t)n < size;
}

static bool writable(const char *name) {
    return strlen(name) == 9 && !SDL_strncasecmp(name, "king", 4) &&
           name[4] >= '1' && name[4] <= '5' && !SDL_strcasecmp(name + 5, ".sav");
}

static bool resource(const char *name) {
    const char *ext = strrchr(name, '.');
    if (!ext || strpbrk(name, "/\\:") || strstr(name, ".."))
        return false;
    return writable(name) || !SDL_strcasecmp(ext, ".pic") || !SDL_strcasecmp(ext, ".flc") ||
           !SDL_strcasecmp(name, "chinese.fnt") || !SDL_strcasecmp(name, "chinese.idx") ||
           !SDL_strcasecmp(name, "sound.bin") || !SDL_strcasecmp(name, "soundrv.com") ||
           !SDL_strcasecmp(name, "vector.com");
}

static int error(dos32_regs *r, int code) {
    r->eax = code;
    r->flags |= 1;
    return 1;
}

int service(int n, dos32_regs *r) {
    if (n == 0x10 && (uint16_t)r->eax == 0x12)
        screen_reset();
    if (n == 0x66)
        return driver(r);
    if (n == 0x1c) // No user timer installed yet.
        return 1;
    if (n != 0x21)
        return 0;
    unsigned op = (r->eax >> 8) & 255, al = r->eax & 255, h = r->ebx & 65535;
    uint32_t p = r->rm ? r->ds * 16 + (uint16_t)r->edx : r->edx;
    const char *name = (const char *)dos32_mem(p);
    SDL_IOStream *file = h < SDL_arraysize(files) ? files[h] : NULL;
    uint32_t count = r->rm ? (uint16_t)r->ecx : r->ecx;
    if (op == 0x3c || op == 0x3d || op == 0x41) {
        if (!strncmp(name, ".\\", 2))
            name += 2;
    }
    switch (op) {
    case 0x37: // DOS command switch character.
        if (al)
            return error(r, 1);
        r->eax &= ~255u;
        r->edx = (r->edx & ~255u) | '/';
        break;
    case 0x39:
    case 0x3a:
    case 0x3b:
    case 0x56:
    case 0x5b:
        return error(r, 5);
    case 0x41: {
        char path[1024];
        if (!writable(name) || !local_path(path, sizeof path, name) || !SDL_RemovePath(path))
            return error(r, 5);
        break;
    }
    case 0x3c:
    case 0x3d: {
        for (h = 5; h < SDL_arraysize(files) && files[h]; ++h) {
        }
        if (h == SDL_arraysize(files))
            return error(r, 4);
        if (!resource(name) || (op == 0x3c && !writable(name)))
            return error(r, 5);
        const char *mode = op == 0x3c ? "w+b" : (al & 3) && writable(name) ? "r+b" : "rb";
        char upper[32];
        file = game_file(name, mode);
        if (!file && op == 0x3d && SDL_strlcpy(upper, name, sizeof upper) < sizeof upper) {
            name = SDL_strupr(upper);
            file = game_file(name, mode);
        }
        if (getenv("EMPEROR_LOG"))
            fprintf(stderr, "open %s %x -> %u\n", name, op, file ? h : 0);
        if (!file)
            return error(r, 2);
        SDL_strlcpy(save_names[h], strchr(mode, '+') ? name : "", sizeof save_names[h]);
        files[h] = file;
        r->eax = h;
        break;
    }
    case 0x3e:
    case 0x3f:
    case 0x40:
    case 0x42:
        if (h <= 4)
            return 0;
        if (!file)
            return error(r, 6);
        if (op == 0x3e) {
            SDL_CloseIO(file);
            files[h] = NULL;
        } else if (op == 0x3f) {
            r->eax = (uint32_t)SDL_ReadIO(file, dos32_mem(p), count);
        } else if (op == 0x40) {
            if (!save_names[h][0])
                return error(r, 5);
            // Watcom O_TRUNC at 48B026 issues a zero-length DOS write at
            // offset zero when overwriting a slot of a different size.
            if (!count) {
                if (SDL_TellIO(file) != 0)
                    return error(r, 5);
                SDL_CloseIO(file);
                files[h] = game_file(save_names[h], "w+b");
                if (!files[h])
                    return error(r, 5);
                r->eax = 0;
                break;
            }
            r->eax = (uint32_t)SDL_WriteIO(file, dos32_mem(p), count);
            if (r->eax != count)
                return error(r, 5);
        } else {
            int32_t offset = (r->ecx << 16) | (r->edx & 65535);
            Sint64 pos = SDL_SeekIO(file, offset, (SDL_IOWhence)al);
            if (pos < 0)
                return error(r, 25);
            r->eax = (uint16_t)pos;
            r->edx = (uint16_t)(pos >> 16);
        }
        break;
    default:
        return 0;
    }
    r->flags &= ~1u;
    return 1;
}

void fail(const char *format, ...) {
    va_list ap;
    va_start(ap, format);
    vfprintf(stderr, format, ap);
    va_end(ap);
    fputc('\n', stderr);
    exit(1);
}

SDL_IOStream *game_file(const char *name, const char *mode) {
    char path[1024];
    if (!local_path(path, sizeof path, name))
        return NULL;
    return SDL_IOFromFile(path, mode);
}
