// XMIDI event stream shared by the MIDPAK and Miles device adapters.
static struct {
    const uint8_t *p, *end;
    unsigned wait, clock, volume;
    unsigned duration[16][128];
    bool playing;
} music;

static unsigned number(void) {
    unsigned n = 0;
    while (music.p < music.end) {
        unsigned b = *music.p++;
        n = (n << 7) | (b & 127);
        if (b < 128)
            break;
    }
    return n;
}

static void midi_message(unsigned s, unsigned a, unsigned b) {
    dos_midi_write_data(s);
    dos_midi_write_data(a);
    if ((s & 0xe0) != 0xc0)
        dos_midi_write_data(b);
}

static void stop_music(void) {
    music.playing = false;
    memset(music.duration, 0, sizeof music.duration);
    for (int i = 0; i < 16; ++i)
        midi_message(0xb0 + i, 120, 0);
}

static void sequence_tick(void) {
    if (!music.playing)
        return;
    for (int i = 0; i < 16; ++i)
        for (int k = 0; k < 128; ++k) {
            unsigned *n = &music.duration[i][k];
            if (*n && !--*n)
                midi_message(0x80 + i, k, 0);
        }
    if (music.wait && --music.wait)
        return;
    while (music.p < music.end) {
        unsigned s = *music.p++;
        if (s < 128) {
            if (!s)
                continue;
            music.wait = s;
            return;
        }
        if (music.p == music.end)
            break;
        if (s >= 0xf0) {
            if (s == 0xff && *music.p++ == 0x2f)
                break;
            unsigned size = number();
            if (size > music.end - music.p)
                break;
            music.p += size;
            continue;
        }
        unsigned a = *music.p++, b = 0;
        if ((s & 0xe0) != 0xc0) {
            if (music.p == music.end)
                break;
            b = *music.p++;
        }
        if ((a | b) >= 128)
            break;
        if ((s & 0xf0) == 0x90) {
            unsigned ticks = number();
            music.duration[s & 15][a] = ticks ? ticks : 1;
            b = b * music.volume / 100;
        }
        midi_message(s, a, b);
    }
    stop_music();
}

static void sequence(const uint8_t *p, uint32_t size) {
    stop_music();
    music.p = music.end = NULL;
    for (unsigned i = 0; i + 8 <= size; ++i) {
        if (memcmp(p + i, "EVNT", 4))
            continue;
        uint32_t length;
        memcpy(&length, p + i + 4, 4);
        length = SDL_Swap32BE(length);
        if (length <= size - i - 8) {
            music.p = p + i + 8;
            music.end = music.p + length;
            music.wait = music.clock = 0;
        }
        return;
    }
}
