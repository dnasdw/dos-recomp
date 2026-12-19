// Miles 3.50e cdecl driver services called from the game's sound wrappers.
// The game owns the sample data. Four handles reference its WAV buffers.
static struct Sample {
    const uint8_t *data;
    unsigned length, position, fraction, hz, stride, volume;
    bool stereo, wide, playing;
} voices[4];
static unsigned handles;

static int sample(const uint8_t *p, bool wide) {
    return wide ? (int16_t)(p[0] | p[1] << 8) : ((int)p[0] - 128) * 256;
}

static void mix_samples(int *l, int *r) {
    for (unsigned i = 0; i < handles; ++i) {
        struct Sample *s = voices + i;
        if (!s->playing)
            continue;
        const uint8_t *p = s->data + s->position;
        int left = sample(p, s->wide);
        int right = s->stereo ? sample(p + s->stride / 2, s->wide) : left;
        *l += left * (int)s->volume / 200;
        *r += right * (int)s->volume / 200;
        ++pcm_count;
        s->fraction += s->hz;
        while (s->fraction >= rate) {
            s->fraction -= rate;
            s->position += s->stride;
            if (s->position > s->length - s->stride) {
                s->playing = false;
                break;
            }
        }
    }
}

static bool set_wave(struct Sample *s, uint32_t addr) {
    // A replacement WAV must not inherit the old playback cursor or keep playing.
    *s = (struct Sample){.volume = s->volume};
    if (!addr || addr > 0x4000000 - 44)
        return false;
    const uint8_t *p = dos32_mem(addr);
    if (memcmp(p, "RIFF", 4) || memcmp(p + 8, "WAVEfmt ", 8) ||
        cd_word32(p + 16) != 16 || p[20] != 1 || (p[22] != 1 && p[22] != 2) ||
        (p[34] != 8 && p[34] != 16) || memcmp(p + 36, "data", 4))
        return false;
    unsigned length = cd_word32(p + 40), hz = cd_word32(p + 24);
    unsigned stride = p[22] * (p[34] / 8);
    if (length < stride || length > 0x4000000 - addr - 44 || !hz || hz > 44100)
        return false;
    s->data = p + 44;
    s->length = length;
    s->hz = hz;
    s->stride = stride;
    s->stereo = p[22] == 2;
    s->wide = p[34] == 16;
    return true;
}

bool miles(uint32_t pc, uint32_t *result, uint32_t sp) {
    uint32_t args[3];
    memcpy(args, dos32_mem(sp), sizeof args);
    if (args[0] < 0x4431c0 || args[0] >= 0x443b80)
        return false;
    unsigned handle = args[1], value = args[2];
    struct Sample *s = handle && handle <= handles ? &voices[handle - 1] : NULL;
    uint32_t rc = 0;
    switch (pc) {
    case 0x44ae50: // The CD edition uses disc tracks instead of XMIDI.
        rc = 1;
        break;
    case 0x44d450:
        rc = 1;
        memcpy(dos32_mem(handle), &rc, sizeof rc);
        rc = 0;
        break;
    case 0x44d190:
        if (handles < SDL_arraysize(voices))
            rc = ++handles;
        break;
    case 0x44c4c0:
        rc = s && s->playing ? 4 : 2;
        break;
    case 0x44cf10:
        if (s)
            *s = (struct Sample){.volume = 127};
        break;
    case 0x44c690:
        if (s)
            s->volume = SDL_min(value, 127u);
        break;
    case 0x44cdf0:
        rc = s && set_wave(s, value);
        break;
    case 0x44cba0:
        if (s && s->data) {
            s->position = s->fraction = 0;
            s->playing = true;
        }
        break;
    case 0x44caf0:
        if (s)
            s->playing = false;
        break;
    case 0x44ca40:
        if (s && s->data && s->position < s->length)
            s->playing = true;
        break;
    case 0x44c990:
    case 0x44cfc0:
        if (s)
            s->playing = false;
        break;
    case 0x44c810: // Per-handle mixer volume.
        if (s)
            s->volume = SDL_min(value, 127u);
        break;
    case 0x44c2c0:
    case 0x44aae0:
    case 0x44af50:
        break;
    default:
        return false;
    }
    *result = rc;
    return true;
}
