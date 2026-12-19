#include "bios_keyboard.h"

static bool allow_path(char *path) {
    if (!SDL_strncasecmp(path, "EFFECT\\", 7))
        path[6] = '/';
    return !strpbrk(path, ":\\") && (!strchr(path, '/') ||
           (!SDL_strncasecmp(path, "EFFECT/", 7) && !strchr(path + 7, '/')));
}

static bool save_file(const char *path) {
    return !SDL_strcasecmp(path, "N2TMR.DAT") ||
           (!SDL_strncasecmp(path, "N2UNT", 5) && path[5] >= '0' && path[5] <= '7' &&
            !SDL_strcasecmp(path + 6, ".DAT"));
}

static bool relative_menu;
static void mouse_input(int x, int y, int state);

// The list selector recentres the DOS pointer every retrace. SDL still
// reports absolute coordinates, so feed it deltas only while in a list.
static void game_mouse_point(int x, int y, int state) {
    static int previous_x, previous_y;
    static bool seen;
    if (relative_menu && seen)
        mouse_input(mx + x - previous_x, my + y - previous_y, state);
    else if (!relative_menu)
        mouse_input(x, y, state);
    previous_x = x;
    previous_y = y;
    seen = true;
}

static bool interrupt_hook(CPU *c, unsigned n) {
    if (n != 0x33)
        return false;
    if (c->ax == 4)
        relative_menu = c->cs == 0x1df3 && c->ip == 0x1d6;
    if (c->ax != 0x14)
        return false;
    int mask = mouse_mask, cs = mouse_cs, ip = mouse_ip;
    mouse_mask = c->cx;
    mouse_cs = c->es;
    mouse_ip = c->dx;
    c->cx = mask;
    c->es = cs;
    c->dx = ip;
    return true;
}

static int code_module(CPU *c) {
    if (c->cs == 0x1306 && c->ip == 0x48bb)
        relative_menu = false;
    return c->cs == images[0].base ? 0 : module;
}

static void start_image(int id) {
    psp = images[id].base - (id ? 16 : 0);
    cpu.ds = cpu.es = psp;
    cpu.ip = id ? 0 : 0x100;
    cpu.ax = 0;
    heap = cpu.ss + (cpu.sp >> 4) + 1;
    memset(memory + psp * 16, 0, 256);
    mem_write8(&cpu, psp, 0x81, 13);
    mem_write16(&cpu, 0x40, 0x1a, 0x1e);
    mem_write16(&cpu, 0x40, 0x1c, 0x1e);
}

static void execute(CPU *c, const char *path) { fail("Unexpected EXEC %s", path); }

static void terminate(CPU *c) {
    LOG("%llu exit %d status %02x\n", elapsed, module, c->al);
    if (!module) {
        quit = 1;
        return;
    }
    // PLAY.BAT ends with SB220.COM /R. Reload at the discarded game's
    // PSP, leaving the original resident copy and saved vectors intact.
    module = 0;
    mouse_mask = 0;
    memcpy(memory + psp * 16, images[0].data, images[0].size);
    memcpy(memory + psp * 16 + 0x80, "\003 /R\r", 5);
    mem_write16(c, psp, 2, 0xa000);
    c->cs = c->ss = c->ds = c->es = psp;
    c->sp = images[0].sp;
    c->ip = 0x100;
    c->flags = 0x202;
}

static bool game_dos(CPU *c) {
    switch (c->ah) {
    case 0x06:
        if (c->dl != 0xff)
            return false;
        c->ah = 0;
        bios_keyboard(c, 0x16);
        if (c->flags & FLAG_ZF)
            c->al = 0;
        c->ah = 6;
        return true;
    case 0x0c:
        mem_write16(c, 0x40, 0x1a, mem_read16(c, 0x40, 0x1c));
        return true;
    case 0x2a: {
        SDL_DateTime date = {.year = 1996, .month = 5, .day = 25, .day_of_week = 6};
        SDL_Time now;
        if (!headless && SDL_GetCurrentTime(&now))
            SDL_TimeToDateTime(now, &date, true);
        c->cx = date.year;
        c->dh = date.month;
        c->dl = date.day;
        c->al = date.day_of_week;
        return true;
    }
    case 0x31:
        if (!module) {
            load(1);
            return true;
        }
    }
    return false;
}

static bool game_interrupt(CPU *c, unsigned n) {
    if (n == 0x60 || n == 0x61) {
        cpu_interrupt16(c, n, c->ip);
        return true;
    }
    return false;
}
