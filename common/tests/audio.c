// Exercise the same ports as the DOS drivers, without any external MIDI data.
#include <stdio.h>
#include <stdlib.h>
#include "host.h"
#include "dos32/sb_adpcm.h"
#include "midi.h"
#include "opl.h"

#define CHECK(expr)                                                                                \
    do {                                                                                           \
        if (!(expr)) {                                                                             \
            fprintf(stderr, "Audio test failed at line %d: %s\n", __LINE__, #expr);                \
            return 1;                                                                              \
        }                                                                                          \
    } while (0)

static void send(uint8_t byte) { port_out8(NULL, 0x330, byte); }

static void send_bytes(const uint8_t *bytes, unsigned count) {
    for (unsigned i = 0; i < count; ++i)
        send(bytes[i]);
}

static void message(uint8_t status, uint8_t a, uint8_t b) {
    send(status);
    send(a);
    send(b);
}

static int peak(unsigned frames) {
    int max = 0;
    while (frames--) {
        int l = 0, r = 0;
        dos_midi_mix(&l, &r);
        if (abs(l) > max)
            max = abs(l);
        if (abs(r) > max)
            max = abs(r);
    }
    return max;
}

static void master_volume(uint8_t value) {
    const uint8_t data[] = {0xf0, 0x7f, 0x7f, 4, 1, value, value, 0xf7};
    send_bytes(data, sizeof data);
}

int test_dma(void);

int main(void) {
    unsigned rate = dos_opl_init(OPL_GAME);
    dos_midi_init(false);
    CHECK(test_dma() == 0);
    message(0x90, 60, 127);
    CHECK(dos_midi_count() == 0 && peak(64) == 0);
    CHECK(port_in8(NULL, 0x331) == 0xff);
    CHECK(port_in8(NULL, 0x330) == 0xff);

    port_out8(NULL, 0x226, 1);
    port_out8(NULL, 0x226, 0);
    CHECK(port_in8(NULL, 0x22e) == 0x80);
    CHECK(port_in8(NULL, 0x22a) == 0xaa);
    port_out8(NULL, 0x22c, 0xe1);
    CHECK(port_in8(NULL, 0x22a) == 4);
    CHECK(port_in8(NULL, 0x22e) == 0x80);
    CHECK(port_in8(NULL, 0x22a) == 5);
    CHECK(port_in8(NULL, 0x22e) == 0);

    // Rising and falling step sizes, signed deltas and saturation at both rails.
    sb_adpcm4 decoder;
    sb_adpcm4_start(&decoder, 128);
    const uint8_t codes[] = {0x45, 0x67, 0x77, 0xff, 0xff, 0xf0, 0x80, 0x00};
    const uint8_t levels[] = {132, 137, 150, 180, 240, 255, 195, 135, 75, 15, 0, 4, 2, 3, 3, 3};
    for (unsigned i = 0; i < sizeof codes; ++i) {
        CHECK(sb_adpcm4_next(&decoder, codes[i]) == levels[2 * i]);
        CHECK(sb_adpcm4_next(&decoder, 0) == levels[2 * i + 1]);
    }

    port_out16(NULL, 0x228, 0x2104);
    CHECK(port_in8(NULL, 0x388) == 0xc0);
    port_out16(NULL, 0x388, 0x8004);
    CHECK(port_in8(NULL, 0x220) == 0);

    dos_midi_init(true);
    port_out8(NULL, 0x331, 0xff);
    port_out8(NULL, 0x331, 0x3f);
    CHECK(port_in8(NULL, 0x331) == 0);
    CHECK(port_in8(NULL, 0x330) == 0xfe);
    CHECK(port_in8(NULL, 0x330) == 0xfe);
    CHECK(port_in8(NULL, 0x331) == 0x80);

    // Send a program change via the Sound Blaster, then play it over MPU-401.
    const uint8_t program[] = {0xc0, 48}; // Sustained strings
    for (unsigned i = 0; i < sizeof program; ++i) {
        port_out8(NULL, 0x22c, 0x38);
        port_out8(NULL, 0x22c, program[i]);
    }
    send(0x90);
    send(64);
    send(0xf8); // Real-time clock must not interrupt the note.
    send(110);
    CHECK(dos_midi_count() == 2 && peak(rate / 2) > 100);
    send(64); // Running status, zero velocity releases the note.
    send(0);
    CHECK(dos_midi_count() == 3);
    peak(rate * 2);
    CHECK(peak(4096) < 16);

    send(0xf0);
    for (int n = 0; n < 2048; ++n)
        send(1);
    send(0xf7);
    send(60);
    send(127);
    CHECK(dos_midi_count() == 3); // No truncated SysEx or stale running status.

    send(0x90);
    send(64);
    send(0xff); // System Reset cancels the partial note and running status.
    send(110);
    CHECK(dos_midi_count() == 3 && peak(4096) == 0);
    send(0xc0);
    send(48);
    message(0xb0, 64, 127);
    message(0x90, 64, 110);
    CHECK(peak(rate / 2) > 100);
    message(0x80, 64, 0);
    peak(rate * 2);
    CHECK(peak(4096) > 100);
    master_volume(0);
    CHECK(peak(4096) == 0);
    master_volume(127);
    CHECK(peak(4096) > 100);
    message(0xb0, 64, 0);
    peak(rate * 2);
    CHECK(peak(4096) < 16);

    // Reuse the oldest held voice for the same key. Its late Note Off belongs
    // to the stolen note, so the replacement must keep sounding.
    message(0x90, 64, 110);
    for (int i = 0; i < 17; ++i)
        message(0x91, 48 + i, 100);
    message(0x90, 64, 110);
    message(0xb1, 120, 0);
    message(0x80, 64, 0);
    peak(rate * 2);
    CHECK(peak(4096) > 100);
    message(0x80, 64, 0);
    peak(rate * 2);
    CHECK(peak(4096) < 16);

    // All Notes Off honors the pedal. Reset All Controllers releases it.
    message(0xb0, 64, 127);
    message(0x90, 64, 110);
    message(0xb0, 123, 0);
    peak(rate * 2);
    CHECK(peak(4096) > 100);
    message(0xb0, 121, 0);
    peak(rate * 2);
    CHECK(peak(4096) < 16);

    // Only a complete GS Reset with a valid checksum should stop playback.
    message(0x90, 64, 110);
    uint8_t gs[] = {0xf0, 0x41, 0x10, 0x42, 0x12, 0x40, 0, 0x7f, 0, 0, 0xf7};
    send_bytes(gs, sizeof gs);
    CHECK(peak(rate / 2) > 100);
    gs[9] = 0x41;
    send_bytes(gs, sizeof gs);
    CHECK(peak(4096) == 0);

    // Check all GM programs, including slow attacks, and the standard percussion keys.
    for (int i = 0; i < 128; ++i) {
        port_out8(NULL, 0x331, 0xff);
        send(0xc0);
        send(i);
        message(0x90, 64, 110);
        unsigned frames = 0;
        while (frames < rate && peak(1024) < 16)
            frames += 1024;
        CHECK(frames < rate);
    }
    for (int i = 35; i <= 81; ++i) {
        port_out8(NULL, 0x331, 0xff);
        message(0x99, i, 110);
        CHECK(peak(4096) > 16);
    }

    // Fill both banks, steal voices and verify that the native FM chip stayed silent.
    for (int i = 0; i < 24; ++i)
        message(0x90, 48 + i, 100);
    CHECK(peak(4096) > 100);
    for (int i = 0; i < 4096; ++i) {
        int l, r;
        dos_opl_frame(OPL_GAME, &l, &r);
        CHECK(abs(l) < 16 && abs(r) < 16);
    }
    message(0xb0, 120, 0);
    message(0xb9, 120, 0);
    peak(4096);
    CHECK(peak(4096) < 16);
    message(0x90, 60, 127);
    CHECK(peak(4096) > 100);
    // Leave a sustained AdLib tone on channel zero across a MIDI reset.
    port_out16(NULL, 0x388, 0x2123); // Carrier, sustain, 1x multiplier
    port_out16(NULL, 0x388, 0x3f40); // Mute modulator
    port_out16(NULL, 0x388, 0xf063); // Fast attack
    port_out16(NULL, 0x388, 0x44a0);
    port_out16(NULL, 0x388, 0x32b0); // A4, key on
    const uint8_t reset[] = {0xf0, 0x7e, 0x7f, 0x09, 0x01, 0xf7};
    send_bytes(reset, sizeof reset);
    CHECK(peak(4096) == 0);
    int game_peak = 0;
    for (int i = 0; i < 4096; ++i) {
        int l, r;
        dos_opl_frame(OPL_GAME, &l, &r);
        if (abs(l) > game_peak)
            game_peak = abs(l);
    }
    CHECK(game_peak > 100);
    dos_midi_init(false);
    CHECK(port_in8(NULL, 0x331) == 0xff);
    puts("Verified Sound Blaster, OPL, MPU-401 and built-in FM MIDI synthesis");
    return 0;
}
