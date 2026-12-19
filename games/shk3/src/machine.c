#include "port.h"
#include "step.h"
#include <stdarg.h>

int direction = 1, fpu_cmp = 1;
#ifdef DOS_COVERAGE
uint8_t hits[BLOCK_COUNT];
unsigned last_hit;
#endif

uint32_t missing_pc(uint32_t pc) {
    fail("SHK3_.EXE missing %08x from %08x esp=%08x", pc, g_cur_func, g_esp);
    return 0;
}

void run_guest(uint32_t pc) {
    // The pan at 0040AA4F can be interrupted twelve bytes above a stack
    // slot later reused by the animation decoder (00409C3D). DOS leaves
    // the interrupted PC in the popped IRQ frame. Our dispatch sentinel
    // is not a guest address and must not leak into that slot.
    uint32_t frame = g_esp, resume = g_cur_func;
    bool interrupt = pc != ENTRY;
    int df = direction, cmp = fpu_cmp;
    direction = 1;
    while (pc != RECOMP_RETADDR) {
        // The PIT handler chains through PUSHFD / CALL FAR to the BIOS.
        if (pc == 0xfff00080u) {
            pc = MEM32(g_esp);
            recomp_lookup_manual(0xfff00080u)();
            recomp_set_if(MEM32(g_esp) & 512);
            g_esp += 4;
            continue;
        }
        g_cur_func = pc;
        pc = step(pc);
        if (pc == 0x404e1a) {
            // Only the first entry follows archive cleanup. A retry means
            // the game's SHK3.YIN check rejected the mounted image.
            unsigned disc = MEM8(0x492557);
            if (g_cur_func != 0x404e17)
                fail("SHK3.YIN failed validation on disc %u", disc);
            select_disc(disc);
            // Skip just the insert-disc dialogue and its Space wait.
            // Resume at the original file check and archive reopen.
            pc = 0x404e34;
        }
        if (++g_backedges == 512) {
            g_backedges = 0;
            g_cur_func = pc;
            dos32_advance(dos32_virtual_clock ? 0.00015 : 0);
        }
    }
    if (interrupt && MEM32(frame) == RECOMP_RETADDR)
        MEM32(frame) = resume;
    direction = df;
    fpu_cmp = cmp;
}

static SDL_IOStream *files[64];
static bool can_write[64];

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
    return !SDL_strcasecmp(name, "SAVEHEAD.DAT") || !SDL_strcasecmp(name, "SETUP.CFG") ||
           (strlen(name) == 10 && !SDL_strncasecmp(name, "SHK3-", 5) &&
            SDL_isdigit(name[5]) && !SDL_strcasecmp(name + 6, ".SAV"));
}

static int error(dos32_regs *r, int code) {
    r->eax = code;
    r->flags |= 1;
    return 1;
}

int service(int n, dos32_regs *r) {
    if (n == 0x1c) // No user timer installed yet.
        return 1;
    if (n != 0x21)
        return 0;
    unsigned op = (r->eax >> 8) & 255, al = r->eax & 255, h = r->ebx & 65535;
    uint32_t p = r->rm ? r->ds * 16 + (uint16_t)r->edx : r->edx;
    const char *name = (const char *)dos32_mem(p);
    SDL_IOStream *file = h < SDL_arraysize(files) ? files[h] : NULL;
    uint32_t count = r->rm ? (uint16_t)r->ecx : r->ecx;
    switch (op) {
    case 0x43:
        if (al)
            return error(r, 5);
        if (SDL_strcasecmp(name, "D:SHK3.YIN"))
            return 0;
        r->ecx = 0x21;
        break;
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
        if (!SDL_strncasecmp(name, "C:\\", 3))
            name += 3;
        if (op == 0x3c && !writable(name))
            return error(r, 5);
        if ((name[0] == 'd' || name[0] == 'D') && name[1] == ':') {
            name += 2;
            if (*name == '\\' || *name == '/')
                name++;
            file = disc_file(name);
        } else {
            const char *mode = op == 0x3c ? "w+b" : (al & 3) && writable(name) ? "r+b" : "rb";
            file = strpbrk(name, "/\\:") || strstr(name, "..") ? NULL : game_file(name, mode);
        }
        if (getenv("SHK3_LOG"))
            fprintf(stderr, "open %s %x -> %u\n", name, r->eax & 65535, file ? h : 0);
        if (!file)
            return error(r, 2);
        can_write[h] = writable(name) && (op == 0x3c || (al & 3));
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
            if (!can_write[h])
                return error(r, 5);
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
