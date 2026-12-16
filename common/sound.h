// The lifted RIX sequencer writes OPL registers. The VOC player programs
// channel 1 of the DMA controller and chains blocks on Sound Blaster IRQs.
static struct {
    int command, byte, reply, test, time_constant;
    unsigned addr, page, length, remaining, irq, silent, flip;
    double fraction;
} dsp;
static unsigned opl_index, opl_count, opl_status;
static unsigned rate, pcm_count, peak;
static SDL_AudioStream *wave;
enum { BLOCK = 512, BUFFERS = 8 };
static short samples[BLOCK * 2];

static void audio_open(void) {
    rate = opl3_init();
    if (headless)
        return;
    SDL_AudioSpec fmt = {SDL_AUDIO_S16, 2, (int)rate};
    if (SDL_InitSubSystem(SDL_INIT_AUDIO))
        wave = SDL_OpenAudioDeviceStream(SDL_AUDIO_DEVICE_DEFAULT_PLAYBACK, &fmt, NULL, NULL);
    if (!wave || !SDL_ResumeAudioStreamDevice(wave))
        SDL_Log("Audio unavailable: %s", SDL_GetError());
}

static void audio_close(void) {
    if (wave)
        SDL_DestroyAudioStream(wave);
}

static void dsp_command(unsigned v) {
    if (!dsp.command) {
        switch (v) {
        case 0xd0:
            dsp.remaining = 0;
            break;
        case 0xe8:
            dsp.reply = dsp.test;
            break;
        case 0x40:
        case 0x14:
        case 0x80:
        case 0xe0:
        case 0xe2:
        case 0xe4:
            dsp.command = v;
            dsp.byte = 0;
            break;
        }
        return;
    }
    switch (dsp.command) {
    case 0xe0:
        dsp.reply = v ^ 255;
        break;
    case 0xe4:
        dsp.test = v;
        break;
    case 0x40:
        dsp.time_constant = v;
        break;
    case 0x14:
    case 0x80:
        if (!dsp.byte) {
            dsp.length = v;
            dsp.byte = 1;
            return;
        }
        dsp.remaining = dsp.length + (v << 8) + 1;
        dsp.silent = dsp.command == 0x80;
        dsp.fraction = 0;
        LOG("PCM %05x %u\n", dsp.page + dsp.addr, dsp.remaining);
        break;
    }
    dsp.command = 0;
}

static void sound_write(unsigned p, uint8_t v) {
    // Sound Blaster exposes both OPL3 banks at the configured card base.
    if (p >= 0x220 && p <= 0x283 && (p & 31) < 4)
        p = 0x388 + (p & 3);
    switch (p) {
    case 2:
        dsp.addr = dsp.flip ? (dsp.addr & 255) + (v << 8) : v;
        dsp.flip ^= 1;
        break;
    case 0x0c:
        dsp.flip = 0;
        break;
    case 0x83:
#ifdef DOS_DMA_24BIT
        dsp.page = v << 16;
#else
        dsp.page = (v & 15) << 16;
#endif
        break;
    case 0x388:
    case 0x38a:
        opl_index = v | ((p & 2) << 7);
        break;
    case 0x389:
    case 0x38b:
        if (opl_index == 4)
            opl_status = (v & 1) ? 0xc0 : 0;
        opl3_write(opl_index, v);
        opl_count++;
        break;
    default:
        if (p < 0x210 || p > 0x28f)
            break;
        if ((p & 15) == 6) {
            dsp.command = 0;
            dsp.reply = 0xaa;
            dsp.remaining = dsp.irq = 0;
        }
        if ((p & 15) == 12)
            dsp_command(v);
    }
}
static int sound_read(unsigned p) {
    if (p == 0x388)
        return opl_status;
    if (p == 3) {
        unsigned n = (dsp.remaining - 1) >> (dsp.flip * 8);
        dsp.flip ^= 1;
        return n & 255;
    }
    if (p >= 0x210 && p <= 0x28f) {
        if ((p & 15) == 14)
            return 0x80;
        if ((p & 15) == 10)
            return dsp.reply;
    }
    return 0;
}

static void audio_advance(unsigned us) {
    static unsigned clock, frame;
    clock += us * rate;
    while (clock >= 1000000) {
        clock -= 1000000;
        int l, r;
        opl3_frame(&l, &r);
        int mix = (l + r) / 4;
        if (dsp.remaining) {
            if (!dsp.silent) {
#ifdef DOS_DMA_24BIT
                mix += (dma_read(dsp.page + dsp.addr) - 128) * 92;
#else
                mix += (memory[dsp.page + dsp.addr] - 128) * 92;
#endif
                pcm_count++;
            }
            dsp.fraction += 1000000.0 / (rate * (256 - dsp.time_constant));
            while (dsp.fraction >= 1 && dsp.remaining) {
                dsp.fraction -= 1;
                dsp.addr = (dsp.addr + 1) & 65535;
                if (!--dsp.remaining)
                    dsp.irq = 1;
            }
        }
        mix = SDL_max(-32768, SDL_min(32767, mix));
        if (abs(mix) > peak)
            peak = abs(mix);
        if (!wave)
            continue;
        samples[frame * 2] = samples[frame * 2 + 1] = (short)mix;
        if (++frame == BLOCK) {
            if (SDL_GetAudioStreamQueued(wave) < (int)sizeof samples * BUFFERS)
                SDL_PutAudioStreamData(wave, samples, sizeof samples);
            frame = 0;
        }
    }
}
