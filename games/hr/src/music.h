// The game loads Standard MIDI files into the EMS frame and calls CTMIDI
// with a status word, a song pointer and start/stop commands.
typedef struct {
    const uint8_t *pos, *end;
    uint32_t tick;
    uint8_t status;
} Track;

static struct {
    uint8_t data[20000];
    Track tracks[16];
    unsigned count, division, tempo, status;
    uint64_t start, time;
    uint32_t tick;
} song;

static unsigned be16(const uint8_t *p) { return p[0] * 256 + p[1]; }

static uint32_t be32(const uint8_t *p) { return (be16(p) << 16) | be16(p + 2); }

static unsigned variable(Track *t) {
    unsigned n = 0;
    for (int i = 0; i < 4 && t->pos < t->end; ++i) {
        uint8_t c = *t->pos++;
        n = (n << 7) | (c & 127);
        if (c < 128)
            return n;
    }
    fail("Invalid MIDI length");
    return 0;
}

static void stop_song(void) {
    if (song.status)
        memory[song.status] = 0;
    song.count = 0;
    dos_midi_write_data(0xff);
}

static void start_song(void) {
    stop_song();
    const uint8_t *p = song.data, *end = p + sizeof song.data;
    if (memcmp(p, "MThd", 4))
        return; // ALCOHOL.MID in this release is empty.
    song.count = be16(p + 10);
    song.division = be16(p + 12);
    if (be32(p + 4) != 6 || !song.division || song.count > SDL_arraysize(song.tracks))
        fail("Invalid MIDI header");
    p += 14;
    for (unsigned i = 0; i < song.count; ++i) {
        if (end - p < 8 || memcmp(p, "MTrk", 4) || be32(p + 4) > end - p - 8)
            fail("Invalid MIDI track %u", i);
        Track *t = &song.tracks[i];
        t->pos = p + 8;
        t->end = p = t->pos + be32(p + 4);
        t->status = 0;
        t->tick = variable(t);
    }
    song.tick = song.time = 0;
    song.tempo = 500000;
    song.start = elapsed;
    if (song.status)
        memory[song.status] = 1;
    LOG("%llu MIDI tracks %u\n", elapsed, song.count);
}

static void midi_event(Track *t) {
    unsigned status = *t->pos;
    if (status >= 128)
        ++t->pos;
    else
        status = t->status;
    if (status == 0xff || status == 0xf0 || status == 0xf7) {
        int meta = status == 0xff && t->pos < t->end ? *t->pos++ : -1;
        unsigned n = variable(t);
        if (n > t->end - t->pos)
            fail("Invalid MIDI meta event");
        if (meta == 0x51 && n == 3)
            song.tempo = (be16(t->pos) << 8) | t->pos[2];
        t->pos = meta == 0x2f ? t->end : t->pos + n;
    } else {
        unsigned n = (status & 0xe0) == 0xc0 ? 1 : 2;
        if (status < 128 || status >= 0xf0 || n > t->end - t->pos)
            fail("Invalid MIDI channel event");
        dos_midi_write_data(t->status = status);
        while (n--)
            dos_midi_write_data(*t->pos++);
    }
    if (t->pos < t->end)
        t->tick += variable(t);
}

// Interleave tracks using the tempo in effect before the next delta.
// Keep fractional microseconds in division units across tempo changes.
static void advance_song(void) {
    static uint64_t last;
    if (last == elapsed || !song.count)
        return;
    last = elapsed;
    for (;;) {
        Track *next = NULL;
        for (unsigned i = 0; i < song.count; ++i) {
            Track *t = &song.tracks[i];
            if (t->pos < t->end && (!next || t->tick < next->tick))
                next = t;
        }
        if (!next) {
            stop_song();
            return;
        }
        uint64_t time = song.time + (uint64_t)(next->tick - song.tick) * song.tempo;
        if (time > (elapsed - song.start) * song.division)
            return;
        song.tick = next->tick;
        song.time = time;
        midi_event(next);
    }
}

#define DOS_PCM_MIX(left, right) advance_song()
#define DOS_BIOS_SERVICE

static bool bios_service(CPU *c) {
    if (c->ip != 0x200)
        return false;
    unsigned addr = seg_off(c->dx, c->ax);
    switch (c->bx) {
    case 1: // MIDI settings
    case 2: // BLASTER settings
    case 3: // Initialize
        break;
    case 7:
        song.status = addr;
        break;
    case 8:
        if (addr > MEM_SIZE - sizeof song.data)
            fail("Invalid MIDI pointer");
        memcpy(song.data, memory + addr, sizeof song.data);
        break;
    case 9:
        start_song();
        break;
    case 4: // Shutdown
    case 10:
        stop_song();
        break;
    default:
        fail("Unknown CTMIDI function %u", c->bx);
    }
    c->ip = pop16(c);
    c->cs = pop16(c);
    return true;
}
