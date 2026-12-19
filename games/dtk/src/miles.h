// The game owns the sample buffers. Miles allocates a handle per play.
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

static const uint8_t *song;
static bool loop;

static uint32_t word32(const uint8_t *p) {
    uint32_t n;
    memcpy(&n, p, sizeof n);
    return n;
}

static bool set_wave(struct Sample *s, uint32_t addr) {
    // A replacement WAV must not inherit the old playback cursor or keep playing.
    *s = (struct Sample){.volume = s->volume};
    if (!addr || addr > 0x4000000 - 44)
        return false;
    const uint8_t *p = dos32_mem(addr);
    if (!memcmp(p, "Creative Voice File\x1a", 20) && p[26] == 1 && !p[31]) {
        unsigned size = word32(p + 27) & 0xffffff;
        if (size < 3 || size > 0x4000000 - addr - 30)
            return false;
        s->data = p + 32;
        s->length = size - 2;
        s->hz = 1000000 / (256 - p[30]);
        s->stride = 1;
        return true;
    }
    if (memcmp(p, "RIFF", 4) || memcmp(p + 8, "WAVEfmt ", 8) ||
        word32(p + 16) != 16 || p[20] != 1 || (p[22] != 1 && p[22] != 2) ||
        (p[34] != 8 && p[34] != 16) || memcmp(p + 36, "data", 4))
        return false;
    unsigned length = word32(p + 40), hz = word32(p + 24);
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

// All three programs link the same AIL 3 library and cdecl wrappers.
bool miles(uint32_t pc, uint32_t *result, uint32_t sp) {
    unsigned delta = pc < 0x500000 ? 0 : pc < 0x600000 ? 0x5018e2 - 0x436502 : 0x6017f2 - 0x436502;
    pc -= delta;
    if (pc < 0x436502 || pc > 0x4399da)
        return false;
    uint32_t args[3];
    memcpy(args, dos32_mem(sp), sizeof args);
    if (args[0] - delta < 0x435420 || args[0] - delta >= 0x435910)
        return false;
    unsigned handle = args[1], value = args[2];
    struct Sample *s = handle && handle <= handles ? &voices[handle - 1] : NULL;
    uint32_t rc = 0;
    switch (pc) {
    case 0x436502: // startup
        handles = 0;
        music.volume = 100;
        break;
    case 0x4366a7: // shutdown
        handles = 0;
        loop = false;
        song = NULL;
        stop_music();
        break;
    case 0x436738: // driver preferences
        break;
    case 0x437754: // install DIG
    case 0x4390eb: // install MDI
        rc = 1;
        memcpy(dos32_mem(handle), &rc, sizeof rc);
        rc = 0;
        break;
    case 0x437a52:
        for (unsigned i = 0; i < SDL_arraysize(voices); ++i) {
            if (i < handles && voices[i].playing)
                continue;
            voices[i].volume = 127;
            if (set_wave(&voices[i], value)) {
                rc = i + 1;
                handles = SDL_max(handles, rc);
            }
            break;
        }
        break;
    case 0x437ddc:
        if (s)
            s->position = s->fraction = 0;
        // fall through
    case 0x437ea6:
        if (s && s->position < s->length)
            s->playing = true;
        break;
    case 0x437e41:
    case 0x437f0b:
        if (s)
            s->playing = false;
        break;
    case 0x437fdd:
        if (s)
            s->volume = SDL_min(value, 127u);
        break;
    case 0x4382da:
        rc = s ? s->volume : 0;
        break;
    case 0x43930e:
        rc = 1;
        break;
    case 0x43944e: {
        if (!value || value > 0x4000000 - 30)
            break;
        const uint8_t *p = dos32_mem(value);
        if (memcmp(p, "FORM", 4) || memcmp(p + 22, "CAT ", 4))
            break;
        unsigned size = SDL_Swap32BE(word32(p + 26));
        if (size > 0x4000000 - value - 30)
            break;
        sequence(p, 30 + size);
        song = music.p;
        rc = song != NULL;
        break;
    }
    case 0x439539:
    case 0x439603:
        music.playing = song != NULL;
        break;
    case 0x43959e:
        loop = false;
        stop_music();
        break;
    case 0x4393e9:
    case 0x439668:
        loop = false;
        song = NULL;
        stop_music();
        break;
    case 0x439742:
        music.volume = SDL_min(value, 127u) * 100 / 127;
        break;
    case 0x4397b7:
        loop = !value;
        break;
    case 0x439824:
        rc = music.playing ? 4 : 2;
        break;
    case 0x4399da:
        rc = music.volume * 127 / 100;
        break;
    default:
        return false;
    }
    *result = rc;
    return true;
}
