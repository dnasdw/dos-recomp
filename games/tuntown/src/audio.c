#include "port.h"
#include "host.h"
#include "midi.h"
#include "opl.h"
#include <limits.h>
#include <stdlib.h>

static bool headless;
static unsigned pending, frequency, phase;
static uint32_t callback;
static bool running;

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

static uint32_t word32(const uint8_t *p) {
    uint32_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static struct Sample {
    const uint8_t *data;
    unsigned plays, length, position, fraction, hz, stride, volume;
    bool stereo, wide, playing;
} voices[8];
static const uint8_t *song;
static unsigned sequence_plays, master_volume = 127, sequence_volume = 127;

static void update_volume(void) {
    music.volume = master_volume * sequence_volume * 100 / (127 * 127);
}

static int sample(const uint8_t *p, bool wide) {
    return wide ? (int16_t)(p[0] | p[1] << 8) : ((int)p[0] - 128) * 256;
}

static void mix_samples(int *l, int *r) {
    for (unsigned i = 0; i < SDL_arraysize(voices); ++i) {
        struct Sample *s = voices + i;
        if (!s->playing)
            continue;
        const uint8_t *p = s->data + s->position;
        int left = sample(p, s->wide);
        int right = s->stereo ? sample(p + s->stride / 2, s->wide) : left;
        *l += left * (int)s->volume / 254;
        *r += right * (int)s->volume / 254;
        ++pcm_count;
        s->fraction += s->hz;
        while (s->fraction >= rate) {
            s->fraction -= rate;
            s->position += s->stride;
            if (s->position > s->length - s->stride) {
                if (s->plays == 1) {
                    s->playing = false;
                    break;
                }
                if (s->plays)
                    --s->plays;
                s->position = 0;
            }
        }
    }
}

static bool set_wave(struct Sample *s, uint32_t addr) {
    if (!addr || addr > 0x5000000 - 44)
        return false;
    const uint8_t *p = dos32_mem(addr);
    if (memcmp(p, "RIFF", 4) || memcmp(p + 8, "WAVEfmt ", 8) ||
        word32(p + 16) != 16 || p[20] != 1 || (p[22] != 1 && p[22] != 2) ||
        (p[34] != 8 && p[34] != 16))
        return false;
    // Two PCM files in WAV.LSK include a four-byte fact chunk.
    unsigned offset = 36;
    if (!memcmp(p + offset, "fact", 4) && word32(p + 40) == 4)
        offset += 12;
    if (addr > 0x5000000 - offset - 8 || memcmp(p + offset, "data", 4))
        return false;
    unsigned length = word32(p + offset + 4), hz = word32(p + 24);
    offset += 8;
    unsigned stride = p[22] * (p[34] / 8);
    if (length < stride || length > 0x5000000 - addr - offset || !hz || hz > 44100)
        return false;
    s->data = p + offset;
    s->plays = 1;
    s->length = length;
    s->hz = hz;
    s->stride = stride;
    s->stereo = p[22] == 2;
    s->wide = p[34] == 16;
    return true;
}

// Only service cdecl Miles calls made by the game's own wrappers.
bool miles(uint32_t pc, uint32_t *result, uint32_t sp) {
    uint32_t args[3];
    memcpy(args, dos32_mem(sp), sizeof args);
    if (args[0] < 0x400559 || args[0] >= 0x400c5f)
        return false;
    unsigned handle = args[1], value = args[2];
    struct Sample *s = handle && handle <= SDL_arraysize(voices) ? &voices[handle - 1] : NULL;
    uint32_t rc = 0;
    switch (pc) {
    case 0x406d2f: // Startup
    case 0x406f3e: // Driver preferences
        break;
    case 0x406eab:
    case 0x407d54:
        running = false;
        pending = 0;
        break;
    case 0x407798:
        callback = handle;
        rc = 1;
        break;
    case 0x4079ec:
        frequency = value;
        break;
    case 0x407bb6:
        running = true;
        break;
    case 0x408068:
    case 0x409ba4:
        rc = pc == 0x408068 ? 1 : 2;
        memcpy(dos32_mem(handle), &rc, sizeof rc);
        rc = 0;
        break;
    case 0x408398:
        for (unsigned i = 0; i < SDL_arraysize(voices); ++i) {
            if (!voices[i].data && set_wave(voices + i, value)) {
                voices[i].volume = 127;
                rc = i + 1;
                break;
            }
        }
        break;
    case 0x408497:
        if (s)
            *s = (struct Sample){0};
        break;
    case 0x40877b:
        if (s && s->data) {
            s->position = s->fraction = 0;
            s->playing = true;
        }
        break;
    case 0x4087e8:
    case 0x4088c2:
        if (s)
            s->playing = false;
        break;
    case 0x4089a5:
        if (s)
            s->volume = SDL_min(value, 127u);
        break;
    case 0x408a91:
        if (s)
            s->plays = value;
        break;
    case 0x408b07:
        rc = s && s->playing ? 4 : 2;
        break;
    case 0x408cd1:
        rc = s ? s->volume : 0;
        break;
    case 0x409de3:
        rc = 1;
        break;
    case 0x409f35: {
        if (!value || value > 0x5000000 - 30)
            break;
        const uint8_t *p = dos32_mem(value);
        if (memcmp(p, "FORM", 4) || memcmp(p + 22, "CAT ", 4))
            break;
        unsigned size = SDL_Swap32BE(word32(p + 26));
        if (size > 0x5000000 - value - 30)
            break;
        sequence(p, 30 + size);
        song = music.p;
        sequence_plays = 1;
        sequence_volume = 127;
        update_volume();
        rc = song != NULL;
        break;
    }
    case 0x40a02e:
        music.playing = song != NULL;
        break;
    case 0x40a2e6:
        sequence_plays = value;
        break;
    case 0x40a264:
        sequence_volume = SDL_min(value, 127u);
        update_volume();
        break;
    case 0x40a526:
        rc = sequence_volume;
        break;
    case 0x40a6f0:
        master_volume = SDL_min(value, 127u);
        update_volume();
        break;
    case 0x40a766:
        rc = master_volume;
        break;
    case 0x40ada0:
        rc = music.playing;
        break;
    case 0x409ec8:
    case 0x40a175:
        song = NULL;
        stop_music();
        break;
    default:
        return false;
    }
    *result = rc;
    return true;
}

void timer_poll(void) {
    while (pending && running) {
        --pending;
        dos32_call(callback, 0, NULL);
    }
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
    if (running) {
        phase += frequency;
        pending += phase / 70;
        phase %= 70;
    }
    music.clock += 120;
    while (music.clock >= 70) {
        music.clock -= 70;
        sequence_tick();
        if (!music.playing && song && sequence_plays != 1) {
            if (sequence_plays)
                --sequence_plays;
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
