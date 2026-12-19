#include "port.h"
#include "host.h"
#include "midi.h"
#include "opl.h"
#include <limits.h>
#include <stdlib.h>

static bool headless;
static unsigned first_track, last_track, track_count;
#define LOG(...) do { if (getenv("SHK3_LOG")) fprintf(stderr, __VA_ARGS__); } while (0)
#define DOS_CD_AUDIO

#define memory (dos32_mem(0))
#include "cdrom.h"
static void dma_wrap(int *left, int *right);
#define DOS_PCM_MIX dma_wrap
#include "sound.h"

// The guest programs DMA channel 1 in auto-initialize mode. The DSP
// requests 65536 bytes but the 8237 repeatedly plays the much smaller
// mixing buffer. The guest mixer reads the remaining count at port 3.
static unsigned start, count;
static void dma_wrap(int *left, int *right) {
    if (count && dsp.addr == ((start + count) & 65535))
        dsp.addr = start;
}

SDL_IOStream *disc_file(const char *name) { return cd_open(name); }

void port_out8(CPU *c, uint16_t p, uint8_t v) { sound_write(p, v); }
void port_out16(CPU *c, uint16_t p, uint16_t v) {
    sound_write(p, v);
    sound_write(p + 1, v >> 8);
}
uint8_t port_in8(CPU *c, uint16_t p) { return sound_read(p); }

static void play(int track, uint32_t offset, uint32_t count) {
    if (track <= 1 || track > cd_last) {
        cd_stop();
        return;
    }
    if (cd_play(cd_tracks[track].start + offset, count)) {
        if (!track_count)
            first_track = track;
        last_track = track;
        ++track_count;
    }
}

static unsigned mounted;
// Open ISO file streams refer to the mounted image. Keep both images alive
// until all DOS handles have closed, even across repeated media changes.
static struct Disc {
    uint8_t *image;
    size_t size;
    const uint8_t *root;
    unsigned last;
    unsigned char tracks[sizeof cd_tracks];
} discs[2];

void select_disc(unsigned n) {
    if (n < 1 || n > SDL_arraysize(discs))
        fail("Invalid disc %u", n);
    if (mounted == n)
        return;
    cd_stop();
    struct Disc *disc = &discs[n - 1];
    if (!disc->image) {
        const char *path = n == 1 ? "CD/SHK3_1.cue" : "CD/SHK3_2.cue";
        SDL_IOStream *cue = game_file(path, "rb");
        if (!cue)
            fail("Cannot open %s", path);
        cd_last = 0;
        cd_mount_cue(cue, path);
        SDL_CloseIO(cue);
        disc->image = cd_image;
        disc->size = cd_size;
        disc->root = cd_root;
        disc->last = cd_last;
        memcpy(disc->tracks, cd_tracks, sizeof cd_tracks);
    } else {
        cd_image = disc->image;
        cd_size = disc->size;
        cd_root = disc->root;
        cd_last = disc->last;
        memcpy(cd_tracks, disc->tracks, sizeof cd_tracks);
    }
    mounted = n;
    uint32_t sectors[100];
    for (unsigned i = 1; i <= cd_last; ++i)
        sectors[i - 1] = i < cd_last ? cd_tracks[i + 1].start - cd_tracks[i].start
                                     : cd_tracks[i].end - cd_tracks[i].start;
    dos32_cd_tracks(cd_last, sectors);
    dos32_cd_play = play;
}

static int sb_read(uint32_t port, uint8_t *v) {
    if (port != 3 && (port < 0x220 || port > 0x22f))
        return 0;
    if (port == 3 && count) {
        *v = (count - 1 - ((dsp.addr - start) & 65535)) >> (8 * dsp.flip);
        dsp.flip ^= 1;
    } else
        *v = sound_read(port);
    return 1;
}

static int sb_write(uint32_t port, uint8_t v) {
    if (port == 3) {
        if (!dsp.flip)
            count = v;
        else {
            count += (v << 8) + 1;
            start = dsp.addr;
        }
        dsp.flip ^= 1;
        return 1;
    }
    if (port == 0x0a || port == 0x0b)
        return 1;
    if (port != 2 && port != 0x0c && port != 0x83 && (port < 0x220 || port > 0x22f))
        return 0;
    sound_write(port, v);
    return 1;
}

static void sb_poll(void) {
    if (dsp.irq && dos32_irq(7))
        dsp.irq = 0;
}

void start_audio(bool replay) {
    dos32_port_in = sb_read;
    dos32_port_out = sb_write;
    dos32_on_poll = sb_poll;
    headless = replay;
    rate = dos_opl_init(OPL_GAME);
    dos_midi_init(true);
    select_disc(1);
    audio_open();
}

void mix_frame(void) {
    static unsigned remainder;
    remainder += 1000000;
    audio_advance(remainder / 70);
    remainder %= 70;
}

void end_audio(FILE *trace) {
    if (trace)
        fprintf(trace, "audio peak=%u pcm=%u midi=%u plays=%u track=%u first=%u mounted=%u\n",
                peak, pcm_count, dos_midi_count(), track_count, last_track, first_track, mounted);
    audio_close();
    cd_stop();
    SDL_free(discs[0].image);
    SDL_free(discs[1].image);
}
