#include "port.h"
#include "step.h"
#include <stdarg.h>

int direction = 1, fpu_cmp = 1;
#ifdef DOS_COVERAGE
uint8_t hits[BLOCK_COUNT];
unsigned last_hit;
#endif

uint32_t missing_pc(uint32_t pc) {
    fail("LOAK.EXE missing %08x from %08x esp=%08x", pc, g_cur_func, g_esp);
    return 0;
}

void run_guest(uint32_t pc) {
    bool mouse_callback = pc == 0x49d7b0;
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
        if (pc == 0x446af9 && g_eax <= 1)
            select_disc(g_eax + 1);
        // With the ISO already mounted, the first ID check succeeds.
        // Use the game's post-swap success block so saves and music
        // also use the new disc number at 0x53cb08.
        if (pc == 0x446b18)
            pc = 0x446b73;
        if (pc == 0x446b1d)
            fail("LOAK disc %u failed validation", MEM32(g_ebp - 0x10) + 1);
        if (pc >= 0x48ef00 && pc < 0x497000 && miles(pc, &g_eax, g_esp)) {
            pc = MEM32(g_esp);
            g_esp += 4;
            continue;
        }
        g_cur_func = pc;
        pc = step(pc);
        if (pc != RECOMP_RETADDR && pc - 0x400000u >= 0x1154c0u && pc - 0xfff00000u >= 4096)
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
    if (!SDL_strcasecmp(name, "ociv.cfg"))
        return true;
    if (SDL_strncasecmp(name, "save\\", 5))
        return false;
    name += 5;
    return strlen(name) == 8 && !SDL_strncasecmp(name, "uj", 2) &&
           SDL_isdigit(name[2]) && SDL_isdigit(name[3]) && !SDL_strcasecmp(name + 4, ".sav");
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
    static uint32_t dta = 0x180;
    static unsigned cd_search;
    switch (op) {
    case 0x1a:
        dta = p;
        return 0;
    case 0x43: {
        if (al || SDL_strncasecmp(name, "D:\\", 3))
            return 0;
        SDL_IOStream *disc = disc_file(name + 3);
        if (!disc)
            return error(r, 2);
        SDL_CloseIO(disc);
        r->ecx = 0x21;
        break;
    }
    case 0x4e:
        cd_search = 0;
        if (SDL_strcasecmp(name, "D:\\LOAK\\*.*"))
            return 0;
        cd_search = 2;
        // Fall through. LOAK.EXE walks the directory after a disc change.
    case 0x4f:
        if (!cd_search)
            return 0;
        while (cd_search <= 16) {
            char path[32];
            unsigned index = cd_search++;
            if (index <= 14)
                SDL_snprintf(path, sizeof path, "LOAK\\LOAK.%03u", index);
            else
                SDL_strlcpy(path, index == 15 ? "LOAK\\LOAK.ID" : "LOAK\\OCIV.DAT", sizeof path);
            SDL_IOStream *disc = disc_file(path);
            if (!disc)
                continue;
            uint32_t size = (uint32_t)SDL_GetIOSize(disc);
            SDL_CloseIO(disc);
            uint8_t *record = dos32_mem(dta);
            memset(record, 0, 43);
            record[21] = 0x21;
            memcpy(record + 26, &size, 4);
            SDL_strlcpy((char *)record + 30, path + 5, 13);
            r->flags &= ~1u;
            return 1;
        }
        return error(r, 18);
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
            file = (!SDL_strncasecmp(name, "save\\", 5) ? strpbrk(name + 5, "/\\:") :
                    !SDL_strncasecmp(name, "drv\\", 4) ? strpbrk(name + 4, "/\\:")
                                                       : strpbrk(name, "/\\:")) ||
                           strstr(name, "..")
                       ? NULL
                       : game_file(name, mode);
        }
        if (getenv("LOAK_LOG"))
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
