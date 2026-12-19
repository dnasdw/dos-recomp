#include "port.h"
#include "step.h"
#include <stdarg.h>

int direction = 1, fpu_cmp = 1;
#ifdef DOS_COVERAGE
uint8_t hits[BLOCK_COUNT];
unsigned last_hit;
#endif

uint32_t missing_pc(uint32_t pc) {
    fail("TUNTOWN.EXE missing %08x from %08x esp=%08x", pc, g_cur_func, g_esp);
    return 0;
}

void run_guest(uint32_t pc) {
    int df = direction, cmp = fpu_cmp;
    direction = 1;
    while (pc != RECOMP_RETADDR) {
        if (pc >= 0x406d2f && pc < 0x40beaa && miles(pc, &g_eax, g_esp)) {
            pc = MEM32(g_esp);
            g_esp += 4;
            continue;
        }
        g_cur_func = pc;
        pc = step(pc);
        if (++g_backedges == 512) {
            g_backedges = 0;
            dos32_advance(dos32_virtual_clock ? 0.0001 : 0);
        }
    }
    direction = df;
    fpu_cmp = cmp;
}

static bool writable(const char *name) {
    if (!SDL_strcasecmp(name, "SETUP.SAV"))
        return true;
    return strlen(name) == 12 &&
           (!SDL_strncasecmp(name, "SAVE\\MA", 7) || !SDL_strncasecmp(name, "SAVE\\SM", 7)) &&
           SDL_isalnum(name[7]) && !SDL_strcasecmp(name + 8, ".SAV");
}

int service(int n, dos32_regs *r) {
    if (n != 0x21)
        return 0;
    unsigned op = (r->eax >> 8) & 255;
    if (op == 0x3c || op == 0x3d || op == 0x41 || op == 0x5b || op == 0x43 || op == 0x4e) {
        const char *name = (const char *)dos32_mem(r->rm ? r->ds * 16 + (uint16_t)r->edx : r->edx);
        if (getenv("TUNTOWN_LOG"))
            fprintf(stderr, "%08x %04x %s\n", g_cur_func, r->eax & 65535, name);
        if (name[0] && name[1] == ':')
            name += 2;
        if (*name == '\\')
            ++name;
        if (!strpbrk(name, ":/") && *name != '\\' && !strstr(name, "..")) {
            if (op == 0x3d && !writable(name))
                r->eax &= ~3u;
            if (op == 0x3d || op == 0x4e || op == 0x43 || writable(name))
                return 0;
        }
    } else if (op != 0x3b && op != 0x56) {
        return 0;
    }
    r->flags |= 1;
    r->eax = 5;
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
    if (SDL_snprintf(path, sizeof path, "%s%s", SDL_GetBasePath(), name) >= (int)sizeof path)
        return NULL;
    return SDL_IOFromFile(path, mode);
}
