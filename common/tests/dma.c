// Run the shared mixer with a recording DMA bus and no audio device.
#include <stdio.h>
#include <stdlib.h>
#include "midi.h"
#include "opl.h"

static bool headless = true;
static unsigned reads, last;
static uint8_t dma_read(unsigned addr) {
    ++reads;
    last = addr;
    return 128;
}

#define DOS_DMA_24BIT
#define DOS_DSP_E2
#define MEM_SIZE 256
static uint8_t memory[MEM_SIZE];
#define LOG(...) ((void)0)
#include "sound.h"

#define CHECK(test)                                                                                \
    do {                                                                                           \
        if (!(test)) {                                                                             \
            fprintf(stderr, "DMA test failed at line %d: %s\n", __LINE__, #test);                   \
            return 1;                                                                              \
        }                                                                                          \
    } while (0)

static void channel(unsigned addr, unsigned size, bool repeat) {
    sound_write(0x0a, 5);
    sound_write(0x0c, 0);
    sound_write(0x0b, repeat ? 0x59 : 0x49);
    sound_write(0x83, addr >> 16);
    sound_write(2, addr);
    sound_write(2, addr >> 8);
    sound_write(3, size - 1);
    sound_write(3, (size - 1) >> 8);
}

static void block(unsigned cmd, unsigned size) {
    sound_write(0x22c, cmd);
    sound_write(0x22c, size - 1);
    sound_write(0x22c, (size - 1) >> 8);
}

int test_dma(void) {
    rate = 10000; // One mixer frame and one DSP sample per 100 us.
    sound_write(0x22c, 0x40);
    sound_write(0x22c, 156);
    block(0x48, 0xd041); // Neither 40h nor D0h is a command here.
    block(0x14, 8);
    channel(0x12fffe, 4, false);
    sound_write(0x0a, 1);
    audio_advance(200);
    CHECK(reads == 2 && last == 0x12ffff);
    sound_write(0x0a, 5);
    sound_write(0x0a, 2); // A different channel cannot resume this one.
    audio_advance(1000);
    CHECK(reads == 2 && !dsp.irq && sound_read(3) == 1 && sound_read(3) == 0);
    sound_write(0x0e, 0);
    audio_advance(1000);
    CHECK(reads == 4 && last == 0x120001 && !dsp.irq);

    // Replacing the buffer must not start it before a new play command.
    channel(0x100, 2, true);
    sound_write(0x0a, 1);
    audio_advance(100);
    CHECK(reads == 4);
    block(0x14, 3);
    audio_advance(200);
    CHECK(last == 0x101 && !dsp.irq);
    sound_write(0x22c, 0xd0);
    audio_advance(200);
    CHECK(reads == 6);
    sound_write(0x22c, 0xd4);
    audio_advance(100);
    CHECK(last == 0x100 && reads == 7 && dsp.irq);

    // Even the ADPCM predictor has to wait for DMA. Timed silence does not.
    dsp.irq = 0;
    channel(0x200, 2, false);
    block(0x75, 2);
    audio_advance(300);
    CHECK(reads == 7 && !dsp.irq);
    sound_write(0x0f, 0);
    audio_advance(200);
    CHECK(reads == 9 && last == 0x201 && dsp.irq);
    dsp.irq = 0;
    block(0x80, 2);
    audio_advance(200);
    CHECK(reads == 9 && dsp.irq && pcm_count == 9);

    // DSP identification writes two bytes in succession and stops at terminal count.
    for (int i = 0; i < 2; ++i) {
        sound_write(0x226, 1);
        sound_write(0x226, 0);
        channel(0x20, 2, false);
        sound_write(0x0b, 0x45);
        sound_write(0x0a, 1);
        sound_write(0x22c, 0xe2);
        sound_write(0x22c, 6);
        CHECK(memory[0x20] == 0x3a && !dma.masked);
        sound_write(0x22c, 0xe2);
        sound_write(0x22c, 0x6b);
        CHECK(memory[0x21] == 8 && dma.masked && dsp.addr == 0x22);
    }
    return 0;
}
