#include "port.h"
#include "host.h"
#include "midi.h"
#include "opl.h"
#include <limits.h>
#include <stdlib.h>

static bool headless;
#define LOG(...) do { if (getenv("TSC_LOG")) fprintf(stderr, __VA_ARGS__); } while (0)
#define memory (dos32_mem(0))
#include "sound.h"
#include "xmidi.h"

void port_out8(CPU *c, uint16_t port, uint8_t value) { sound_write(port, value); }
void port_out16(CPU *c, uint16_t port, uint16_t value) {
    sound_write(port, value);
    sound_write(port + 1, value >> 8);
}
uint8_t port_in8(CPU *c, uint16_t port) { return sound_read(port); }

static int sb_read(uint32_t port, uint8_t *v) {
    if (port != 3 && (port < 0x220 || port > 0x22f))
        return 0;
    *v = sound_read(port);
    return 1;
}

static int sb_write(uint32_t port, uint8_t v) {
    if (port != 2 && port != 3 && (port < 0x0a || port > 0x0f) && port != 0x83 &&
        (port < 0x220 || port > 0x22f))
        return 0;
    sound_write(port, v);
    return 1;
}

static void sb_poll(void) {
    if (dsp.irq && dos32_irq(7))
        dsp.irq = 0;
}

// The compiled game loads MUSDRV.386 and passes its XMIDI buffer to INT 66h.
static unsigned songs;

int driver(dos32_regs *r) {
    unsigned op = r->eax & 65535, result = 0;
    if (getenv("TSC_LOG") && op != 0x70c && op != 0x70e)
        fprintf(stderr, "drv %x %x %x %x %x %x\n", op, r->ebx, r->ecx, r->edx, r->esi, r->edi);
    switch (op) {
    case 0: // Probe
    case 0x301: // Resident driver installation and shutdown
    case 0x710:
    case 0x702:
        break;
    case 0x704: {
        unsigned addr = (r->ecx & 65535) * 16 + (r->ebx & 65535);
        unsigned size = (r->edi << 16) | (r->esi & 65535);
        if (addr >= 0x100000 || size > 0x100000 - addr)
            fail("Invalid XMIDI buffer");
        sequence(dos32_mem(addr), size);
        break;
    }
    case 0x703:
        music.playing = music.p && music.p < music.end;
        songs += music.playing;
        break;
    case 0x705:
        stop_music();
        break;
    case 0x70e:
        result = music.volume;
        break;
    case 0x70f:
        music.volume = SDL_min(r->ebx & 65535, 100u);
        break;
    case 0x70c:
        result = music.playing;
        break;
    default:
        fail("MAIN.EXE: unhandled INT 66h AX=%04x", op);
    }
    r->eax = result;
    return 1;
}

void start_audio(bool replay) {
    dos32_port_in = sb_read;
    dos32_port_out = sb_write;
    dos32_on_poll = sb_poll;
    headless = replay;
    rate = dos_opl_init(OPL_GAME);
    dos_midi_init(true);
    music.volume = 100;
    audio_open();
}

void mix_frame(void) {
    static unsigned remainder;
    music.clock += 120;
    while (music.clock >= 70) {
        music.clock -= 70;
        sequence_tick();
    }
    remainder += 1000000;
    audio_advance(remainder / 70);
    remainder %= 70;
}

void end_audio(FILE *trace) {
    if (trace)
        fprintf(trace, "audio peak=%u pcm=%u midi=%u songs=%u\n",
                peak, pcm_count, dos_midi_count(), songs);
    audio_close();
}
