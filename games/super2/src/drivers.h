// The game supplies unsigned mono samples and XMIDI sequences to the resident
// DIGPAK / MIDPAK interrupt. No COM driver or real-mode code runs on the host.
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

static void sequence(uint32_t address, uint32_t size) {
    stop_music();
    music.p = music.end = NULL;
    if (address >= 0x100000 || size > 0x100000 - address)
        return;
    const uint8_t *p = dos32_mem(address);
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

int driver(dos32_regs *r) {
    unsigned fn = (uint16_t)r->eax;
    if (getenv("SUPER2_LOG"))
        LOG("driver %x bx=%x cx=%x dx=%x si=%x di=%x\n", fn, r->ebx, r->ecx, r->edx, r->esi,
            r->edi);
    r->eax = 0;
    switch (fn) {
    case 0:
    case 0x301:
    case 0x710:
    case 0x6a0:
        break;
    case 0x689:
        r->ebx = 0x154;
        break;
    case 0x68c:
        r->eax = !!dsp.remaining;
        break;
    case 0x68f:
        dsp.remaining = 0;
        break;
    case 0x698:
        r->eax = r->edx == 0;
        break;
    case 0x688: {
        if (r->esi > 0xffff4)
            return 1;
        uint16_t params[6];
        memcpy(params, dos32_mem(r->esi), sizeof params);
        unsigned addr = params[1] * 16u + params[0];
        if (addr + params[2] > 0x100000 || !params[5])
            return 1;
        dsp.page = addr;
        dsp.addr = 0;
        dsp.remaining = params[2];
        dsp.time_constant = 256 - 1000000 / params[5];
        dsp.fraction = 0;
        r->eax = 1;
        break;
    }
    case 0x702:
        music.playing = music.p && music.p < music.end;
        break;
    case 0x704:
        sequence((uint16_t)r->ecx * 16u + (uint16_t)r->ebx, (r->edi << 16) | (uint16_t)r->esi);
        break;
    case 0x705:
        stop_music();
        break;
    case 0x70c:
        r->eax = music.playing;
        break;
    case 0x70f:
        music.volume = SDL_min(100u, r->ebx);
        break;
    default:
        fail("Unknown driver call %x", fn);
    }
    return 1;
}
