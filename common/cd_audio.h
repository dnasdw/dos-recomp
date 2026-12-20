// CUE sheets with a separate file per track. All positions
// below are HSG sectors (75/s), except for the decoder's stereo frames.
#ifndef DOS_FIRST_AUDIO_TRACK
#define DOS_FIRST_AUDIO_TRACK 2
#endif
#define STB_VORBIS_HEADER_ONLY
#include "stb_vorbis.c"

enum { CD_SAMPLES = 588, CD_RATE = 44100 };
static struct {
    char path[64];
    unsigned start, end;
} cd_tracks[100];
static unsigned cd_last;
static struct {
    stb_vorbis *decoder;
    void *file;
    unsigned track, position, limit, fraction;
    int used, count;
    short pcm[2048][2], current[2], next[2];
} cd_audio;

static void cd_stop(void) {
    if (cd_audio.decoder)
        stb_vorbis_close(cd_audio.decoder);
    SDL_free(cd_audio.file);
    cd_audio.decoder = NULL;
    cd_audio.file = NULL;
}

static void cd_decode_track(unsigned n) {
    cd_stop();
    const char *path = cd_tracks[n].path;
    SDL_IOStream *in = game_file(path, "rb");
    size_t size;
    cd_audio.file = in ? SDL_LoadFile_IO(in, &size, true) : NULL;
    if (!cd_audio.file || size > INT_MAX)
        fail("Cannot read CD track %s", path);
    cd_audio.decoder = stb_vorbis_open_memory(cd_audio.file, (int)size, NULL, NULL);
    if (!cd_audio.decoder)
        fail("Invalid Ogg Vorbis track %s", path);
    stb_vorbis_info info = stb_vorbis_get_info(cd_audio.decoder);
    if (info.sample_rate != CD_RATE || info.channels != 2)
        fail("Expected stereo 44100 Hz audio in %s", path);
    cd_audio.used = cd_audio.count = 0;
    cd_audio.track = n;
}

static void cd_mount_cue(SDL_IOStream *in, const char *path) {
    size_t size;
    char *text = SDL_LoadFile_IO(in, &size, false);
    if (!text || !size || memchr(text, 0, size))
        fail("Cannot read CUE sheet %s", path);
    const char *slash = strrchr(path, '/');
    int prefix = slash ? (int)(slash + 1 - path) : 0;
    char name[64], type[32], *context;
    enum { FILE_LINE, TRACK_LINE, INDEX_LINE } expected = FILE_LINE;
    unsigned gap = 0;
    for (char *line = SDL_strtok_r(text, "\r\n", &context); line;
         line = SDL_strtok_r(NULL, "\r\n", &context)) {
        while (SDL_isspace(*line))
            ++line;
        size_t len = strlen(line);
        while (len && SDL_isspace(line[len - 1]))
            line[--len] = 0;
        if (!*line || !SDL_strncasecmp(line, "REM ", 4))
            continue;
        unsigned n, m, s, f;
        char extra;
        if (expected == FILE_LINE &&
            sscanf(line, "FILE \"%63[^\"]\" %31s %c", name, type, &extra) == 2) {
            // Some rippers label Vorbis files MP3. Probe the content instead.
            if (strpbrk(name, "/\\:") || strstr(name, "..") || cd_last >= 99 ||
                prefix + strlen(name) >= sizeof cd_tracks[0].path)
                fail("Invalid CUE file name in %s", path);
            SDL_snprintf(cd_tracks[cd_last + 1].path, sizeof cd_tracks[0].path, "%.*s%s", prefix,
                         path, name);
            expected = TRACK_LINE;
        } else if (expected == FILE_LINE && cd_last &&
                   sscanf(line, "POSTGAP %2u:%2u:%2u %c", &m, &s, &f, &extra) == 3 && s < 60 &&
                   f < 75) {
            cd_tracks[cd_last].end += (m * 60 + s) * 75 + f;
        } else if (expected == TRACK_LINE &&
                   sscanf(line, "TRACK %2u %31s %c", &n, type, &extra) == 2 && n == cd_last + 1 &&
                   !SDL_strcasecmp(type, n < DOS_FIRST_AUDIO_TRACK ? "MODE1/2048" : "AUDIO")) {
            expected = INDEX_LINE;
        } else if (expected == INDEX_LINE && cd_last && !gap &&
                   sscanf(line, "PREGAP %2u:%2u:%2u %c", &m, &s, &f, &extra) == 3 && s < 60 &&
                   f < 75) {
            gap = (m * 60 + s) * 75 + f;
        } else if (expected == INDEX_LINE &&
                   sscanf(line, "INDEX %2u %2u:%2u:%2u %c", &n, &m, &s, &f, &extra) == 4 &&
                   n == 1 && !m && !s && !f) {
            n = ++cd_last;
            unsigned sectors;
            if (n < DOS_FIRST_AUDIO_TRACK) {
                SDL_IOStream *iso = game_file(cd_tracks[n].path, "rb");
                if (!iso || !cd_mount(iso) || cd_size % CD_SECTOR)
                    fail("Cannot mount ISO 9660 data track %s", cd_tracks[n].path);
                SDL_CloseIO(iso);
                sectors = (unsigned)(cd_size / CD_SECTOR);
            } else {
                cd_decode_track(n);
                unsigned samples = stb_vorbis_stream_length_in_samples(cd_audio.decoder);
                if (!samples)
                    fail("Empty CD track %s", cd_tracks[n].path);
                sectors = 1 + (samples - 1) / CD_SAMPLES;
                cd_stop();
            }
            cd_tracks[n].start = cd_tracks[n - 1].end + gap;
            cd_tracks[n].end = cd_tracks[n].start + sectors;
            if (cd_tracks[n].end >= 100 * 60 * 75 - 150)
                fail("CUE exceeds 99 minutes");
            gap = 0;
            expected = FILE_LINE;
        } else
            fail("Unsupported CUE line in %s: %.80s", path, line);
    }
    SDL_free(text);
    if (!cd_last || expected != FILE_LINE)
        fail("Incomplete CUE sheet %s", path);
    LOG("CD %u tracks, %u sectors\n", cd_last, cd_tracks[cd_last].end);
}

static void cd_sample(short *out) {
    if (cd_audio.used == cd_audio.count) {
        cd_audio.used = 0;
        cd_audio.count = stb_vorbis_get_samples_short_interleaved(
            cd_audio.decoder, 2, cd_audio.pcm[0], SDL_arraysize(cd_audio.pcm) * 2);
    }
    if (cd_audio.count)
        memcpy(out, cd_audio.pcm[cd_audio.used++], sizeof cd_audio.current);
    else
        out[0] = out[1] = 0;
}

static bool cd_play(unsigned start, unsigned length) {
    unsigned end = cd_tracks[cd_last].end;
    if (!length || start >= end || length > end - start)
        return false;
    unsigned n = DOS_FIRST_AUDIO_TRACK;
    while (n <= cd_last && cd_tracks[n].end <= start)
        ++n;
    if (n > cd_last || start < cd_tracks[n].start)
        return false;
    cd_decode_track(n);
    unsigned offset = (start - cd_tracks[n].start) * CD_SAMPLES;
    if (offset && !stb_vorbis_seek(cd_audio.decoder, offset)) {
        cd_stop();
        return false;
    }
    cd_audio.position = start * CD_SAMPLES;
    cd_audio.limit = (start + length) * CD_SAMPLES;
    cd_audio.fraction = 0;
    cd_sample(cd_audio.current);
    cd_sample(cd_audio.next);
    LOG("CD play %u at %u length %u\n", n, start, length);
    return true;
}

static void cd_mix(unsigned rate, int *left, int *right) {
    if (!cd_audio.decoder)
        return;
    // Interpolate at the native OPL output rate, using the same clock in replays.
    if (cd_audio.position >= cd_tracks[cd_audio.track].start * CD_SAMPLES) {
        int *channels[] = {left, right};
        for (int i = 0; i < 2; ++i) {
            int a = cd_audio.current[i], b = cd_audio.next[i];
            *channels[i] += a + (int64_t)(b - a) * cd_audio.fraction / rate;
        }
    }
    cd_audio.fraction += CD_RATE;
    while (cd_audio.fraction >= rate) {
        cd_audio.fraction -= rate;
        ++cd_audio.position;
        if (cd_audio.position == cd_audio.limit) {
            cd_stop();
            break;
        }
        if (cd_audio.position == cd_tracks[cd_audio.track].end * CD_SAMPLES)
            cd_decode_track(cd_audio.track + 1);
        unsigned start = cd_tracks[cd_audio.track].start * CD_SAMPLES;
        if (cd_audio.position < start)
            continue;
        if (cd_audio.position == start)
            cd_sample(cd_audio.next);
        memcpy(cd_audio.current, cd_audio.next, sizeof cd_audio.current);
        cd_sample(cd_audio.next);
    }
}

static uint32_t cd_msf(unsigned sector) {
    unsigned frames = sector + 150; // Absolute MSF includes the lead-in.
    return (frames / 4500 << 16) | (frames / 75 % 60 << 8) | (frames % 75);
}

static bool cd_ioctl(CPU *c, uint16_t seg, uint16_t off, unsigned size) {
    if (size < 2)
        return false;
    switch (mem_read8(c, seg, off)) {
    case 1: { // Current head position
        if (size < 6)
            return false;
        unsigned pos = cd_audio.position / CD_SAMPLES;
        mem_write32(c, seg, off + 2, mem_read8(c, seg, off + 1) ? cd_msf(pos) : pos);
        return true;
    }
    case 9: // Media unchanged
        mem_write8(c, seg, off + 1, 1);
        return true;
    case 10: // Disc information
        if (size < 7)
            return false;
        mem_write8(c, seg, off + 1, 1);
        mem_write8(c, seg, off + 2, cd_last);
        mem_write32(c, seg, off + 3, cd_msf(cd_tracks[cd_last].end));
        return true;
    case 11: { // Track information
        unsigned track = mem_read8(c, seg, off + 1);
        if (size < 7 || !track || track > cd_last)
            return false;
        mem_write32(c, seg, off + 2, cd_msf(cd_tracks[track].start));
        mem_write8(c, seg, off + 6, track < DOS_FIRST_AUDIO_TRACK ? 0x40 : 0);
        return true;
    }
    }
    return false;
}

static void cd_request(CPU *c) {
    uint16_t s = c->es, p = c->bx;
    unsigned size = mem_read8(c, s, p);
    bool ok = false;
    if (c->cx == 3 && size >= 13) {
        switch (mem_read8(c, s, p + 2)) {
        case 3:
            if (size >= 20)
                ok = cd_ioctl(c, mem_read16(c, s, p + 16), mem_read16(c, s, p + 14),
                              mem_read16(c, s, p + 18));
            break;
        case 0x84:
            if (size >= 22 && !mem_read8(c, s, p + 13))
                ok = cd_play(mem_read32(c, s, p + 14), mem_read32(c, s, p + 18));
            break;
        case 0x85:
            cd_stop();
            ok = true;
            break;
        }
    }
    mem_write16(c, s, p + 3, !ok ? 0x8103 : cd_audio.decoder ? 0x300 : 0x100);
}
