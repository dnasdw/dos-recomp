#include <SDL3/SDL.h>
#ifdef _WIN32
#include <direct.h>
#else
#include <unistd.h>
#endif
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>
#include "host.h"
#include "opl3.h"
#include "platform/font8x8.h"

static CPU cpu, parent[2];
static uint8_t memory[MEM_SIZE];
static int module, quit, headless;
static uint16_t psp, heap, child_heap;
static SDL_Window *window;
static FILE *trace;
static SDL_IOStream *handles[64];
static bool writable[64];
static int mx = 320 * 8, my = 175 * 8, buttons, mouse_mask, mouse_cs, mouse_ip, events;
static unsigned char keys[256], keycode;
static unsigned first, last;
static int pit_low = -1, period = 65536;
static unsigned long long elapsed;
static uint32_t history[32];
static unsigned cursor;
#define LOG(...)                                                                                   \
    do {                                                                                           \
        if (trace)                                                                                 \
            fprintf(trace, __VA_ARGS__);                                                           \
    } while (0)

static void fail(const char *format, ...) {
    char msg[512];
    va_list args;
    va_start(args, format);
    vsnprintf(msg, sizeof msg, format, args);
    va_end(args);
    LOG("%s\n", msg);
    for (int n = 0; n < 32; n++)
        LOG("%08x ", history[(cursor + n) & 31]);
    LOG("\n");
    if (!headless)
        SDL_ShowSimpleMessageBox(SDL_MESSAGEBOX_ERROR, "Angel II", msg, window);
    SDL_Log("%s", msg);
    exit(1);
}
void missing(CPU *c) {
    fail("Module %d: unmapped address %04x:%04x (SS:SP %04x:%04x, DS %04x AX %04x BX %04x)", module,
         c->cs, c->ip, c->ss, c->sp, c->ds, c->ax, c->bx);
}
void recomp_div0(const char *op) { fail("Module %d: %s at %04x:%04x", module, op, cpu.cs, cpu.ip); }

static void step(CPU *c) {
    if (trace)
        history[cursor++ & 31] = (unsigned)c->cs << 16 | c->ip;
    if (c->cs == 0xf000) {
        c->ip = pop16(c);
        c->cs = pop16(c);
        c->flags = pop16(c);
    } else
        images[module].step(c);
}

void far_slot(CPU *c, unsigned at) {
    push16(c, c->cs);
    push16(c, c->ip);
    c->ip = mem_read16(c, c->cs, at);
    c->cs = mem_read16(c, c->cs, at + 2);
}

static void callback(int irq) {
    // Hardware IRQs resume via IRET. Only the mouse driver preserves the
    // entire calling context and expects its callback to return via RETF.
    CPU save = cpu;
    if (irq) {
        uint16_t cs = mem_read16(&cpu, 0, irq * 4 + 2);
        if (cs < images[module].base || cs >= 0xa000)
            return;
        push16(&cpu, cpu.flags);
        cpu.flags &= ~FLAG_IF;
        push16(&cpu, cpu.cs);
        push16(&cpu, cpu.ip);
        cpu.cs = cs;
        cpu.ip = mem_read16(&cpu, 0, irq * 4);
        return;
    } else {
        cpu.cs = mouse_cs;
        cpu.ip = mouse_ip;
        cpu.ax = events & mouse_mask;
        cpu.bx = buttons;
        cpu.cx = mx;
        cpu.dx = my;
        events = 0;
    }
    push16(&cpu, 0xffff);
    push16(&cpu, 0xffff);
    for (int count = 0; cpu.cs != 0xffff; count++) {
        if (count == 2000000)
            fail("Callback %d stalled at %04x:%04x", irq, cpu.cs, cpu.ip);
        step(&cpu);
    }
    cpu = save;
}

static void load(int id) {
    if (id < 0 || id >= 47 || !images[id].step)
        fail("Unexpected overlay %d", id);
    const Image *im = &images[id];
    LOG("%llu load %d\n", elapsed, id);
    module = id;
    memcpy(memory + im->base * 16, im->data, im->size);
    cpu.cs = im->base;
    cpu.ip = id ? 0 : 0x100;
    cpu.ss = im->ss;
    cpu.sp = im->sp;
    cpu.ds = cpu.es = psp = id ? im->base - 16 : im->base;
    cpu.flags = 0x202;
    mem_write16(&cpu, psp, 2, 0xa000);
    if (id == 1) {
        // GO expects an environment MCB. Its 17 paragraphs, the executable
        // and GO's persistent allocations put the child image at 0960:0000.
        mem_write16(&cpu, psp, 0x2c, 0x150);
        mem_write16(&cpu, 0x14f, 3, 0x11);
    }
}
void enter_overlay(CPU *c) {
    if (c->es != images[21].base - 16)
        fail("Unexpected child PSP %04x", c->es);
    parent[1] = *c;
    child_heap = mem_read16(c, c->ds, 0x73c); // GO allocated the child environment first.
    load(mem_read16(c, c->ds, 0x4a));
}

#include "files.h"

static void dos_error(CPU *c, int code) {
    c->flags |= FLAG_CF;
    c->ax = code;
}
static void dos(CPU *c) {
    unsigned addr = seg_off(c->ds, c->dx);
    char *path = (char *)memory + addr;
    SDL_IOStream *f = c->bx < 64 ? handles[c->bx] : NULL;
    c->flags &= ~FLAG_CF;
    switch (c->ah) {
    case 0x09:
        break; // DOS text emitted before graphics mode
    case 0x0d:
        for (int i = 5; i < 64; ++i)
            if (handles[i] && writable[i])
                SDL_FlushIO(handles[i]);
        break;
    case 0x25:
        LOG("vector %02x=%04x:%04x\n", c->al, c->ds, c->dx);
        mem_write16(c, 0, c->al * 4, c->dx);
        mem_write16(c, 0, c->al * 4 + 2, c->ds);
        break;
    case 0x26:
        break; // GO immediately copies and fixes up the PSP itself.
    case 0x30:
        c->ax = 6;
        break;
    case 0x35:
        c->bx = mem_read16(c, 0, c->al * 4);
        c->es = mem_read16(c, 0, c->al * 4 + 2);
        break;
    case 0x3c:
    case 0x3d: {
        unsigned h = 5;
        while (h < 64 && handles[h])
            h++;
        if (h == 64)
            return dos_error(c, 4);
        if (strnlen(path, SDL_min(64, MEM_SIZE - addr)) >= SDL_min(64, MEM_SIZE - addr) ||
            strpbrk(path, "\\/:") || strstr(path, ".."))
            return dos_error(c, 5);
        const char *mode = c->ah == 0x3c ? "wb+" : (c->al & 3) ? "rb+" : "rb";
        writable[h] = strchr(mode, '+') != NULL;
        if (writable[h]) {
            const char *ext = strrchr(path, '.');
            if (!ext || SDL_strcasecmp(ext, ".TST"))
                return dos_error(c, 5);
        }
        handles[h] = game_file(path, mode);
        LOG("%s %s %s\n", mode, path, handles[h] ? "" : "failed");
        if (!handles[h])
            return dos_error(c, 2);
        c->ax = h;
        break;
    }
    case 0x3e:
        if (!f)
            return dos_error(c, 6);
        handles[c->bx] = NULL;
        if (!SDL_CloseIO(f))
            return dos_error(c, 5);
        break;
    case 0x3f:
    case 0x40:
        if (!f || addr + c->cx > MEM_SIZE)
            return dos_error(c, 6);
        c->ax = c->ah == 0x3f ? SDL_ReadIO(f, path, c->cx) : SDL_WriteIO(f, path, c->cx);
        if (SDL_GetIOStatus(f) == SDL_IO_STATUS_ERROR)
            dos_error(c, 5);
        break;
    case 0x42:
        if (!f || c->al > 2 ||
            SDL_SeekIO(f, (int32_t)((uint32_t)c->cx << 16 | c->dx), (SDL_IOWhence)c->al) < 0)
            return dos_error(c, 6);
        {
            Sint64 pos = SDL_TellIO(f);
            c->ax = pos;
            c->dx = pos >> 16;
        }
        break;
    case 0x48:
        if (heap > 0xa000)
            heap = 0xa000;
        if (c->bx > 0xa000 - heap) {
            c->bx = 0xa000 - heap;
            dos_error(c, 8);
        } else {
            c->ax = heap;
            heap += c->bx + 1;
        }
        LOG("alloc %04x -> %04x\n", c->bx, c->ax);
        break;
    case 0x49:
        break; // transient arena reclaimed together on child exit
    case 0x4a:
        heap = c->es + c->bx + 1;
        mem_write16(c, c->es - 1, 1, c->es);
        mem_write16(c, c->es - 1, 3, c->bx);
        break;
    case 0x4b:
        parent[0] = *c;
        load(1);
        break;
    case 0x4c:
        if (module > 1) {
            *c = parent[1];
            module = 1;
            heap = child_heap;
            mouse_mask = 0;
        } else {
            *c = parent[0];
            module = 0;
        }
        break;
    case 0x50:
        psp = c->bx;
        break;
    case 0x62:
    case 0x51:
        c->bx = psp;
        break;
    default:
        fail("Unimplemented DOS %04x at %04x:%04x", c->ax, c->cs, c->ip);
    }
}

#include "sound.h"
#include "video.h"
void interrupt(CPU *c, unsigned n) {
    switch (n) {
    case 0x20:
        quit = 1;
        break;
    case 0x21:
        dos(c);
        break;
    case 0x10:
        video_bios(c);
        break;
    case 0x33:
        switch (c->ax) {
        case 0:
            c->ax = 0xffff;
            c->bx = 2;
            mouse_mask = 0;
            break;
        case 3:
            c->cx = mx;
            c->dx = my;
            c->bx = buttons;
            break;
        case 4:
            mx = c->cx;
            my = c->dx;
            break;
        case 12:
            mouse_mask = c->cx;
            mouse_cs = c->es;
            mouse_ip = c->dx;
            LOG("mouse %x %04x:%04x\n", mouse_mask, mouse_cs, mouse_ip);
            break;
        }
        break;
    case 0x67:
        c->ah = 0x80;
        break; // select GO's file-backed, non-EMS resource path
    default:
        fail("Unimplemented INT %02x (%04x) at %04x:%04x", n, c->ax, c->cs, c->ip);
    }
}

static void tick(unsigned us) {
    static double pit;
    audio_advance(us);
    elapsed += us;
    pit += us * 1.193182;
    if (!(cpu.flags & FLAG_IF))
        return;
    if (pit >= period) {
        pit -= period;
        callback(8);
    }
    // The original DSP driver installs the configured IRQ directly in the IVT.
    if (dsp.irq && (cpu.flags & FLAG_IF)) {
        dsp.irq = 0;
        for (int n = 10; n < 16; n++)
            if ((mem_read16(&cpu, 0, n * 4 + 2) > images[module].base &&
                 mem_read16(&cpu, 0, n * 4 + 2) < 0xa000)) {
                callback(n);
                break;
            }
    }
    if ((cpu.flags & FLAG_IF) && first != last) {
        keycode = keys[first++ & 255];
        callback(9);
    }
    if ((cpu.flags & FLAG_IF) && (events & mouse_mask))
        callback(0);
}

static void run_ms(void) {
    // Bound guest work between IRQ polls, including the driver's busy waits.
    for (int j = 0; j < 1800 && !quit; j++)
        step(&cpu);
    tick(1000);
}
#include "window.h"

static void replay(void) {
    FILE *in = fopen("replay.txt", "r");
    if (!in)
        fail("Missing replay.txt");
    int when, x, y, arg, ms = 0;
    char op;
    while (!quit && fscanf(in, "%d %c %d %d %d", &when, &op, &x, &y, &arg) == 5) {
        while (ms < when && !quit) {
            run_ms();
            ms++;
        }
        if (op == 'k')
            queue_key(arg);
        else if (op == 'm')
            mouse_input(x, y, arg);
        else if (op == 'f') {
            char name[48];
            sprintf(name, "frame%d.raw", arg);
            render();
            FILE *out = fopen(name, "wb");
            if (!out)
                fail("Cannot write frame");
            fwrite(pixels, 1, sizeof pixels, out);
            fclose(out);
            LOG("frame %d module %d %04x:%04x\n", arg, module, cpu.cs, cpu.ip);
        }
    }
    fclose(in);
    LOG("OPL %u PCM %u peak %u\n", opl_count, pcm_count, peak);
}

SDL_AppResult SDL_AppInit(void **state, int argc, char **argv) {
    extern const char notices[];
    if (argc == 2 && !strcmp(argv[1], "--licenses")) {
#ifdef _WIN32
        SDL_ShowSimpleMessageBox(SDL_MESSAGEBOX_INFORMATION, "Angel II", notices, NULL);
#else
        puts(notices);
#endif
        return SDL_APP_SUCCESS;
    }
    headless = argc == 2 && !strcmp(argv[1], "--replay");
    if (!headless) {
        SDL_SetHint(SDL_HINT_TOUCH_MOUSE_EVENTS, "0");
        SDL_SetHint(SDL_HINT_ANDROID_TRAP_BACK_BUTTON, "1");
        if (!SDL_Init(SDL_INIT_VIDEO))
            fail("Video initialization failed: %s", SDL_GetError());
    }
    open_directory();
    if (headless) {
        trace = fopen("trace.txt", "w");
        if (!trace)
            return SDL_APP_FAILURE;
        setvbuf(trace, NULL, _IONBF, 0);
    }
    SDL_IOStream *archive = game_file("UN.SWF", "rb");
    if (!archive)
        fail("Cannot open UN.SWF. Check the original ANGEL2 files.");
    SDL_CloseIO(archive);
    audio_open();
    cpu_init(&cpu);
    cpu.mem = memory;
    for (int n = 0; n < 256; n++) {
        mem_write16(&cpu, 0, 4 * n, n);
        mem_write16(&cpu, 0, 4 * n + 2, 0xf000);
    }
    memcpy(memory + 0xffa6e, font8x8_cp437, 128 * 8);
    load(0);
    if (headless) {
        replay();
        return SDL_APP_SUCCESS;
    }
    open_window();
    return SDL_APP_CONTINUE;
}

void SDL_AppQuit(void *state, SDL_AppResult result) {
    audio_close();
    for (int i = 5; i < 64; ++i)
        if (handles[i])
            SDL_CloseIO(handles[i]);
    if (trace)
        fclose(trace);
    if (renderer)
        SDL_DestroyRenderer(renderer);
    if (window)
        SDL_DestroyWindow(window);
}
