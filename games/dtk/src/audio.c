#include "port.h"
#include "host.h"
#include "midi.h"
#include "opl.h"
#include <limits.h>
#include <stdlib.h>

static bool headless;
#define LOG(...) ((void)0)
#define memory (dos32_mem(0))
static void mix_samples(int *l, int *r);
#define DOS_PCM_MIX mix_samples
#include "sound.h"
#include "xmidi.h"
#include "miles.h"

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
    music.clock += 120;
    while (music.clock >= 70) {
        music.clock -= 70;
        sequence_tick();
        if (loop && !music.playing && song) {
            music.p = song;
            music.playing = true;
        }
    }
    remainder += 1000000;
    audio_advance(remainder / 70);
    remainder %= 70;
}

void end_audio(FILE *trace) {
    if (trace)
        fprintf(trace, "audio peak=%u pcm=%u midi=%u\n", peak, pcm_count, dos_midi_count());
    audio_close();
}
