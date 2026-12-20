#include "port.h"
#include "step.h"
#include <stdarg.h>

int pointer_x = 320, pointer_y = 240;
int direction = 1, fpu_cmp = 1;
#ifdef DOS_COVERAGE
uint8_t hits[BLOCK_COUNT];
unsigned last_hit;
#endif

static uint32_t previous_pc;

uint32_t missing_pc(uint32_t pc) {
    fail("DTK missing %08x from %08x esp=%08x", pc, previous_pc, g_esp);
    return 0;
}

void run_guest(uint32_t pc) {
    int df = direction, cmp = fpu_cmp;
    direction = 1;
    while (pc != RECOMP_RETADDR) {
        if (miles(pc, &g_eax, g_esp)) {
            pc = MEM32(g_esp);
            g_esp += 4;
            continue;
        }
        // 45C341 frees the old 41-byte records, but 45C34F skips
        // replacement when the new list is empty. Clear the stale owner
        // before 45C428 can free a newly allocated battle map instead.
        if (pc == 0x45c346 && !MEM16(g_ebx + 10))
            MEM32(g_ebx + 6) = 0;
        // SANGOW's constructor leaves the effects switch uninitialized.
        // Only the options menu copies it into the wrapper (435922h).
        // Apply the saved flag on first play and after each load as well.
        if (pc == 0x435770)
            MEM16(MEM32(g_esp + 4) + 0x1b) = MEM16(0x4ca7b8);
        // The driver reads relative mickeys (INT 33h/B) and adds them to
        // its own cursor. Return the distance from that cursor to the SDL
        // pointer, including after the game has repositioned it.
        if (pc == 0x447034) {
            MEM32(g_esp + 16) = pointer_x - MEM16(g_ebx + 0x2028);
            MEM32(g_esp + 20) = pointer_y - MEM16(g_ebx + 0x2026);
        }
        previous_pc = g_cur_func;
        g_cur_func = pc;
        pc = step(pc);
        dos32_on_poll = NULL;
        if (++g_backedges == 512) {
            g_backedges = 0;
            dos32_advance(dos32_virtual_clock ? 0.00005 : 0);
        }
    }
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
    if (n < 0 || (size_t)n >= size)
        return false;
    for (char *q = path + strlen(SDL_GetBasePath()); *q; ++q)
        *q = *q == '\\' ? '/' : SDL_toupper(*q);
    return true;
}

static bool writable(const char *name) {
    return strlen(name) == 17 && !SDL_strncasecmp(name, "DATA\\SANDATA", 12) &&
           name[12] >= '0' && name[12] <= '9' && !SDL_strcasecmp(name + 13, ".SAV");
}

static bool resource(const char *name) {
    return *name && *name != '\\' && !strpbrk(name, "/:") && !strstr(name, "..");
}

static int error(dos32_regs *r, int code) {
    r->eax = code;
    r->flags |= 1;
    return 1;
}

// INT 16h and DOS direct reads can sleep without executing another
// compiled block. Advance replay time while waiting for the next key.
static void keyboard_wait(void) {
    dos32_on_poll = NULL;
    dos32_advance(1.0 / 70);
    dos32_on_poll = keyboard_wait;
}

int service(int n, dos32_regs *r) {
    unsigned ah = (r->eax >> 8) & 255;
    if (dos32_virtual_clock && ((n == 0x16 && (ah == 0 || ah == 0x10)) ||
                                (n == 0x21 && (ah == 7 || ah == 8))))
        dos32_on_poll = keyboard_wait;
    // No vendor SVGA BIOS extensions. Leave AX unchanged on detection.
    if (n == 0x10 && ((uint16_t)r->eax == 0x6f00 || (uint16_t)r->eax == 0x5f00))
        return 1;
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
        if (!SDL_strncasecmp(name, "C:\\DTK\\", 7))
            name += 7;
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
        if (getenv("DTK_LOG"))
            fprintf(stderr, "open %s %x\n", name, r->eax);
        if (!resource(name) || (op == 0x3c && !writable(name)))
            return error(r, 5);
        const char *mode = op == 0x3c ? "w+b" : (al & 3) && writable(name) ? "r+b" : "rb";
        file = game_file(name, mode);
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
    if (!strcmp(mode, "wb")) {
        // Host replay artifacts have case-sensitive names.
        int n = SDL_snprintf(path, sizeof path, "%s%s", SDL_GetBasePath(), name);
        if (n < 0 || (size_t)n >= sizeof path)
            return NULL;
    } else if (!local_path(path, sizeof path, name))
        return NULL;
    return SDL_IOFromFile(path, mode);
}
