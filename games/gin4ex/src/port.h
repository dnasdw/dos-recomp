#include "dos_ems.h"
#define DOS_EMS_DEVICE

static uint16_t dta_seg, dta_off;

static CPU parent;
static unsigned parent_heap, result;
static const char *names[] = {"G4X.EXE",      "G4XINIT.EXE", "G4XSELSD.EXE", "G4XOPEN.EXE",
                              "G4XSTART.EXE", "G4XSTR.EXE",  "G4XTAC.EXE",   "G4XGOVER.EXE",
                              "G4XCMPL.EXE",  "G4XEND.EXE",  "SYNUPS.COM",   "SYNPLAY.EXE"};
#define FIRST_IMAGE 10
#define DOS_IRQ0_EOI

static int code_module(const CPU *c) {
    if (c->cs == 0xb000)
        return 10;
    if (c->cs == 0xc000)
        return 11;
    return module;
}

static bool allow_path(char *path) { return !strpbrk(path, ":/\\"); }

static bool save_file(const char *path) {
    if (strlen(path) == 12 && !SDL_strncasecmp(path, "G4XUSR", 6) && SDL_isdigit(path[7]) &&
        (path[6] == '0' || (path[6] == '1' && path[7] <= '3')) && !SDL_strcasecmp(path + 8, ".DAT"))
        return true;
    return !SDL_strcasecmp(path, "G4X.ENV") || !SDL_strcasecmp(path, "$TRANSIT.TMP") ||
           !SDL_strcasecmp(path, "$SAVESTR.TMP");
}

static void start_image(int id) {
    if (id == DOS_PRELUDE_IMAGE) {
        memcpy(memory + 0xf000a, "EMMXXXX0", 8);
        mem_write16(&cpu, 0x40, 0x1a, 0x1e);
        mem_write16(&cpu, 0x40, 0x1c, 0x1e);
        current_drive = 3;
        cpu.ds = cpu.es = psp = images[id].base - 16;
        mem_write16(&cpu, psp, 0x2c, 0x180);
        mem_write16(&cpu, psp, 0x80, 0x0d00);
        mem_write16(&cpu, 0x180, 2, 1);
        strcpy((char *)memory + 0x1804, "LOGO.EXE");
        return;
    }
    if (id == 10)
        current_drive = 2;
    extern const uint16_t gin4ex_entry[][2];
    if (id < 10) {
        cpu.cs = gin4ex_entry[id][0];
        cpu.ip = gin4ex_entry[id][1];
    } else if (id == 10)
        cpu.ip = 0x100;
    cpu.ax = 0;
    cpu.ds = cpu.es = psp = images[id].base - (id == 10 ? 0 : 16);
    dta_seg = psp;
    dta_off = 0x80;
    memset(memory + psp * 16, 0, 256);
    mem_write16(&cpu, psp, 0x2c, 0x180);
    mem_write16(&cpu, psp, 0x80, 0x0d00);
    mem_write16(&cpu, 0x180, 2, 1);
    // The launcher's EXEC names are bare and lowercase. GOVER and CMPL
    // compare argv[0] literally before choosing transit data or a demo.
    char *program = (char *)memory + 0x1804;
    SDL_strlcpy(program, names[id], 64);
    SDL_strlwr(program);
    // SYNUPS detects the FM hardware through the DOS environment.
    if (id == 10)
        strcpy((char *)memory + 0x1800, "BLASTER=A220 I7 D1 T6");
    else
        mem_write16(&cpu, 0x180, 0, 0);
    if (!id) {
        mem_write16(&cpu, 0x40, 0x1a, 0x1e);
        mem_write16(&cpu, 0x40, 0x1c, 0x1e);
        memcpy(memory + 0xf000a, "EMMXXXX0", 8);
        // Inline MSEM87 operands from overlays end at a compiled RETF here.
        mem_write8(&cpu, 0xd000, 8, 0xcb);
    }
}

static void execute(CPU *c, const char *path) {
    LOG("exec %s %04x\n", path, c->ax);
    if (*path && path[1] == ':')
        path += 2;
    if (*path == '\\')
        path++;
    for (int i = 1; !module && i < 10; i++) {
        if (SDL_strcasecmp(names[i], path))
            continue;
        unsigned tail = seg_off(mem_read16(c, c->es, c->bx + 4), mem_read16(c, c->es, c->bx + 2));
        uint8_t args[128];
        if (tail > MEM_SIZE - 128 || memory[tail] > 126)
            fail("Bad EXEC arguments");
        memcpy(args, memory + tail, memory[tail] + 2);
        LOG("args %.*s\n", args[0], args + 1);
        parent = *c;
        parent_heap = heap;
        // Preserve G4X, the two resident drivers and their interrupt vectors.
        memset(memory + 0x5f00, 0, 0xa0000 - 0x5f00);
        load(i);
        memcpy(memory + psp * 16 + 0x80, args, args[0] + 2);
        return;
    }
    fail("Unexpected EXEC %s", path);
}

static void terminate(CPU *c) {
    LOG("exit %d %04x\n", module, c->ax);
    if (module == DOS_PRELUDE_IMAGE) {
        quit = 1;
        return;
    }
    if (module >= 10) {
        load(module == 10 ? 11 : 0);
        return;
    }
    if (!module) {
        quit = 1;
        return;
    }
    for (int h = 5; h < 64; h++)
        if (handles[h]) {
            SDL_CloseIO(handles[h]);
            handles[h] = NULL;
        }
    result = c->al;
    *c = parent;
    module = 0;
    psp = images[0].base - 16;
    dta_seg = psp;
    dta_off = 0x80;
    heap = parent_heap;
    mouse_mask = 0;
}

static SDL_IOStream *game_file(const char *, const char *);
static bool game_dos(CPU *c) {
    switch (c->ah) {
    case 0x31:
        terminate(c);
        return true;
    case 0x33:
        c->dl = 0;
        return true;
    case 0x2f:
        c->es = dta_seg;
        c->bx = dta_off;
        return true;
    case 0x1a:
        dta_seg = c->ds;
        dta_off = c->dx;
        return true;
    case 0x4e: {
        unsigned at = seg_off(c->ds, c->dx), dta = seg_off(dta_seg, dta_off);
        char name[64], *path = name;
        if (at > MEM_SIZE - sizeof name || !memchr(memory + at, 0, sizeof name) ||
            dta > MEM_SIZE - 43) {
            c->flags |= FLAG_CF;
            c->ax = 18;
            return true;
        }
        SDL_strlcpy(name, (char *)memory + at, sizeof name);
        LOG("find %.40s\n", path);
        unsigned drive = cd_path(&path);
        SDL_IOStream *f = NULL;
        if (drive == 3)
            f = cd_open(path);
        else if (drive == 2 && allow_path(path) && !strstr(path, ".."))
            f = game_file(path, "rb");
        if (f) {
            mem_write8(c, dta_seg, dta_off + 21, drive == 3 ? 1 : 0x20);
            mem_write32(c, dta_seg, dta_off + 26, SDL_GetIOSize(f));
            SDL_strlcpy((char *)memory + dta + 30, path, 13);
            SDL_CloseIO(f);
            return true;
        }
    }
    case 0x4f:
        c->flags |= FLAG_CF;
        c->ax = 18;
        return true;
    case 0x2a: {
        SDL_Time now;
        SDL_DateTime dt;
        if (!headless && SDL_GetCurrentTime(&now) && SDL_TimeToDateTime(now, &dt, true)) {
            c->cx = dt.year;
            c->dh = dt.month;
            c->dl = dt.day;
            c->al = dt.day_of_week;
        } else {
            c->cx = 1996;
            c->dx = 0x101;
            c->al = 1;
        }
        return true;
    }
    case 0x0b:
    case 0x29:
        c->al = 0;
        return true;
    case 0x44:
        c->dx = c->bx < 5 ? 0x80 : 0;
        return true;
    case 0x4d:
        c->ax = result;
        return true;
    case 0x43:
        c->cx = 0x20;
        return true;
    case 0x58:
    case 0x67:
        return true;
    }
    return false;
}

#include "bios_keyboard.h"

static bool game_interrupt(CPU *c, unsigned n) {
    // Resident audio services and the game's linked floating point library.
    if (n == 0xd2 || n == 0xd3 || (n >= 0x34 && n <= 0x3c)) {
        cpu_interrupt16(c, n, c->ip);
        return true;
    }
    if (n == 0x16 && (c->ah == 2 || c->ah == 0x14)) {
        c->al = 0;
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
