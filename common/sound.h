#include "dos32/sb_adpcm.h"
#include "config.h"

// The lifted FM/RIX sequencers write OPL2/OPL3 registers; MIDI drivers write
// MPU-401 or Sound Blaster DSP MIDI ports; the VOC player programs DMA channel 1
// and chains blocks on Sound Blaster IRQs.
static struct {
    int command, byte, test, time_constant;
#ifdef DOS_DIRECT_DAC
    int direct, hold;
#endif
    unsigned reply, replies;
    unsigned addr, page, length, remaining, irq, silent, flip;
    sb_adpcm4 decoder;
    bool adpcm;
    double fraction;
} dsp;
static unsigned opl_index, opl_count, opl_status;
static unsigned rate, pcm_count, peak;
static SDL_AudioStream *wave;
enum { BLOCK = 512, BUFFERS = 8 };
static short samples[BLOCK * 2];

static void dsp_reply(uint8_t value) {
    dsp.reply = value;
    dsp.replies = 1;
}

static void audio_open(void) {
    if (headless)
        return;
    SDL_AudioSpec fmt = {SDL_AUDIO_S16, 2, (int)rate};
    if (SDL_InitSubSystem(SDL_INIT_AUDIO))
        wave = SDL_OpenAudioDeviceStream(SDL_AUDIO_DEVICE_DEFAULT_PLAYBACK, &fmt, NULL, NULL);
    if (wave && !SDL_SetAudioStreamGain(wave, dos_config()->volume / 100.0f))
        SDL_Log("Cannot set output volume: %s", SDL_GetError());
    if (!wave || !SDL_ResumeAudioStreamDevice(wave))
        SDL_Log("Audio unavailable: %s", SDL_GetError());
}

static void audio_close(void) {
    if (wave) {
        SDL_DestroyAudioStream(wave);
        wave = NULL;
    }
}

static uint8_t dma_byte(void) {
#ifdef DOS_DMA_24BIT
    return dma_read(dsp.page + dsp.addr);
#else
    return memory[dsp.page + dsp.addr];
#endif
}

static void dma_advance(void) {
    dsp.addr = (dsp.addr + 1) & 65535;
    if (!--dsp.remaining)
        dsp.irq = 1;
}

static void dsp_command(unsigned v) {
    if (!dsp.command) {
        switch (v) {
#ifdef DOS_DIRECT_DAC
        case 0xd3:
            dsp.hold = 0;
            break;
        case 0x10:
            dsp.command = v;
            break;
#endif
        case 0xd0:
            dsp.remaining = 0;
            break;
        case 0xe1:
            dsp.reply = 0x0504; // DSP version 4.05, major byte first.
            dsp.replies = 2;
            break;
        case 0xe8:
            dsp_reply((uint8_t)dsp.test);
            break;
        case 0x38:
        case 0x40:
        case 0x14:
        case 0x74:
        case 0x75:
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
#ifdef DOS_DIRECT_DAC
    case 0x10:
        // Hold the unsigned DAC sample until the next IRQ write. Bound the
        // final hold to avoid a DC offset when the driver restores the PIT.
        dsp.direct = ((int)v - 128) * 160;
        dsp.hold = rate / 1000;
        pcm_count++;
        break;
#endif
    case 0x38:
        dos_midi_write_data((uint8_t)v);
        break;
    case 0xe0:
        dsp_reply((uint8_t)(v ^ 255));
        break;
    case 0xe4:
        dsp.test = v;
        break;
    case 0x40:
        dsp.time_constant = v;
        break;
    case 0x14:
    case 0x74:
    case 0x75:
    case 0x80:
        if (!dsp.byte) {
            dsp.length = v;
            dsp.byte = 1;
            return;
        }
        dsp.remaining = dsp.length + (v << 8) + 1;
        dsp.silent = dsp.command == 0x80;
        dsp.adpcm = dsp.command == 0x74 || dsp.command == 0x75;
        dsp.fraction = 0;
        LOG("%s %05x %u\n", dsp.adpcm ? "ADPCM4" : "PCM", dsp.page + dsp.addr, dsp.remaining);
        if (dsp.adpcm) {
            // 75h includes the predictor in the byte count. 74h continues it.
            if (dsp.command == 0x75) {
                sb_adpcm4_start(&dsp.decoder, dma_byte());
                dma_advance();
            } else
                sb_adpcm4_start(&dsp.decoder, -1);
            if (dsp.remaining)
                sb_adpcm4_next(&dsp.decoder, dma_byte());
        }
        break;
    }
    dsp.command = 0;
}

// The Sound Blaster aliases both OPL banks at base+0..3 and AdLib at base+8..9.
static unsigned sound_port(unsigned p) {
    if (p >= 0x220 && p <= 0x28f) {
        if ((p & 31) < 4)
            return 0x388 + (p & 3);
        if ((p & 14) == 8)
            return 0x388 + (p & 1);
    }
    return p;
}

static void sound_write(unsigned p, uint8_t v) {
    p = sound_port(p);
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
    case 0x330:
        dos_midi_write_data(v);
        break;
    case 0x331:
        dos_midi_write_cmd(v);
        break;
    case 0x388:
    case 0x38a:
        opl_index = v | ((p & 2) << 7);
        break;
    case 0x389:
    case 0x38b:
        if (opl_index == 4) {
            opl_status = 0;
            if (!(v & 0x80)) {
                if ((v & 1) && !(v & 0x40))
                    opl_status |= 0xc0;
                if ((v & 2) && !(v & 0x20))
                    opl_status |= 0xa0;
            }
        }
        dos_opl_write(OPL_GAME, opl_index, v);
        opl_count++;
        break;
    default:
        if (p < 0x210 || p > 0x28f)
            break;
        if ((p & 15) == 6) {
#ifdef DOS_DIRECT_DAC
            dsp.hold = 0;
#endif
            dsp.command = 0;
            dsp_reply(0xaa);
            dsp.remaining = dsp.irq = 0;
        }
        if ((p & 15) == 12)
            dsp_command(v);
    }
}

static int sound_read(unsigned p) {
    p = sound_port(p);
    if (p == 0x388)
        return opl_status;
#ifdef DOS_REQUIRE_MPU
    // Some drivers wait indefinitely for UART mode even with sound muted.
    if (mpu_present && (p == 0x330 || p == 0x331) && dos_midi_read_status() == 0xff)
        return p == 0x330 ? 0xfe : 0;
#endif
    if (p == 0x330)
        return dos_midi_read_data();
    if (p == 0x331)
        return dos_midi_read_status();
    if (p == 3) {
        unsigned n = (dsp.remaining - 1) >> (dsp.flip * 8);
        dsp.flip ^= 1;
        return n & 255;
    }
    if (p >= 0x210 && p <= 0x28f) {
        if ((p & 15) == 14)
            return dsp.replies ? 0x80 : 0;
        if ((p & 15) == 10 && dsp.replies) {
            int value = dsp.reply & 255;
            dsp.reply >>= 8;
            --dsp.replies;
            return value;
        }
    }
    return 0;
}

static void audio_advance(unsigned us) {
    static unsigned clock, frame;
    clock += us * rate;
    while (clock >= 1000000) {
        clock -= 1000000;
        int l, r;
        dos_opl_frame(OPL_GAME, &l, &r);
        dos_midi_mix(&l, &r);
#ifdef DOS_DIRECT_DAC
        if (dsp.hold) {
            --dsp.hold;
            l += dsp.direct;
            r += dsp.direct;
        }
#endif
#ifdef DOS_CD_AUDIO
        cd_mix(rate, &l, &r);
#endif
        if (dsp.remaining) {
            if (!dsp.silent) {
                int pcm = ((dsp.adpcm ? dsp.decoder.sample : dma_byte()) - 128) * 160;
                l += pcm;
                r += pcm;
                pcm_count++;
            }
            dsp.fraction += 1000000.0 / (rate * (256 - dsp.time_constant));
            while (dsp.fraction >= 1 && dsp.remaining) {
                dsp.fraction -= 1;
                // Each compressed byte lasts two sample periods, high nibble first.
                if (!dsp.adpcm || !dsp.decoder.pending)
                    dma_advance();
                if (dsp.adpcm && dsp.remaining)
                    sb_adpcm4_next(&dsp.decoder, dsp.decoder.pending ? 0 : dma_byte());
            }
        }
#ifdef DOS_PCM_MIX
        DOS_PCM_MIX(&l, &r);
#endif
        l = SDL_clamp(l, -32768, 32767);
        r = SDL_clamp(r, -32768, 32767);
        unsigned p = (unsigned)SDL_max(abs(l), abs(r));
        if (p > peak)
            peak = p;
        if (!wave)
            continue;
        samples[frame * 2] = (short)l;
        samples[frame * 2 + 1] = (short)r;
        if (++frame == BLOCK) {
            if (SDL_GetAudioStreamQueued(wave) < (int)sizeof samples * BUFFERS)
                SDL_PutAudioStreamData(wave, samples, sizeof samples);
            frame = 0;
        }
    }
}
