// Miles 4.0g cdecl driver services called from the game's sound wrappers.
// The game allocates, reads and frees each sample and sequence itself.
static struct Sample {
    const uint8_t *data;
    unsigned length, position, fraction, hz, stride, volume;
    bool stereo, wide, playing;
    // Smacker submits alternating filled buffers to Miles.
    const uint8_t *pending;
    unsigned queued, next;
} voices[6];
static unsigned handles;
static const uint8_t *song;
static bool loop;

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
                if (s->pending) {
                    s->data = s->pending;
                    s->length = s->queued;
                    s->position = 0;
                    s->pending = NULL;
                } else {
                    s->playing = false;
                }
                break;
            }
        }
    }
}

static bool set_wave(struct Sample *s, uint32_t addr) {
    // A replacement WAV must not inherit the old playback cursor or keep playing.
    *s = (struct Sample){.volume = s->volume};
    if (!addr || addr > 0x5000000 - 44)
        return false;
    const uint8_t *p = dos32_mem(addr);
    if (memcmp(p, "RIFF", 4) || memcmp(p + 8, "WAVEfmt ", 8) ||
        cd_word32(p + 16) != 16 || p[20] != 1 || (p[22] != 1 && p[22] != 2) ||
        (p[34] != 8 && p[34] != 16) || memcmp(p + 36, "data", 4))
        return false;
    unsigned length = cd_word32(p + 40), hz = cd_word32(p + 24);
    unsigned stride = p[22] * (p[34] / 8);
    if (length < stride || length > 0x5000000 - addr - 44 || !hz || hz > 44100)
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
    uint32_t args[5];
    memcpy(args, dos32_mem(sp), sizeof args);
    if ((args[0] < 0x481770 || args[0] >= 0x482430) &&
        (args[0] < 0x497d60 || args[0] >= 0x498270))
        return false;
    unsigned handle = args[1], value = args[2];
    struct Sample *s = handle && handle <= handles ? &voices[handle - 1] : NULL;
    uint32_t rc = 0;
    switch (pc) {
    case 0x48efd0: // Install digital driver.
        rc = 1;
        memcpy(dos32_mem(handle), &rc, sizeof rc);
        rc = 0;
        break;
    case 0x496bc0:
        if (handles < SDL_arraysize(voices))
            rc = ++handles;
        break;
    case 0x495ba0: // Minimum streaming buffer size, bytes.
        rc = 4096;
        break;
    case 0x495340: // Sample user data is never read by this driver.
    case 0x4962e0: // Pan, centered.
        break;
    case 0x4967a0:
        if (s) {
            s->wide = value & 1;
            s->stereo = value & 2;
            s->stride = (s->wide + 1) * (s->stereo + 1);
        }
        break;
    case 0x496420:
        if (s)
            s->hz = value;
        break;
    case 0x495940: // Starved
        rc = s && !s->playing;
        break;
    case 0x495ae0: // Buffer ready
        rc = s && !s->pending ? s->next : UINT32_MAX;
        break;
    case 0x495a30: // Load sample buffer
        if (s && s->stride && args[3] < 0x5000000 && args[4] >= s->stride &&
            args[4] <= 0x5000000 - args[3]) {
            s->next = value ^ 1;
            if (s->playing) {
                s->pending = dos32_mem(args[3]);
                s->queued = args[4];
            } else {
                s->data = dos32_mem(args[3]);
                s->length = args[4];
                s->position = s->fraction = 0;
                s->playing = true;
            }
        }
        break;
    case 0x4960e0:
        rc = s && s->playing ? 4 : 2;
        break;
    case 0x4969c0:
        if (s)
            *s = (struct Sample){.volume = 100};
        break;
    case 0x496380:
        if (s)
            s->volume = SDL_min(value, 100u);
        break;
    case 0x4968e0:
        rc = s && set_wave(s, value);
        break;
    case 0x496670:
        if (s && s->data) {
            s->position = s->fraction = 0;
            s->playing = true;
        }
        break;
    case 0x496a50:
        if (s)
            *s = (struct Sample){0};
        if (s && handle == handles)
            --handles;
        break;
    case 0x4964c0:
        if (s) {
            s->playing = false;
            s->pending = NULL;
        }
        break;
    case 0x494ed0: { // FORM XDIR, followed by CAT XMID.
        if (!value || value > 0x5000000 - 30)
            break;
        const uint8_t *p = dos32_mem(value);
        if (memcmp(p, "FORM", 4) || memcmp(p + 22, "CAT ", 4))
            break;
        unsigned size = SDL_Swap32BE(cd_word32(p + 26));
        if (size > 0x5000000 - value - 30)
            break;
        sequence(p, 30 + size);
        song = music.p;
        rc = song != NULL;
        break;
    }
    case 0x494b50:
        music.volume = SDL_min(value, 127u) * 100 / 127;
        break;
    case 0x494e40:
        music.playing = song != NULL;
        break;
    case 0x494ab0:
        loop = !value;
        break;
    case 0x494c90:
    case 0x494db0:
        loop = false;
        song = NULL;
        stop_music();
        break;
    case 0x494fb0:
        break;
    default:
        return false;
    }
    *result = rc;
    return true;
}
