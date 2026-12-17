// Exercise the same ports as the DOS drivers with FluidLite's bundled test instruments.
#include <stdio.h>
#include <stdlib.h>
#include "host.h"
#include "midi.h"
#include "opl.h"

#define CHECK(expr)                                                                                \
    do {                                                                                           \
        if (!(expr)) {                                                                             \
            fprintf(stderr, "Audio test failed: %s\n", #expr);                                     \
            return 1;                                                                              \
        }                                                                                          \
    } while (0)

static void send(uint8_t byte) { port_out8(NULL, 0x330, byte); }

int main(void) {
    unsigned rate = dos_opl_init();
    CHECK(dos_midi_init(rate, NULL, true));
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

    port_out16(NULL, 0x228, 0x2104);
    CHECK(port_in8(NULL, 0x388) == 0xc0);
    port_out16(NULL, 0x388, 0x8004);
    CHECK(port_in8(NULL, 0x220) == 0);

    const char *fonts[] = {"Boomwhacker.sf2", "Boomwhacker.sf3"};
    for (unsigned i = 0; i < 2; ++i) {
        CHECK(dos_midi_init(rate, fonts[i], true));
        port_out8(NULL, 0x331, 0xff);
        port_out8(NULL, 0x331, 0x3f);
        CHECK(port_in8(NULL, 0x331) == 0);
        CHECK(port_in8(NULL, 0x330) == 0xfe);
        CHECK(port_in8(NULL, 0x330) == 0xfe);
        CHECK(port_in8(NULL, 0x331) == 0x80);

        send(0x90);
        send(60);
        send(0xf8); // Real-time clock must not interrupt the note.
        send(127);
        CHECK(dos_midi_count() == 1);
        int peak = 0;
        for (int n = 0; n < 4096; ++n) {
            int l = 0, r = 0;
            dos_midi_mix(&l, &r);
            if (abs(l) > peak)
                peak = abs(l);
        }
        CHECK(peak > 16); // Ignore integer-output dither on silent channels.
        send(60);
        send(0);
        CHECK(dos_midi_count() == 2);

        send(0xf0);
        for (int n = 0; n < 2048; ++n)
            send(1);
        send(0xf7);
        send(60);
        send(127);
        CHECK(dos_midi_count() == 2); // No truncated SysEx or stale running status.

        const uint8_t program[] = {0xc0, 0};
        for (unsigned n = 0; n < sizeof program; ++n) {
            port_out8(NULL, 0x22c, 0x38);
            port_out8(NULL, 0x22c, program[n]);
        }
        CHECK(dos_midi_count() == 3);
        const uint8_t reset[] = {0xf0, 0x7e, 0x7f, 0x09, 0x01, 0xf7};
        for (unsigned n = 0; n < sizeof reset; ++n)
            send(reset[n]);
        CHECK(dos_midi_count() == 4);
        dos_midi_close();
        CHECK(port_in8(NULL, 0x331) == 0xff);
    }
    puts("Verified Sound Blaster, OPL and MPU-401 ports and SF2/SF3 playback");
    return 0;
}
