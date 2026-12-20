#include <SDL3/SDL.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>
#include "host.h"
#include "opl.h"
#include "midi.h"
#include "platform/font8x8.h"

static CPU cpu;
static uint8_t memory[MEM_SIZE];
static int module, quit, headless;
#ifdef DOS_COVERAGE
static int replay_entry;
#endif
static uint16_t psp, heap;
static SDL_Window *window;
static FILE *trace;
static SDL_IOStream *handles[64];
static bool writable[64];
#ifndef MOUSE_SCALE_Y
#define MOUSE_SCALE_Y MOUSE_SCALE
#endif
static int mx = SCREEN_WIDTH / 2 * MOUSE_SCALE, my = SCREEN_HEIGHT / 2 * MOUSE_SCALE_Y;
static int buttons, mouse_mask, mouse_cs, mouse_ip, events;
static int mouse_dx, mouse_dy;
static struct {
    uint16_t count, x, y;
} mouse_changes[2][2];
#ifdef DOS_MOUSE_CURSOR
static bool mouse_visible;
static int mouse_left, mouse_top, mouse_right = SCREEN_WIDTH - 1, mouse_bottom = SCREEN_HEIGHT - 1;
#endif
static unsigned char keys[256], keycode;
static unsigned first, last;
static int pit_low = -1, period = 65536;
static unsigned long long elapsed;
static double pit;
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
        SDL_ShowSimpleMessageBox(SDL_MESSAGEBOX_ERROR, GAME_TITLE, msg, window);
    SDL_Log("%s", msg);
    exit(1);
}
void missing(CPU *c) {
    fail("Module %d: unmapped address %04x:%04x (SS:SP %04x:%04x, DS %04x AX %04x BX %04x)", module,
         c->cs, c->ip, c->ss, c->sp, c->ds, c->ax, c->bx);
}
void recomp_div0(const char *op) { fail("Module %d: %s at %04x:%04x", module, op, cpu.cs, cpu.ip); }

#ifdef DOS_REUSE_MEMORY
static unsigned block_count;
#endif
static void load(int id);
static void position_mouse(int x, int y);
static void reset_mouse_anchor(void);
static SDL_IOStream *game_file(const char *path, const char *mode);
#ifdef DOS_CDROM
#include "cdrom.h"
#endif
#include "port.h"
#ifdef DOS_PIC_MASK
static uint8_t pic_mask;
#endif
#ifdef DOS_IRQ0_EOI
static bool timer_active;
#endif

static void step(CPU *c) {
    if (trace)
        history[cursor++ & 31] = (unsigned)c->cs << 16 | c->ip;
    if (c->cs == 0xf000) {
#ifdef DOS_BIOS_SERVICE
        if (bios_service(c))
            return;
#endif
#ifdef DOS_MOUSE_CHAIN
        if (c->ip == 0x33)
            interrupt(c, 0x33);
#endif
#ifdef DOS_IRQ0_EOI
        if (c->ip == 8)
            timer_active = false;
#endif
        // A resident timer can chain to BIOS IRQ0, which invokes INT 1Ch.
        if (c->ip == 8 && mem_read16(c, 0, 4 * 0x1c + 2) != 0xf000) {
            // IRQ0 saves DS and AX around INT 1Ch. Some handlers rely on
            // the BIOS restoring DS after using it as their data segment.
            push16(c, c->ds);
            push16(c, c->ax);
            cpu_interrupt16(c, 0x1c, 0x108);
            return;
        }
        c->ip = pop16(c);
        c->cs = pop16(c);
        c->flags = pop16(c);
    } else {
        int id = code_module(c);
        if (!quit)
            images[id].step(c);
    }

    // Complete the BIOS tail in the same step as the INT 1Ch return.
    // Charging an extra block here changes timing even for handlers that
    // preserve all registers and chain to the original BIOS IRET.
    if (c->cs == 0xf000 && c->ip == 0x108) {
        c->ax = pop16(c);
        c->ds = pop16(c);
        c->ip = pop16(c);
        c->cs = pop16(c);
        c->flags = pop16(c);
    }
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
        // A resident driver can precede the current DOS child.
        if (cs < images[0].base || cs >= 0xa000) {
#ifdef DOS_BIOS_TIMER
            // The sound driver can restore IRQ0 while a guest INT 1Ch is still active.
            if (irq == 8 && cs == 0xf000 && mem_read16(&cpu, 0, 4 * 0x1c + 2) != 0xf000)
                cpu_interrupt16(&cpu, 8, cpu.ip);
#endif
            return;
        }
#ifdef DOS_IRQ0_EOI
        if (irq == 8) {
            if (timer_active)
                return;
            timer_active = true;
        }
#endif
        cpu_interrupt16(&cpu, irq, cpu.ip);
        return;
    } else {
        cpu.cs = mouse_cs;
        cpu.ip = mouse_ip;
        cpu.ax = events & mouse_mask;
        cpu.bx = buttons;
        cpu.cx = mx;
        cpu.dx = my;
        cpu.si = mouse_dx;
        cpu.di = mouse_dy;
        mouse_dx = mouse_dy = 0;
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
    if (id < 0 || id >= IMAGE_COUNT || !images[id].step)
        fail("Unexpected overlay %d", id);
    const Image *im = &images[id];
    LOG("%llu load %d\n", elapsed, id);
    module = id;
    memcpy(memory + im->base * 16, im->data, im->size);
    cpu.cs = im->base;
    cpu.ip = 0;
    cpu.ss = im->ss;
    cpu.sp = im->sp;
    start_image(id);
    cpu.flags = 0x202;
    mem_write16(&cpu, psp, 2, 0xa000);
}

#include "files.h"

static void dos_error(CPU *c, int code) {
    c->flags |= FLAG_CF;
    c->ax = code;
}
#ifdef DOS_REUSE_MEMORY
// A child starts a new arena when it shrinks its PSP block. Track live blocks
// in segment order so adjacent holes coalesce without relocating any pointers.
static struct {
    unsigned start, end;
} blocks[128];

static void allocate_block(CPU *c) {
    unsigned start = heap, largest = 0;
    for (unsigned i = 0; i <= block_count; ++i) {
        // Reserve one paragraph for the following block's DOS header.
        unsigned end = i == block_count ? 0xa000 : blocks[i].start - 1;
        unsigned available = end > start ? end - start : 0;
        if (available >= c->bx && block_count < SDL_arraysize(blocks)) {
            memmove(blocks + i + 1, blocks + i, (block_count - i) * sizeof blocks[0]);
            blocks[i].start = c->ax = start;
            blocks[i].end = start + c->bx;
            ++block_count;
            return;
        }
        largest = SDL_max(largest, available);
        if (i < block_count)
            start = blocks[i].end + 1;
    }
    c->bx = largest;
    dos_error(c, 8);
}
#endif

static void dos(CPU *c) {
    unsigned addr = seg_off(c->ds, c->dx);
    char *path = (char *)memory + addr;
    SDL_IOStream *f = c->bx < 64 ? handles[c->bx] : NULL;
    c->flags &= ~FLAG_CF;
#ifdef DOS_CDROM
    if (cd_dos(c))
        return;
#endif
    switch (c->ah) {
    case 0x09:
        break; // DOS text emitted before graphics mode
    case 0x0d:
        for (int i = 5; i < 64; ++i)
            if (handles[i] && writable[i])
                SDL_FlushIO(handles[i]);
        break;
    case 0x19:
        c->al = 2; // C:
        break;
    case 0x2c: {
        // Use a deterministic clock for replay. Interactive games sample DOS
        // time for randomness.
        unsigned ticks = elapsed / 10000;
        SDL_Time now;
        if (!headless && SDL_GetCurrentTime(&now))
            ticks = (now / 10000000) % 8640000;
        c->dl = ticks % 100;
        c->dh = ticks / 100 % 60;
        c->cl = ticks / 6000 % 60;
        c->ch = ticks / 360000 % 24;
        break;
    }
    case 0x25:
        LOG("vector %02x=%04x:%04x\n", c->al, c->ds, c->dx);
        mem_write16(c, 0, c->al * 4, c->dx);
        mem_write16(c, 0, c->al * 4 + 2, c->ds);
        break;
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
        if (strnlen(path, SDL_min(64, MEM_SIZE - addr)) >= SDL_min(64, MEM_SIZE - addr))
            return dos_error(c, 5);
        char name[64];
        SDL_strlcpy(name, path, sizeof name);
        path = name;
#ifdef DOS_EMS_DEVICE
        if (c->ax == 0x3d00 && !SDL_strcasecmp(path, "EMMXXXX0")) {
            handles[h] = SDL_IOFromConstMem("", 1);
            if (!handles[h])
                return dos_error(c, 4);
            writable[h] = false;
            c->ax = h;
            break;
        }
#endif
#ifdef DOS_CDROM
        unsigned drive = cd_path(&path);
        if (drive == 3) {
            if (c->ah != 0x3d || (c->al & 3) || strstr(path, ".."))
                return dos_error(c, 5);
            handles[h] = cd_open(path);
            LOG("cd %s %s\n", path, handles[h] ? "" : "failed");
            if (!handles[h])
                return dos_error(c, 2);
            writable[h] = false;
            c->ax = h;
            break;
        }
        if (drive != 2)
            return dos_error(c, 15);
#endif
#ifdef DOS_LOCAL_PATH
        DOS_LOCAL_PATH(path);
#endif
        if (strstr(path, "..") || !allow_path(path) || !*path)
            return dos_error(c, 5);
        const char *mode = c->ah == 0x3c ? "wb+" : (c->al & 3) ? "rb+" : "rb";
        // Some DOS libraries request read/write access even for game assets.
#ifdef DOS_READONLY_ASSETS
        if (c->ah == 0x3d && !save_file(path))
            mode = "rb";
#endif
        writable[h] = strchr(mode, '+') != NULL;
        if (writable[h] && !save_file(path))
            return dos_error(c, 5);
        handles[h] = game_file(path, mode);
#ifdef DOS_OPEN_TIME
        if (handles[h] && save_file(path))
            DOS_OPEN_TIME(h, path);
#endif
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
        if (c->ah == 0x40 && (c->bx == 1 || c->bx == 2) && addr + c->cx <= MEM_SIZE) {
            LOG("console %.*s\n", c->cx, path);
            c->ax = c->cx;
            break;
        }
        if (!f || addr + c->cx > MEM_SIZE)
            return dos_error(c, 6);
        if (c->ah == 0x40 && !writable[c->bx])
            return dos_error(c, 5);
        bool reading = c->ah == 0x3f;
        c->ax = reading ? SDL_ReadIO(f, path, c->cx) : SDL_WriteIO(f, path, c->cx);
#ifdef DOS_VGA_READ
        // A DOS read directly into the VGA aperture goes through the selected planes.
        if (reading && addr < 0xb0000 && addr + c->ax > 0xa0000)
            for (unsigned i = 0; i < c->ax; ++i)
                recomp_mem_write8(c, addr + i, memory[addr + i]);
#endif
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
#ifdef DOS_REUSE_MEMORY
        allocate_block(c);
#else
        if (heap > 0xa000)
            heap = 0xa000;
        if (c->bx > 0xa000 - heap) {
            c->bx = 0xa000 - heap;
            dos_error(c, 8);
        } else {
            c->ax = heap;
            heap += c->bx + 1;
        }
#endif
        LOG("alloc %04x -> %04x\n", c->bx, c->ax);
        break;
    case 0x49:
#ifdef DOS_REUSE_MEMORY
        for (unsigned i = 0; i < block_count; ++i)
            if (blocks[i].start == c->es) {
                --block_count;
                memmove(blocks + i, blocks + i + 1, (block_count - i) * sizeof blocks[0]);
                break;
            }
#endif
        break;
    case 0x4a:
        // A resize beyond conventional memory queries the maximum block size.
        if (c->es + c->bx > 0xa000) {
            c->bx = c->es < 0xa000 ? 0xa000 - c->es : 0;
            return dos_error(c, 8);
        }
#ifdef DOS_REUSE_MEMORY
        // Resizing an allocation must preserve its neighbours. Only a new
        // process shrinking its initial PSP block starts a fresh arena.
        if (c->es != psp) {
            for (unsigned i = 0; i < block_count; ++i) {
                if (blocks[i].start != c->es)
                    continue;
                unsigned limit = i + 1 == block_count ? 0xa000 : blocks[i + 1].start - 1;
                if (c->es + c->bx > limit) {
                    c->bx = limit - c->es;
                    return dos_error(c, 8);
                }
                blocks[i].end = c->es + c->bx;
                mem_write16(c, c->es - 1, 3, c->bx);
                return;
            }
            return dos_error(c, 9);
        }
        block_count = 0;
#endif
        heap = c->es + c->bx + 1;
        mem_write16(c, c->es - 1, 1, c->es);
        mem_write16(c, c->es - 1, 3, c->bx);
        break;
    case 0x4b:
        if (strnlen(path, MEM_SIZE - addr) == MEM_SIZE - addr)
            return dos_error(c, 5);
        execute(c, path);
        break;
    case 0x4c:
        terminate(c);
        break;
    case 0x50:
        psp = c->bx;
        break;
    case 0x62:
    case 0x51:
        c->bx = psp;
        break;
    default:
        if (!game_dos(c))
            fail("Unimplemented DOS %04x at %04x:%04x", c->ax, c->cs, c->ip);
    }
}

#include "sound.h"
#if defined(DOS_PRELUDE_IMAGE) || defined(DOS_PRELUDE)
static bool prelude = true;
static unsigned prelude_time;
#endif
#include "video.h"
void interrupt(CPU *c, unsigned n) {
#ifdef DOS_INTERRUPT_HOOK
    if (interrupt_hook(c, n))
        return;
#endif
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
#ifdef DOS_MOUSE_CHAIN
        // The resident handler forwards calls to the original driver via
        // PUSHF / CALL FAR or a tail jump to the saved BIOS vector.
        if (c->cs != 0xf000 && mem_read16(c, 0, 0xce) != 0xf000) {
            cpu_interrupt16(c, n, c->ip);
            break;
        }
#endif
        switch (c->ax) {
        case 0:
            c->ax = 0xffff;
            c->bx = 2;
            mouse_mask = 0;
            mouse_dx = mouse_dy = 0;
            reset_mouse_anchor();
            memset(mouse_changes, 0, sizeof mouse_changes);
#ifdef DOS_MOUSE_CURSOR
            mouse_visible = false;
            mouse_left = mouse_top = 0;
            mouse_right = SCREEN_WIDTH * MOUSE_SCALE - 1;
            mouse_bottom = SCREEN_HEIGHT * MOUSE_SCALE_Y - 1;
            break;
        case 1:
        case 2:
            mouse_visible = c->ax == 1;
            break;
        case 7:
            mouse_left = c->cx;
            mouse_right = c->dx;
            break;
        case 8:
            mouse_top = c->cx;
            mouse_bottom = c->dx;
#endif
            break;
        case 3:
            c->cx = mx;
            c->dx = my;
            c->bx = buttons;
            break;
        case 4:
            position_mouse(c->cx, c->dx);
            break;
        case 5:
        case 6: {
            unsigned edge = c->ax - 5, button = c->bx & 1;
            c->ax = buttons;
            c->bx = mouse_changes[edge][button].count;
            c->cx = mouse_changes[edge][button].x;
            c->dx = mouse_changes[edge][button].y;
            mouse_changes[edge][button].count = 0;
            break;
        }
        case 12:
            mouse_mask = c->cx;
            mouse_cs = c->es;
            mouse_ip = c->dx;
            LOG("mouse %x %04x:%04x\n", mouse_mask, mouse_cs, mouse_ip);
            break;
        }
        break;
    default:
#ifdef DOS_CDROM
        if (n == 0x2f && cd_multiplex(c))
            break;
#endif
        if (!game_interrupt(c, n))
            fail("Unimplemented INT %02x (%04x) at %04x:%04x", n, c->ax, c->cs, c->ip);
    }
}

static void tick(unsigned us) {
    audio_advance(us);
    elapsed += us;
    pit += us * 1.193182;
    if (!(cpu.flags & FLAG_IF))
        return;
    if (pit >= period) {
        pit -= period;
#ifdef DOS_PIC_MASK
        if (!(pic_mask & 1))
            callback(8);
#else
        callback(8);
#endif
    }
    // The original DSP driver installs the configured IRQ directly in the IVT.
    if (dsp.irq && (cpu.flags & FLAG_IF)) {
        dsp.irq = 0;
#ifdef DOS_DSP_IRQ
        callback(DOS_DSP_IRQ);
#else
        for (int n = 10; n < 16; n++)
            if ((mem_read16(&cpu, 0, n * 4 + 2) > images[module].base &&
                 mem_read16(&cpu, 0, n * 4 + 2) < 0xa000)) {
                callback(n);
                break;
            }
#endif
    }
    if ((cpu.flags & FLAG_IF) && first != last) {
        keycode = keys[first++ & 255];
#ifdef BIOS_KEYBOARD
        bios_key(keycode);
#else
        callback(9);
#endif
    }
    if ((cpu.flags & FLAG_IF) && (events & mouse_mask))
        callback(0);
}

#ifndef DOS_TICKS_PER_MS
#define DOS_TICKS_PER_MS 1
#endif
#if (1000 % DOS_TICKS_PER_MS) || (BLOCKS_PER_MS % DOS_TICKS_PER_MS)
#error "DOS_TICKS_PER_MS must divide 1000 and BLOCKS_PER_MS"
#endif

static void guest_ms(void) {
    // Bound guest work between IRQ polls, including the driver's busy waits.
    for (int poll = 0; poll < DOS_TICKS_PER_MS; ++poll) {
        for (int j = 0; j < BLOCKS_PER_MS / DOS_TICKS_PER_MS && !quit; j++)
            step(&cpu);
#if defined(BIOS_KEYBOARD) || DOS_TICKS_PER_MS > 1
        // Avoid phase-locking the polling interval to a short CLI/STI loop.
        for (int j = 0; j < 32 && !quit && !(cpu.flags & FLAG_IF); j++)
            step(&cpu);
#endif
#ifdef DOS_PRELUDE_IMAGE
        // A keyboard scan can run with interrupts masked across an entire
        // polling interval. Allow it to finish before delivering a key.
        if (module == DOS_PRELUDE_IMAGE && first != last)
            for (int j = 0; j < 1024 && !quit && !(cpu.flags & FLAG_IF); ++j)
                step(&cpu);
#endif
        tick(1000 / DOS_TICKS_PER_MS);
    }
}
#ifndef FIRST_IMAGE
#define FIRST_IMAGE 0
#endif

static void init_machine(void) {
    cpu_init(&cpu);
    cpu.mem = memory;
    for (int n = 0; n < 256; n++) {
        mem_write16(&cpu, 0, 4 * n, n);
        mem_write16(&cpu, 0, 4 * n + 2, 0xf000);
    }
    memcpy(memory + 0xffa6e, font8x8_cp437, 128 * 8);
}

static void start_game(void) {
    init_machine();
    load(FIRST_IMAGE);
}

#if defined(DOS_PRELUDE_IMAGE) || defined(DOS_PRELUDE)
#ifdef DOS_PRELUDE
#include DOS_PRELUDE
#endif

static void run_ms(void) {
    if (!prelude) {
        guest_ms();
        return;
    }
    prelude_time++;
#ifdef DOS_PRELUDE_IMAGE
    mem_write32(&cpu, 0x40, 0x6c, elapsed / 54925);
    guest_ms();
    if (!quit)
        return;
    quit = 0;
    memset(memory, 0, sizeof memory);
    elapsed = 0;
    pit = 0;
    LOG("prelude PCM %u peak %u\n", pcm_count, peak);
    pcm_count = peak = 0;
    memset(&dsp, 0, sizeof dsp);
    memset(&dma, 0, sizeof dma);
    dma.masked = true;
#ifdef DOS_REUSE_MEMORY
    block_count = 0;
#endif
    pit_low = -1;
    period = 65536;
    heap = 0;
#else
    if (!prelude_ms())
        return;
#endif
    LOG("prelude %u ms\n", prelude_time);
    first = last = events = 0;
    prelude = false;
    start_game();
}
#else
#define run_ms guest_ms
#endif
#include "window.h"

static void replay(void) {
    FILE *in = fopen("replay.txt", "r");
    if (!in)
        fail("Missing replay.txt");
    int when, x, y, arg, ms = 0;
    char op;
    while (!quit && fscanf(in, "%d %c %d %d %d", &when, &op, &x, &y, &arg) == 5) {
#if defined(DOS_PRELUDE_IMAGE) || defined(DOS_PRELUDE)
        // p captures a pre-game frame. Ordinary timestamps start at the
        // subsequent game launch, including on uninterrupted cold boots.
        if (op == 'p' || op == 'K') {
            while (prelude && prelude_time < (unsigned)when)
                run_ms();
            if (!prelude)
                fail("Prelude ended before frame %d", arg);
            if (op == 'K') {
                queue_key(arg);
                continue;
            }
            when = 0;
            op = 'f';
        } else {
            while (prelude) {
                if (prelude_time > 180000)
                    fail("Prelude did not return");
                run_ms();
            }
        }
#endif
        while (ms < when && !quit) {
            run_ms();
            ms++;
        }
#ifdef DOS_COVERAGE
        if (op == 'e' && when == 0 && ms == 0) {
            replay_entry = arg;
            continue;
        }
#endif
        if (op == 'k')
            queue_key(arg);
        else if (op == 'm')
            mouse_input(x, y, arg);
        else if (op == 'f') {
            char name[48];
            sprintf(name, "frame%d.raw", arg);
            int width, height;
            const void *frame = render(&width, &height);
            FILE *out = fopen(name, "wb");
            if (!out)
                fail("Cannot write frame");
            fwrite(frame, sizeof(uint32_t), width * height, out);
            fclose(out);
            LOG("frame %d module %d %04x:%04x\n", arg, module, cpu.cs, cpu.ip);
        }
    }
    fclose(in);
#ifdef DOS_COVERAGE
    FILE *hits = fopen("blocks.bin", "wb");
    if (!hits || fwrite(dos_hits, 1, dos_hit_count, hits) != dos_hit_count || fclose(hits))
        fail("Cannot write replay coverage");
#endif
    LOG("OPL %u PCM %u peak %u\n", opl_count, pcm_count, peak);
    if (dos_midi_count())
        LOG("MIDI %u\n", dos_midi_count());
}

static int parse_scale_value(const char *value) {
    char *end;
    long scale = strtol(value, &end, 10);
    if (!SDL_isdigit(*value) || *end || scale < 1 ||
        scale > INT_MAX / SDL_max(SCREEN_WIDTH, SCREEN_HEIGHT))
        fail("Use --scale N with a positive integer, for example --scale 2.");
    return (int)scale;
}

static const char *option_value(int argc, char **argv, int *i, const char *name) {
    const char *arg = argv[*i];
    size_t n = strlen(name);
    if (strncmp(arg, name, n))
        return NULL;
    if (arg[n] == '=' && arg[n + 1])
        return arg + n + 1;
    if (!arg[n] && *i + 1 < argc && *argv[*i + 1] && strncmp(argv[*i + 1], "--", 2))
        return argv[++*i];
    fail("Expected a value for %s.", name);
    return NULL;
}

SDL_AppResult SDL_AppInit(void **state, int argc, char **argv) {
    extern const char notices[];
    if (argc == 2 && !strcmp(argv[1], "--licenses")) {
#ifdef _WIN32
        SDL_ShowSimpleMessageBox(SDL_MESSAGEBOX_INFORMATION, GAME_TITLE, notices, NULL);
#else
        puts(notices);
#endif
        return SDL_APP_SUCCESS;
    }
    int scale = 0;
    for (int i = 1; i < argc; ++i)
        if (!strcmp(argv[i], "--replay"))
            headless = 1;
#ifdef DOS_REQUIRE_MPU
    bool midi_enabled = true;
#else
    bool midi_enabled = !headless;
#endif
    for (int i = 1; i < argc; ++i) {
        const char *value;
        if ((value = option_value(argc, argv, &i, "--scale")))
            scale = parse_scale_value(value);
        else if (!strcmp(argv[i], "--no-midi"))
            midi_enabled = false;
        else if (!strcmp(argv[i], "--midi"))
            midi_enabled = true;
    }
    if (!headless) {
        SDL_SetHint(SDL_HINT_TOUCH_MOUSE_EVENTS, "0");
        SDL_SetHint(SDL_HINT_ANDROID_TRAP_BACK_BUTTON, "1");
        if (!SDL_Init(SDL_INIT_VIDEO))
            fail("Video initialization failed: %s", SDL_GetError());
    }
    rate = dos_opl_init(OPL_GAME);
    dos_midi_init(midi_enabled);
    open_directory();
    if (headless) {
        trace = fopen("trace.txt", "w");
        if (!trace)
            return SDL_APP_FAILURE;
        setvbuf(trace, NULL, _IONBF, 0);
    }
    SDL_IOStream *archive = game_file(GAME_ARCHIVE, "rb");
    if (!archive)
        fail("Cannot open %s. Check the original %s files.", GAME_ARCHIVE, GAME_ID);
#ifdef DOS_CD_AUDIO
    cd_mount_cue(archive, GAME_ARCHIVE);
#elif defined(DOS_CDROM)
    if (!cd_mount(archive))
        fail("Cannot read ISO 9660 volume in %s", GAME_ARCHIVE);
#endif
    SDL_CloseIO(archive);
    audio_open();
#ifdef DOS_PRELUDE_IMAGE
    init_machine();
    load(DOS_PRELUDE_IMAGE);
#elif !defined(DOS_PRELUDE)
    start_game();
#endif
    if (headless) {
        replay();
        return SDL_APP_SUCCESS;
    }
    open_window(scale);
    return SDL_APP_CONTINUE;
}

void SDL_AppQuit(void *state, SDL_AppResult result) {
    audio_close();
#ifdef DOS_PORT_CLOSE
    DOS_PORT_CLOSE();
#endif
#ifdef DOS_CD_AUDIO
    cd_stop();
#endif
    for (int i = 5; i < 64; ++i)
        if (handles[i])
            SDL_CloseIO(handles[i]);
#ifdef DOS_CDROM
    SDL_free(cd_image);
#endif
    if (trace)
        fclose(trace);
    dos_close_window();
}
