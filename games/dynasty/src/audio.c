#include "port.h"
#include "audio.h"
#include "host.h"
#include "midi.h"
#include "opl.h"
#include "dos32/opl3.h"
#include "sb.h"
#include <stdlib.h>

// Use the DOS32 card's auto-init DMA and IRQ handling. Drive its generator
// on guest retraces so replays consume exactly the same samples as SDL.
static void (*render)(int16_t *, int, void *);
static void *context;
static int (*card_in)(uint32_t, uint8_t *);
static int (*card_out)(uint32_t, uint8_t);
static SDL_AudioStream *stream;
// The common audio port interface supplies the MPU and legacy DSP services.
// DOS32 drives the auto-initialized SB Pro DMA stream separately.
static bool headless;
#define LOG(...) ((void)0)
#define memory (dos32_mem(0))
#include "sound.h"

void port_out8(CPU *c, uint16_t port, uint8_t v) { sound_write(port, v); }
void port_out16(CPU *c, uint16_t port, uint16_t v) {
    sound_write(port, v);
    sound_write(port + 1, v >> 8);
}
uint8_t port_in8(CPU *c, uint16_t port) { return sound_read(port); }

static unsigned pcm, writes;

int opl3_init(void) { return dos_opl_init(OPL_GAME); }
void opl3_write(int reg, uint8_t value) {
    ++writes;
    dos_opl_write(OPL_GAME, reg, value);
}
void opl3_frame(int *l, int *r) { dos_opl_frame(OPL_GAME, l, r); }
int audio_rate(void) { return rate; }
int audio_play_gen(void (*gen)(int16_t *, int, void *), void *user, int volume) {
    render = gen;
    context = user;
    return 1;
}

static int output(uint32_t port, uint8_t value) {
    if (port == 0x3cd) // No bank switching on standard VGA.
        return 1;
    if (port != 0x330 && port != 0x331)
        return card_out(port, value);
    port_out8(NULL, port, value);
    return 1;
}

static int input(uint32_t port, uint8_t *value) {
    if (port == 0x3cd) {
        *value = 0xff;
        return 1;
    }
    if (port != 0x330 && port != 0x331)
        return card_in(port, value);
    *value = port_in8(NULL, port);
    return 1;
}

void start_audio(bool replay) {
    rate = 49716;
    dos_midi_init(true);
    sb_init(0x220, 7, 1);
    card_in = dos32_port_in;
    card_out = dos32_port_out;
    dos32_port_in = input;
    dos32_port_out = output;
    if (replay)
        return;
    SDL_AudioSpec fmt = {SDL_AUDIO_S16, 2, rate};
    if (SDL_InitSubSystem(SDL_INIT_AUDIO))
        stream = SDL_OpenAudioDeviceStream(SDL_AUDIO_DEVICE_DEFAULT_PLAYBACK, &fmt, NULL, NULL);
    if (!stream || !SDL_ResumeAudioStreamDevice(stream))
        SDL_Log("Audio unavailable: %s", SDL_GetError());
}

void mix_frame(void) {
    static unsigned remainder;
    int16_t samples[2 * 711];
    remainder += rate;
    int count = remainder / 70;
    remainder %= 70;
    render(samples, count, context);
    for (int i = 0; i < count * 2; i += 2) {
        int l = samples[i], r = samples[i + 1];
        pcm += l != 0 || r != 0;
        dos_midi_mix(&l, &r);
        samples[i] = SDL_clamp(l, -32768, 32767);
        samples[i + 1] = SDL_clamp(r, -32768, 32767);
        unsigned p = SDL_max(abs(samples[i]), abs(samples[i + 1]));
        peak = SDL_max(peak, p);
    }
    if (stream && SDL_GetAudioStreamQueued(stream) < 8 * (int)sizeof samples)
        SDL_PutAudioStreamData(stream, samples, count * 4);
}

void end_audio(FILE *trace) {
    if (trace)
        fprintf(trace, "audio peak=%u pcm=%u midi=%u opl=%u\n", peak, pcm,
                dos_midi_count(), writes);
    if (stream)
        SDL_DestroyAudioStream(stream);
}
