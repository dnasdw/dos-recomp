#pragma once
#include <stdint.h>

// Creative 4-bit ADPCM. A reference byte starts a stream at the smallest step.
typedef struct {
    int sample, scale;
} Adpcm4;

static inline void adpcm4_decode(Adpcm4 *state, unsigned code) {
    int magnitude = code & 7;
    int step = 1 << state->scale;
    int delta = magnitude * step + step / 2;
    int sample = state->sample + ((code & 8) ? -delta : delta);
    state->sample = sample < 0 ? 0 : sample > 255 ? 255 : sample;
    if (magnitude >= 5 && state->scale < 3)
        ++state->scale;
    else if (!magnitude && state->scale)
        --state->scale;
}
