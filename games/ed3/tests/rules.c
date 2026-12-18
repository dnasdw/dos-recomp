// Drive the CUE reader and the compiled CDDRV.COM conversion with the same TOC.
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdarg.h>
#include <SDL3/SDL.h>
#include "host.h"

static void fail(const char *format, ...) {
    va_list args;
    va_start(args, format);
    vfprintf(stderr, format, args);
    va_end(args);
    exit(1);
}

#define LOG(...) ((void)0)
#define CHECK(expr)                                                                                \
    do {                                                                                           \
        if (!(expr))                                                                               \
            fail("Failed at %d: %s\n", __LINE__, #expr);                                           \
    } while (0)
#include "files.h"
#include "cdrom.h"

static uint8_t ram[MEM_SIZE];
static CPU c;
enum { REQUEST = 0xd48, BUFFER = 0xde2 };

static int request(int command, int size) {
    c.ax = 0x1510;
    c.bx = REQUEST;
    c.cx = 3;
    mem_write8(&c, c.es, REQUEST, size);
    mem_write8(&c, c.es, REQUEST + 2, command);
    CHECK(cd_multiplex(&c));
    return mem_read16(&c, c.es, REQUEST + 3);
}

static int ioctl_read(int op, int value, int size) {
    mem_write16(&c, c.es, REQUEST + 14, BUFFER);
    mem_write16(&c, c.es, REQUEST + 16, c.es);
    mem_write16(&c, c.es, REQUEST + 18, size);
    mem_write16(&c, c.es, BUFFER, op | (value << 8));
    return request(3, 26);
}

static int play(unsigned first, unsigned count) {
    mem_write8(&c, c.es, REQUEST + 13, 0);
    mem_write32(&c, c.es, REQUEST + 14, first);
    mem_write32(&c, c.es, REQUEST + 18, count);
    return request(0x84, 22);
}

// Exercise compiled guest blocks with the same registers and synthetic
// memory as the original DOS routines in machine.py. Keep RAM below VGA.
static int machine(void) {
    unsigned module, stop;
    while (scanf("%x %x", &module, &stop) == 2) {
        CHECK(module < IMAGE_COUNT);
        cpu_init(&c);
        c.mem = ram;
        uint16_t *regs[] = {&c.cs, &c.ip, &c.ax, &c.bx, &c.cx, &c.dx, &c.si,
                            &c.di, &c.bp, &c.sp, &c.ds, &c.es, &c.ss, &c.flags};
        for (size_t i = 0; i < SDL_arraysize(regs); ++i)
            CHECK(scanf("%hx", regs[i]) == 1);
        for (unsigned i = 0x30000; i < 0x90000; ++i)
            ram[i] = (uint8_t)(i ^ (i >> 9) ^ (i >> 16));
        // The resident handler restores PUSHA, DS and ES before IRET.
        uint16_t frame = c.sp + (module == 3 ? 20 : 0);
        mem_write16(&c, c.ss, frame, 0xff00);
        mem_write16(&c, c.ss, frame + 2, c.cs);
        mem_write16(&c, c.ss, frame + 4, 0x202);
        for (unsigned steps = 0; c.ip != stop; ++steps) {
            CHECK(steps < 2048);
            images[module].step(&c);
        }
        for (size_t i = 0; i < SDL_arraysize(regs); ++i)
            printf("%x ", (unsigned)*regs[i]);
        printf("%x\n", SDL_crc32(0, ram + 0x30000, 0x60000));
    }
    return 0;
}

// Exercise the exact limit and a nonterminating chain in the same route buffer.
static void check_route(int cycle) {
    cpu_init(&c);
    c.mem = ram;
    c.cs = images[6].base;
    c.ip = 0x3397;
    c.ds = 0x3000;
    c.ss = 0x7000;
    c.sp = 0x8000;
    c.di = 0x400;
    c.bx = 0x1000;
    mem_write16(&c, c.ss, c.sp, 0xff00);
    mem_write8(&c, c.ds, c.di, 0x10);
    // Direction 1 selects delta 3. Stay on the same node for the cycle.
    mem_write16(&c, c.ds, 0xa84, cycle ? 0 : 2);
    for (int i = 0; i < 127; ++i)
        mem_write16(&c, c.ds, 0x1500 + i * 2, 0x101);
    mem_write16(&c, c.ds, 0x1500 + 127 * 2, 0);
    mem_write8(&c, c.ds, 0x7975, 0xab);
    for (int steps = 0; c.ip != 0xff00; ++steps) {
        CHECK(steps < 512);
        images[6].step(&c);
    }
    CHECK(mem_read8(&c, c.ds, 0x7975) == 0xab);
    CHECK(mem_read8(&c, c.ds, 0x430) == (cycle ? 127 : 0));
}

int main(int argc, char **argv) {
    if (argc == 2 && !strcmp(argv[1], "--machine"))
        return machine();
    check_route(0);
    check_route(1);
    SDL_IOStream *cue = game_file(GAME_ARCHIVE, "rb");
    CHECK(cue);
    cd_mount_cue(cue, GAME_ARCHIVE);
    SDL_CloseIO(cue);
    const Image *driver = &images[1];
    cpu_init(&c);
    c.mem = ram;
    c.es = c.ds = c.cs = driver->base;
    memcpy(ram + c.cs * 16, driver->data, driver->size);
    CHECK(ioctl_read(10, 0, 7) == 0x100);
    c.ip = 0x46b;
    for (int steps = 0; c.ip != 0x4c9; steps++) {
        CHECK(steps < 32);
        driver->step(&c);
    }
    printf("%u %u\n", mem_read16(&c, c.ds, 0x8be), mem_read32(&c, c.ds, 0xd36));
    CHECK(ioctl_read(11, 0, 7) & 0x8000);
    CHECK(ioctl_read(11, 68, 7) & 0x8000);
    CHECK(ioctl_read(10, 0, 6) & 0x8000);
    CHECK(play(0, 1) & 0x8000);
    CHECK(play(185, 0xffffffff) & 0x8000);
    for (unsigned n = 1; n <= cd_last; ++n) {
        CHECK(ioctl_read(11, n, 7) == 0x100);
        CHECK(mem_read8(&c, c.es, BUFFER + 6) == (n == 1 ? 0x40 : 0));
        printf("%u %u\n", n, mem_read32(&c, c.es, BUFFER + 2));
        if (n == 1)
            continue;
        unsigned start = cd_tracks[n].start;
        CHECK(play(start, cd_tracks[n].end - start) == 0x300);
        int peak = 0;
        for (int i = 0; i < 49716 * 2; ++i) {
            int l = 0, r = 0;
            cd_mix(49716, &l, &r);
            peak = SDL_max(peak, SDL_max(abs(l), abs(r)));
        }
        CHECK(peak > 0);
        CHECK(ioctl_read(1, 0, 6) == 0x300);
        CHECK(mem_read32(&c, c.es, BUFFER + 2) == start + 150);
        CHECK(request(0x85, 13) == 0x100);
        int l = 0, r = 0;
        cd_mix(49716, &l, &r);
        CHECK(!l && !r);
    }
    // Seek to the final sector of track two and cross the file boundary.
    CHECK(play(cd_tracks[3].start - 1, 2) == 0x300);
    for (int i = 0; i < 2 * CD_SAMPLES; ++i) {
        int l = 0, r = 0;
        cd_mix(CD_RATE, &l, &r);
    }
    CHECK(!cd_audio.decoder && cd_audio.track == 3);
    CHECK(ioctl_read(1, 0, 6) == 0x100);
    CHECK(mem_read32(&c, c.es, BUFFER + 2) == cd_tracks[3].start + 1);
    SDL_free(cd_image);
    return 0;
}
