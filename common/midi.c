#include "midi.h"

#ifdef DOS_HAVE_FLUIDLITE
#include <SDL3/SDL.h>
#include <fluidlite.h>
#include <string.h>

#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <mmsystem.h>
#endif

enum { SYSEX_SIZE = 1024, RENDER_FRAMES = 64 };
static const float gain = 0.5f;
static struct {
    fluid_settings_t *settings;
    fluid_synth_t *synth;
#ifdef _WIN32
    HMIDIOUT win_out;
#endif
    bool uart;
    unsigned acks, events;
    uint8_t message[SYSEX_SIZE];
    unsigned used;
    int16_t samples[RENDER_FRAMES * 2];
    unsigned pos;
} midi;

// SDL handles UTF-8 paths on Windows and assets on Android. Keep all file
// operations on this side of the DLL boundary (separate C runtimes).
static void *sf_open(fluid_fileapi_t *api, const char *path) {
    (void)api;
    return SDL_IOFromFile(path, "rb");
}

static int sf_read(void *buf, int count, void *file) {
    return count >= 0 && SDL_ReadIO(file, buf, count) == (size_t)count ? 0 : -1;
}

static int sf_seek(void *file, long offset, int origin) {
    SDL_IOWhence whence = origin == SEEK_SET   ? SDL_IO_SEEK_SET
                          : origin == SEEK_CUR ? SDL_IO_SEEK_CUR
                                               : SDL_IO_SEEK_END;
    return SDL_SeekIO(file, offset, whence) < 0 ? -1 : 0;
}

static int sf_close(void *file) { return SDL_CloseIO(file) ? 0 : -1; }
static long sf_tell(void *file) { return (long)SDL_TellIO(file); }

static bool load_soundfont(unsigned rate, const char *path) {
    static fluid_fileapi_t files = {NULL, NULL, sf_open, sf_read, sf_seek, sf_close, sf_tell};
    fluid_set_default_fileapi(&files);
    midi.settings = new_fluid_settings();
    if (!midi.settings)
        return false;
    fluid_settings_setnum(midi.settings, "synth.sample-rate", rate);
    fluid_settings_setnum(midi.settings, "synth.gain", gain);
    fluid_settings_setint(midi.settings, "synth.polyphony", 128);
    midi.synth = new_fluid_synth(midi.settings);
    if (!midi.synth || fluid_synth_sfload(midi.synth, path, 1) < 0) {
        dos_midi_close();
        SDL_Log("MIDI: failed to load SoundFont %s", path);
        return false;
    }
    midi.pos = RENDER_FRAMES;
    SDL_Log("MIDI: loaded SoundFont %s", path);
    return true;
}

bool dos_midi_init(unsigned rate, const char *soundfont, bool headless) {
    dos_midi_close();
    if (soundfont)
        return load_soundfont(rate, soundfont);
    if (headless)
        return true;

    const char *env = SDL_getenv("DOS_SOUNDFONT");
    if (env && *env && load_soundfont(rate, env))
        return true;

    static const char *defaults[] = {"soundfont.sf2", "soundfont.sf3", "gm.sf2", "gm.sf3"};
#ifdef SDL_PLATFORM_ANDROID
    const char *base = "";
#else
    const char *base = SDL_GetBasePath();
#endif
    for (unsigned i = 0; base && i < SDL_arraysize(defaults); ++i) {
        char *path = NULL;
        if (SDL_asprintf(&path, "%s%s", base, defaults[i]) < 0)
            continue;
        // Android's relative paths can refer to internal storage or APK assets.
        SDL_IOStream *file = SDL_IOFromFile(path, "rb");
        bool loaded = file && SDL_CloseIO(file) && load_soundfont(rate, path);
        SDL_free(path);
        if (loaded)
            return true;
    }
#ifdef _WIN32
    if (midiOutOpen(&midi.win_out, MIDI_MAPPER, 0, 0, CALLBACK_NULL) == MMSYSERR_NOERROR)
        SDL_Log("MIDI: using Windows MIDI mapper");
#endif
    return true;
}

void dos_midi_close(void) {
    if (midi.synth)
        delete_fluid_synth(midi.synth);
    if (midi.settings)
        delete_fluid_settings(midi.settings);
#ifdef _WIN32
    if (midi.win_out) {
        midiOutReset(midi.win_out);
        midiOutClose(midi.win_out);
    }
#endif
    memset(&midi, 0, sizeof midi);
}

static bool active(void) {
#ifdef _WIN32
    if (midi.win_out)
        return true;
#endif
    return midi.synth != NULL;
}

static void reset_voices(void) {
    if (midi.synth) {
        fluid_synth_system_reset(midi.synth);
        fluid_synth_set_gain(midi.synth, gain);
        midi.pos = RENDER_FRAMES;
    }
#ifdef _WIN32
    if (midi.win_out)
        midiOutReset(midi.win_out);
#endif
}

static void dispatch_short(void) {
    midi.events++;
    uint8_t status = midi.message[0];
    int ch = status & 15;
    int a = midi.used > 1 ? midi.message[1] : 0;
    int b = midi.used > 2 ? midi.message[2] : 0;
#ifdef _WIN32
    if (midi.win_out) {
        midiOutShortMsg(midi.win_out, status | (a << 8) | (b << 16));
        return;
    }
#endif
    switch (status & 0xf0) {
    case 0x80: fluid_synth_noteoff(midi.synth, ch, a); break;
    case 0x90: fluid_synth_noteon(midi.synth, ch, a, b); break;
    case 0xa0: fluid_synth_key_pressure(midi.synth, ch, a, b); break;
    case 0xb0: fluid_synth_cc(midi.synth, ch, a, b); break;
    case 0xc0: fluid_synth_program_change(midi.synth, ch, a); break;
    case 0xd0: fluid_synth_channel_pressure(midi.synth, ch, a); break;
    case 0xe0: fluid_synth_pitch_bend(midi.synth, ch, a | (b << 7)); break;
    }
}

#ifdef _WIN32
static void win_sysex(void) {
    // WinMM owns both buffers until unprepare succeeds. Keep them alive even
    // if a device fails to return a message after reset.
    static MIDIHDR header;
    static uint8_t data[SYSEX_SIZE];
    if (header.dwFlags & MHDR_PREPARED)
        return;
    memcpy(data, midi.message, midi.used);
    memset(&header, 0, sizeof header);
    header.lpData = (LPSTR)data;
    header.dwBufferLength = midi.used;
    if (midiOutPrepareHeader(midi.win_out, &header, sizeof header) != MMSYSERR_NOERROR)
        return;
    if (midiOutLongMsg(midi.win_out, &header, sizeof header) == MMSYSERR_NOERROR) {
        DWORD start = GetTickCount();
        while (GetTickCount() - start < 1000) {
            if (midiOutUnprepareHeader(midi.win_out, &header, sizeof header) !=
                MIDIERR_STILLPLAYING)
                return;
            Sleep(1);
        }
        midiOutReset(midi.win_out);
    }
    midiOutUnprepareHeader(midi.win_out, &header, sizeof header);
}
#endif

static void dispatch_sysex(void) {
    midi.events++;
#ifdef _WIN32
    if (midi.win_out) {
        win_sysex();
        return;
    }
#endif
    const uint8_t *p = midi.message + 1;
    unsigned n = midi.used - 2;
    // GM System On, GS Reset and XG System On.
    if ((n == 4 && p[0] == 0x7e && p[1] == 0x7f && p[2] == 9 && p[3] == 1) ||
        (n == 9 && p[0] == 0x41 && p[2] == 0x42 && p[3] == 0x12 && p[4] == 0x40 && p[5] == 0 &&
         p[6] == 0x7f && p[7] == 0) ||
        (n == 7 && p[0] == 0x43 && p[2] == 0x4c && p[3] == 0 && p[4] == 0 && p[5] == 0x7e &&
         p[6] == 0)) {
        reset_voices();
    } else if (n == 6 && p[0] == 0x7f && p[1] == 0x7f && p[2] == 4 && p[3] == 1) {
        // Universal real-time master volume.
        fluid_synth_set_gain(midi.synth, gain * (p[4] | (p[5] << 7)) / 16383.0f);
    } else {
        fluid_synth_sysex(midi.synth, (const char *)p, n, NULL, NULL, NULL, 0);
    }
}

void dos_midi_write_cmd(uint8_t value) {
    if (!active())
        return;
    if (value == 0xff) {
        midi.uart = false;
        midi.used = 0;
        midi.acks = 1;
        reset_voices();
    } else if (value == 0x3f && !midi.uart) {
        midi.uart = true;
        midi.acks++;
    }
}

uint8_t dos_midi_read_data(void) {
    if (!midi.acks)
        return active() ? 0 : 0xff;
    midi.acks--;
    return 0xfe;
}

uint8_t dos_midi_read_status(void) {
    // Bit 7 is clear while an ACK is pending. Bit 6 is clear when writable.
    return active() ? (midi.acks ? 0 : 0x80) : 0xff;
}

void dos_midi_write_data(uint8_t value) {
    if (!active())
        return;
    // Real-time bytes may appear anywhere, including within SysEx.
    if (value >= 0xf8) {
        if (value == 0xff)
            reset_voices();
        return;
    }
    if (value == 0xf7 && midi.used && midi.message[0] == 0xf0) {
        midi.message[midi.used++] = value;
        dispatch_sysex();
        midi.used = 0;
        return;
    }
    if (value & 0x80)
        midi.used = 0; // A new status cancels any partial message.
    else if (!midi.used)
        return;
    midi.message[midi.used++] = value;
    uint8_t status = midi.message[0];
    if (status == 0xf0) {
        // Discard the entire message if there is no room for the terminator.
        if (midi.used == sizeof midi.message)
            midi.used = 0;
        return;
    }
    static const uint8_t channel_len[] = {3, 3, 3, 3, 2, 2, 3};
    static const uint8_t system_len[] = {0, 2, 3, 2, 0, 0, 1, 0};
    unsigned len = status < 0xf0 ? channel_len[(status >> 4) - 8] : system_len[status & 7];
    if (midi.used >= len) {
        if (len)
            dispatch_short();
        midi.used = status < 0xf0 ? 1 : 0; // Only channel messages allow running status.
    }
}

void dos_midi_mix(int *left, int *right) {
    if (!midi.synth)
        return;
    if (midi.pos == RENDER_FRAMES) {
        fluid_synth_write_s16(midi.synth, RENDER_FRAMES, midi.samples, 0, 2, midi.samples, 1, 2);
        midi.pos = 0;
    }
    *left += midi.samples[2 * midi.pos];
    *right += midi.samples[2 * midi.pos + 1];
    ++midi.pos;
}

unsigned dos_midi_count(void) { return midi.events; }

#else
bool dos_midi_init(unsigned rate, const char *soundfont, bool headless) { return !soundfont; }
void dos_midi_close(void) {}
void dos_midi_write_cmd(uint8_t value) {}
void dos_midi_write_data(uint8_t value) {}
uint8_t dos_midi_read_data(void) { return 0xff; }
uint8_t dos_midi_read_status(void) { return 0xff; }
void dos_midi_mix(int *left, int *right) {}
unsigned dos_midi_count(void) { return 0; }
#endif
