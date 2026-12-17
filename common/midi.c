#include "midi.h"
#include "opl.h"
#include "opl_models.h"
#include <string.h>

enum { CHANNELS = 16, DRUMS = 9, VOICES = 18, MAX_VOLUME = 16383 };

struct Operator {
    uint8_t mode, level, attack_decay, sustain_release, wave;
};

struct Patch {
    uint8_t drum_key, feedback;
    struct Operator modulator, carrier;
};

#include "midi_bank.h"

struct Channel {
    uint8_t program, volume, expression, pan, modulation;
    uint8_t rpn_msb, rpn_lsb, bend_range;
    int bend;
    bool sustain;
    uint8_t stolen[128]; // Outstanding Note Offs for displaced keys.
};

struct Voice {
    const struct Patch *patch;
    struct Channel *channel;
    uint8_t note, velocity;
    uint16_t freq;
    enum { RELEASED, SUSTAINED, HELD } state;
    uint8_t modes[2];
    uint64_t age;
};

static struct {
    bool enabled, uart, playing;
    unsigned acks, events, used;
    uint8_t message[11]; // GS Reset is the longest supported SysEx, including F0 and F7.
    struct Channel channels[CHANNELS];
    struct Voice voices[VOICES];
    uint64_t age;
    int volume;
} midi;

static void write_reg(int reg, uint8_t value) {
    dos_opl_write(OPL_MIDI, reg, value);
}

static void reset_voices(void) {
    midi.playing = false;
    midi.used = 0;
    midi.age = 0;
    midi.volume = MAX_VOLUME;
    memset(midi.voices, 0, sizeof midi.voices);
    for (int i = 0; i < CHANNELS; ++i) {
        midi.channels[i] = (struct Channel){.volume = 127, .expression = 127, .pan = 64,
                                            .rpn_msb = 127, .rpn_lsb = 127, .bend_range = 2};
    }
    dos_opl_init(OPL_MIDI);
    write_reg(0x105, 1); // Enable OPL3 before programming the second bank.
    write_reg(0x104, 0); // 18 independent two-operator voices.
    write_reg(0xbd, 0xc0); // The Fat Man bank uses deep tremolo and vibrato.
}

void dos_midi_init(bool enabled) {
    memset(&midi, 0, sizeof midi);
    midi.enabled = enabled;
    if (enabled)
        reset_voices();
}

// Each bank has nine channels in three groups of three. The carrier
// registers are three slots above the corresponding modulator.
static int channel_reg(int i) { return (i / 9) * 0x100 + i % 9; }
static int operator_reg(int i) { return (i / 9) * 0x100 + (i % 9 / 3) * 8 + i % 3; }

static void set_level(int i) {
    const struct Voice *v = &midi.voices[i];
    const struct Channel *c = v->channel;
    const struct Patch *p = v->patch;
    struct OPLVolume_t level = {
        .vel = v->velocity, .chVol = c->volume, .chExpr = c->expression, .masterVolume = 127,
        .tlMod = p->modulator.level & 63, .tlCar = p->carrier.level & 63,
        .doMod = p->feedback & 1, .doCar = 1,
    };
    oplModel_ailVolume(&level);
    int op = operator_reg(i);
    write_reg(0x40 + op, (p->modulator.level & 0xc0) | level.tlMod);
    write_reg(0x43 + op, (p->carrier.level & 0xc0) | level.tlCar);
}

static void set_pan(int i) {
    const struct Voice *v = &midi.voices[i];
    int pan = v->channel->pan;
    int outputs = pan < 32 ? 0x10 : pan >= 96 ? 0x20 : 0x30;
    write_reg(0xc0 + channel_reg(i), outputs | v->patch->feedback);
}

// Above block 7, double the operator multipliers for each extra octave.
// The YMF262 has a sparse multiplier table, saturating at 15x.
static uint8_t mode(uint8_t value, unsigned octaves, uint8_t modulation) {
    static const uint8_t twice[16] = {1, 2, 4, 6, 8, 10, 12, 14, 15, 15, 15, 15, 15, 15, 15, 15};
    while (octaves--)
        value = (value & 0xf0) | twice[value & 15];
    return modulation >= 64 ? value | 0x40 : value;
}

// Each register write consumes chip time. Set up both operators before
// key-on and avoid redundant writes during pitch bends.
static void set_operator(int reg, const struct Operator *op, uint8_t *previous,
                         unsigned extra, uint8_t modulation, bool attack) {
    uint8_t value = mode(op->mode, extra, modulation);
    if (attack || value != *previous) {
        write_reg(0x20 + reg, value);
        *previous = value;
    }
    if (attack) {
        write_reg(0x60 + reg, op->attack_decay);
        write_reg(0x80 + reg, op->sustain_release);
        write_reg(0xe0 + reg, op->wave);
    }
}

static uint16_t frequency(double key, uint32_t *extra) {
    // Use the interior of the AIL table even when a bend crosses an end.
    int octave = 0;
    while (key < 36) {
        key += 12;
        --octave;
    }
    while (key >= 96) {
        key -= 12;
        ++octave;
    }
    int freq = oplModel_ailFreq(key, extra);
    octave += freq >> 10;
    freq &= 0x3ff;
    if (octave < 0) {
        freq >>= -octave;
        octave = 0;
    }
    if (octave > 7) {
        *extra += octave - 7;
        octave = 7;
    }
    return (octave << 10) | freq;
}

static void set_pitch(int i, bool attack) {
    struct Voice *v = &midi.voices[i];
    const struct Channel *c = v->channel;
    const struct Patch *p = v->patch;
    int note = p->drum_key ? p->drum_key : v->note;
    uint32_t extra;
    uint16_t freq = frequency(note + c->bend * c->bend_range / 8192.0, &extra);
    int op = operator_reg(i);
    set_operator(op, &p->modulator, &v->modes[0], extra, c->modulation, attack);
    set_operator(op + 3, &p->carrier, &v->modes[1], extra, c->modulation, attack);
    if (attack) {
        set_level(i);
        set_pan(i);
    } else if (freq == v->freq)
        return;
    v->freq = freq;
    write_reg(0xa0 + channel_reg(i), (uint8_t)freq);
    write_reg(0xb0 + channel_reg(i), (freq >> 8) | 0x20);
}

static void release(int i, bool silence) {
    struct Voice *v = &midi.voices[i];
    write_reg(0xb0 + channel_reg(i), v->freq >> 8);
    if (silence) {
        int op = operator_reg(i);
        write_reg(0x40 + op, 63);
        write_reg(0x43 + op, 63);
        write_reg(0x80 + op, 15);
        write_reg(0x83 + op, 15);
        v->channel = NULL; // No release tail left for All Sound Off.
    }
    v->state = RELEASED;
    v->age = ++midi.age;
}

static void key_up(int i) {
    struct Voice *v = &midi.voices[i];
    if (v->channel->sustain)
        v->state = SUSTAINED;
    else
        release(i, false);
}

static void note_off(struct Channel *c, int note) {
    // Pair repeated Note Ons with Note Offs in arrival order.
    if (c->stolen[note]) {
        --c->stolen[note];
        return;
    }
    int oldest = -1;
    for (int i = 0; i < VOICES; ++i) {
        struct Voice *v = &midi.voices[i];
        if (v->channel == c && v->note == note && v->state == HELD &&
            (oldest < 0 || v->age < midi.voices[oldest].age))
            oldest = i;
    }
    if (oldest >= 0)
        key_up(oldest);
}

static void note_on(int channel, int note, int velocity) {
    struct Channel *c = &midi.channels[channel];
    const struct Patch *p = &patches[channel == DRUMS ? 128 + note : c->program];
    if (channel == DRUMS && !p->drum_key)
        return;

    // Prefer unused or released voices, then pedal-held notes, then the oldest key.
    int i = 0;
    for (int j = 1; j < VOICES; ++j) {
        const struct Voice *a = &midi.voices[i], *b = &midi.voices[j];
        if (b->state < a->state || (b->state == a->state && b->age < a->age))
            i = j;
    }
    struct Voice *v = &midi.voices[i];
    if (v->state == HELD && v->channel->stolen[v->note] < UINT8_MAX)
        ++v->channel->stolen[v->note];
    if (v->state != RELEASED)
        release(i, true);
    *v = (struct Voice){.patch = p, .channel = c, .note = note, .velocity = velocity,
                        .state = HELD, .age = ++midi.age};
    set_pitch(i, true);
    midi.playing = true;
}

static void control(struct Channel *c, int cc, int value) {
    switch (cc) {
    case 1: c->modulation = value; break;
    case 6:
        if (c->rpn_msb || c->rpn_lsb)
            return;
        c->bend_range = value;
        break;
    case 7: c->volume = value; break;
    case 10: c->pan = value; break;
    case 11: c->expression = value; break;
    case 64: c->sustain = value >= 64; break;
    case 98:
    case 99: c->rpn_msb = c->rpn_lsb = 127; return;
    case 100: c->rpn_lsb = value; return;
    case 101: c->rpn_msb = value; return;
    case 121: // Reset All Controllers preserves program, volume and pan.
        c->modulation = c->bend = 0;
        c->expression = c->rpn_msb = c->rpn_lsb = 127;
        c->sustain = false;
        break;
    case 120:
    case 123:
        memset(c->stolen, 0, sizeof c->stolen);
        break;
    default: return;
    }
    for (int i = 0; i < VOICES; ++i) {
        struct Voice *v = &midi.voices[i];
        if (v->channel != c)
            continue;
        if (cc == 120) { // All Sound Off includes release tails.
            release(i, true);
        } else if (v->state == SUSTAINED && !c->sustain) {
            release(i, false);
        } else if (v->state != RELEASED) {
            switch (cc) {
            case 1:
            case 6: set_pitch(i, false); break;
            case 7:
            case 11: set_level(i); break;
            case 10: set_pan(i); break;
            case 121:
                set_level(i);
                set_pitch(i, false);
                break;
            case 123: key_up(i); break;
            }
        }
    }
}

static void dispatch_short(void) {
    midi.events++;
    int channel = midi.message[0] & 15;
    struct Channel *c = &midi.channels[channel];
    int a = midi.message[1], b = midi.message[2];
    switch (midi.message[0] & 0xf0) {
    case 0x80: note_off(c, a); break;
    case 0x90:
        if (b)
            note_on(channel, a, b);
        else
            note_off(c, a);
        break;
    case 0xb0: control(c, a, b); break;
    case 0xc0: c->program = a; break;
    case 0xe0:
        c->bend = (a | (b << 7)) - 8192;
        for (int i = 0; i < VOICES; ++i) {
            const struct Voice *v = &midi.voices[i];
            if (v->channel == c && v->state != RELEASED)
                set_pitch(i, false);
        }
        break;
    }
}

static void dispatch_sysex(void) {
    midi.events++;
    const uint8_t *p = midi.message + 1;
    unsigned n = midi.used - 2;
    // GM System On, GS Reset and XG System On.
    if ((n == 4 && p[0] == 0x7e && p[1] == 0x7f && p[2] == 9 && p[3] == 1) ||
        (n == 9 && p[0] == 0x41 && p[2] == 0x42 && p[3] == 0x12 && p[4] == 0x40 && p[5] == 0 &&
         p[6] == 0x7f && p[7] == 0 && p[8] == 0x41) ||
        (n == 7 && p[0] == 0x43 && p[2] == 0x4c && p[3] == 0 && p[4] == 0 && p[5] == 0x7e &&
         p[6] == 0)) {
        reset_voices();
    } else if (n == 6 && p[0] == 0x7f && p[1] == 0x7f && p[2] == 4 && p[3] == 1) {
        // Universal real-time master volume.
        midi.volume = p[4] | (p[5] << 7);
    }
}

void dos_midi_write_cmd(uint8_t value) {
    if (!midi.enabled)
        return;
    if (value == 0xff) {
        midi.uart = false;
        midi.acks = 1;
        reset_voices();
    } else if (value == 0x3f && !midi.uart) {
        midi.uart = true;
        midi.acks++;
    }
}

uint8_t dos_midi_read_data(void) {
    if (!midi.acks)
        return midi.enabled ? 0 : 0xff;
    midi.acks--;
    return 0xfe;
}

uint8_t dos_midi_read_status(void) {
    // Bit 7 is clear while an ACK is pending. Bit 6 is clear when writable.
    return midi.enabled ? (midi.acks ? 0 : 0x80) : 0xff;
}

void dos_midi_write_data(uint8_t value) {
    if (!midi.enabled)
        return;
    // Real-time bytes may appear anywhere, including within SysEx.
    if (value >= 0xf8) {
        if (value == 0xff)
            reset_voices();
        return;
    }
    if (value == 0xf7 && midi.used && midi.message[0] == 0xf0) {
        midi.message[midi.used++] = value;
        dispatch_sysex();
        midi.used = 0;
        return;
    }
    if (value & 0x80)
        midi.used = 0; // A new status cancels any partial message.
    else if (!midi.used)
        return;
    midi.message[midi.used++] = value;
    uint8_t status = midi.message[0];
    if (status == 0xf0) {
        // Discard the entire message if there is no room for the terminator.
        if (midi.used == sizeof midi.message)
            midi.used = 0;
        return;
    }
    static const uint8_t channel_len[] = {3, 3, 3, 3, 2, 2, 3};
    static const uint8_t system_len[] = {0, 2, 3, 2, 0, 0, 1, 0};
    unsigned len = status < 0xf0 ? channel_len[(status >> 4) - 8] : system_len[status & 7];
    if (midi.used >= len) {
        if (len)
            dispatch_short();
        midi.used = status < 0xf0 ? 1 : 0; // Only channel messages allow running status.
    }
}

void dos_midi_mix(int *left, int *right) {
    if (!midi.playing)
        return;
    int l, r;
    dos_opl_frame(OPL_MIDI, &l, &r);
    *left += l * midi.volume / MAX_VOLUME;
    *right += r * midi.volume / MAX_VOLUME;
}

unsigned dos_midi_count(void) { return midi.events; }
