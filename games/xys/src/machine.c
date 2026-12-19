#include "port.h"
#include "step.h"
#include <stdarg.h>

int direction = 1, fpu_cmp = 1;
#ifdef DOS_COVERAGE
uint8_t hits[BLOCK_COUNT];
unsigned last_hit;
#endif

uint32_t missing_pc(uint32_t pc) {
    fail("MAP.EXE missing %08x from %08x esp=%08x", pc, g_cur_func, g_esp);
    return 0;
}

void run_guest(uint32_t pc) {
    if (pc == ENTRY)
        MEM32(0x473c58) = 0; // Use existing VBE 2.0 BIOS.
    bool mouse_callback = pc == 0x40c360;
    unsigned saved_if = recomp_get_if();
    int df = direction, cmp = fpu_cmp;
    direction = 1;
    while (pc != RECOMP_RETADDR) {
        // MGL chains with PUSHFD / CALL FAR. The BIOS timer also
        // delivers INT 1Ch before returning through that interrupt frame.
        if (pc - 0xfff00000u < 4096) {
            uint32_t resume = MEM32(g_esp);
            if (pc == 0xfff00080u)
                recomp_int(0x1c);
            recomp_lookup_manual(pc)();
            recomp_set_if(MEM32(g_esp) & 512);
            g_esp += 4;
            pc = resume;
            continue;
        }
        if (pc >= 0x449000 && pc < 0x44f000 && miles(pc, &g_eax, g_esp)) {
            pc = MEM32(g_esp);
            g_esp += 4;
            continue;
        }
        g_cur_func = pc;
        pc = step(pc);
        if (pc != RECOMP_RETADDR && pc - 0x400000u >= 0x66895u && pc - 0xfff00000u >= 4096)
            fail("Unexpected target %08x from %08x", pc, g_cur_func);
        if (++g_backedges == 512) {
            g_backedges = 0;
            dos32_advance(dos32_virtual_clock ? 0.00005 : 0);
        }
    }
    // A mouse callback can return with CLI / RETF. The interrupted
    // application inherits the driver's saved IF, not the callback's.
    if (mouse_callback && saved_if != recomp_get_if())
        recomp_set_if(saved_if);
    direction = df;
    fpu_cmp = cmp;
}

static SDL_IOStream *files[64];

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
    // The DOS table at 473F1Fh has 22 chapter slots and three manual slots.
    for (unsigned i = 0; i < 25; ++i) {
        const char *slot = (const char *)program + 0x73f1f + i * 13;
        if (!SDL_strcasecmp(name, slot))
            return true;
    }
    return false;
}

static int error(dos32_regs *r, int code) {
    r->eax = code;
    r->flags |= 1;
    return 1;
}

int service(int n, dos32_regs *r) {
    // UniVBE checks the version even for a 256-byte controller query.
    // Offer the only required VBE mode, with both far pointers in that buffer.
    if (n == 0x10 && (uint16_t)r->eax == 0x4f00 && r->rm) {
        uint32_t p = (r->es << 4) + (uint16_t)r->edi;
        uint8_t *v = dos32_mem(p);
        memset(v, 0, 256);
        memcpy(v, "VESA", 4);
        MEM16(p + 4) = 0x200;
        MEM32(p + 6) = ((uint32_t)r->es << 16) + (uint16_t)r->edi + 0xe0;
        MEM32(p + 14) = ((uint32_t)r->es << 16) + (uint16_t)r->edi + 0xc0;
        MEM16(p + 18) = 16;
        MEM16(p + 0xc0) = 0x101;
        MEM16(p + 0xc2) = 0xffff;
        memcpy(v + 0xe0, "dos32", 6);
        r->eax = 0x4f;
        r->flags &= ~1u;
        return 1;
    }
    if (n == 0x2f && (uint16_t)r->eax == 0x1684) {
        r->es = r->edi = 0; // No Windows virtual device driver.
        return 1;
    }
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
    case 0x63: // No DOS lead-byte table installed.
        r->eax = (r->eax & ~255u) | 0xff;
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
            file = *name == '\\' || strpbrk(name, "/:") || strstr(name, "..")
                       ? NULL : game_file(name, mode);
        }
        if (getenv("XYS_LOG"))
            fprintf(stderr, "open %s %x -> %u\n", name, r->eax & 65535, file ? h : 0);
        if (!file)
            return error(r, 2);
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
