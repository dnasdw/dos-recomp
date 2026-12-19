#include "port.h"
#include "host.h"
#include "midi.h"
#include "opl.h"
#include <limits.h>
#include <stdlib.h>

static bool headless;
#define LOG(...) do { if (getenv("EMPEROR_LOG")) fprintf(stderr, __VA_ARGS__); } while (0)
#define memory (dos32_mem(0))
#include "sound.h"

void port_out8(CPU *c, uint16_t p, uint8_t v) { sound_write(p, v); }
void port_out16(CPU *c, uint16_t p, uint16_t v) {
    sound_write(p, v);
    sound_write(p + 1, v >> 8);
}
uint8_t port_in8(CPU *c, uint16_t p) { return sound_read(p); }

void start_audio(bool replay) {
    headless = replay;
    rate = dos_opl_init(OPL_GAME);
    dos_midi_init(true);
    audio_open();
}

void mix_frame(void) {
    static unsigned remainder;
    remainder += 1000000;
    audio_advance(remainder / 70);
    remainder %= 70;
}

void end_audio(FILE *trace) {
    if (trace)
        fprintf(trace, "audio peak=%u pcm=%u\n", peak, pcm_count);
    audio_close();
}

// INT 66h, DIGPAK unsigned 8-bit mono samples in conventional memory.
int driver(dos32_regs *r) {
    unsigned fn = (uint16_t)r->eax;
    LOG("driver %x bx=%x cx=%x dx=%x si=%x di=%x\n", fn, r->ebx, r->ecx, r->edx, r->esi,
        r->edi);
    r->eax = 0;
    switch (fn) {
    case 0:
    case 0x301:
    case 0x701: // No MIDPAK driver installed.
    case 0x6a0:
        break;
    case 0x689:
        r->ebx = 0x154;
        break;
    case 0x68c:
        r->eax = !!dsp.remaining;
        break;
    case 0x68f:
        dsp.remaining = 0;
        break;
    case 0x688: {
        if (r->esi > 0xffff4)
            return 1;
        uint16_t params[6];
        memcpy(params, dos32_mem(r->esi), sizeof params);
        unsigned addr = params[1] * 16u + params[0];
        if (addr + params[2] > 0x100000 || !params[5])
            return 1;
        dsp.page = addr;
        dsp.addr = 0;
        dsp.remaining = params[2];
        dsp.time_constant = 256 - 1000000 / params[5];
        dsp.fraction = 0;
        r->eax = 1;
        break;
    }
    default:
        fail("Unknown driver call %x", fn);
    }
    return 1;
}
