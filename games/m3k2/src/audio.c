#include "port.h"
#include "host.h"
#include "midi.h"
#include "opl.h"
#include <limits.h>
#include <stdlib.h>

static bool headless;
#define LOG(...) fprintf(stderr, __VA_ARGS__)
#define memory (dos32_mem(0))
static void mix_samples(int *l, int *r);
#define DOS_PCM_MIX mix_samples
#include "sound.h"
#include "xmidi.h"

void port_out8(CPU *c, uint16_t port, uint8_t value) { sound_write(port, value); }
void port_out16(CPU *c, uint16_t port, uint16_t value) {
    sound_write(port, value);
    sound_write(port + 1, value >> 8);
}
uint8_t port_in8(CPU *c, uint16_t port) { return sound_read(port); }

static const uint8_t *pcm;
static unsigned left, hz, phase, nonzero, songs;
static uint32_t status;

static void mix_samples(int *l, int *r) {
    if (!left)
        return;
    int sample = (*pcm - 128) * 128;
    *l += sample;
    *r += sample;
    nonzero += sample != 0;
    ++pcm_count;
    phase += hz;
    if (phase >= rate) {
        phase -= rate;
        ++pcm;
        if (!--left && status)
            *dos32_mem(status) = 0;
    }
}

static unsigned word(const uint8_t *p) { return p[0] | (unsigned)p[1] << 8; }

// DSND32 and GMIDI32 expose real-mode buffers to the DOS/4GW wrappers.
int driver(dos32_regs *r) {
    unsigned op = r->eax & 65535, result = 0;
    if (getenv("M3K2_LOG") && op != 0x70c && op != 0x695)
        fprintf(stderr, "drv %x %x %x %x %x %x\n", op, r->ebx, r->ecx, r->edx, r->esi, r->edi);
    switch (op) {
    case 0x301:
        // Use the resident driver allocation for its two shared status words.
        if (!status && r->ecx == 0x200) {
            status = ((r->ebx & 65535) + 16) * 16;
            memset(dos32_mem(status), 0, 4);
        }
        break;
    case 0x699:
        r->edx = status >> 4;
        r->ebx = 2;
        break;
    case 0x688:
    case 0x695: {
        if (r->esi > 0x5000000 - 12)
            fail("Invalid sample header");
        const uint8_t *p = dos32_mem(r->esi);
        unsigned addr = word(p + 2) * 16 + word(p);
        pcm = dos32_mem(addr);
        left = word(p + 4);
        hz = word(p + 10);
        if (left && (!hz || hz > rate))
            fail("Invalid sample rate %u", hz);
        if (status)
            *dos32_mem(status) = left != 0;
        break;
    }
    case 0x68f:
        left = 0;
        if (status)
            *dos32_mem(status) = 0;
        break;
    case 0x689:
        result = left != 0;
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
    case 0x70f:
        music.volume = SDL_min(r->ebx & 65535, 100u);
        break;
    case 0x70c:
        result = music.playing;
        break;
    }
    r->eax = result;
    return 1;
}

void start_audio(bool replay) {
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
        fprintf(trace, "audio peak=%u pcm=%u midi=%u songs=%u nonzero=%u\n",
                peak, pcm_count, dos_midi_count(), songs, nonzero);
    audio_close();
}
