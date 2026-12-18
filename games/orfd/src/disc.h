// The DOS driver calls the MSCDEX device's strategy and interrupt entry
// points directly. Track positions include the lead-in in MSF format only.
#include "tracks.h"

static SDL_IOStream *disc;
static unsigned remaining, phase, sample_index;
static uint16_t sector[1176];

static void close_disc(void) {
    if (disc)
        SDL_CloseIO(disc);
    disc = NULL;
    remaining = 0;
}

static unsigned msf(unsigned lba) {
    unsigned frames = lba + 150;
    return (frames / 4500 << 16) | (frames / 75 % 60 << 8) | (frames % 75);
}

static void mix_disc(unsigned rate, int *left, int *right) {
    if (!remaining)
        return;
    if (sample_index == 588) {
        if (SDL_ReadIO(disc, sector, sizeof sector) != sizeof sector)
            fail("Short CD audio read");
        sample_index = 0;
    }
    *left += (int16_t)SDL_Swap16LE(sector[2 * sample_index]);
    *right += (int16_t)SDL_Swap16LE(sector[2 * sample_index + 1]);
    phase += 44100;
    if (phase >= rate) {
        phase -= rate;
        ++sample_index;
        --remaining;
    }
}

static void disc_request(CPU *c, uint16_t seg, uint16_t at) {
    unsigned command = mem_read8(c, seg, at + 2);
    unsigned last = SDL_arraysize(tracks) - 1;
    if (command == 3) {
        uint16_t off = mem_read16(c, seg, at + 14), buf = mem_read16(c, seg, at + 16);
        unsigned op = mem_read8(c, buf, off);
        if (op == 6) {
            mem_write32(c, buf, off + 1, 0x10);
        } else if (op == 10) {
            mem_write8(c, buf, off + 1, 1);
            mem_write8(c, buf, off + 2, last);
            mem_write32(c, buf, off + 3, msf(tracks[last]));
        } else if (op == 11) {
            unsigned n = mem_read8(c, buf, off + 1);
            if (!n || n > last)
                fail("Invalid CD track %u", n);
            mem_write32(c, buf, off + 2, msf(tracks[n - 1]));
            mem_write8(c, buf, off + 6, n == 1 ? 0x40 : 0);
        } else
            fail("Unknown CD status request %u", op);
    } else if (command == 0x84) {
        unsigned start = mem_read32(c, seg, at + 14), length = mem_read32(c, seg, at + 18);
        if (start < tracks[1] || start >= tracks[last] || length > tracks[last] - start ||
            SDL_SeekIO(disc, (Sint64)start * 2352, SDL_IO_SEEK_SET) < 0)
            fail("Invalid CD playback %u + %u", start, length);
        LOG("CD play %u + %u\n", start, length);
        phase = 0;
        remaining = length * 588;
        sample_index = 588;
    } else if (command == 0x85) {
        remaining = 0;
    } else
        fail("Unknown CD command %u", command);
    mem_write16(c, seg, at + 3, 0x100);
}

static bool bios_service(CPU *c) {
    static uint16_t seg, at;
    unsigned entry = c->ip;
    if (entry == 0x21) {
        // APPARE issues EXEC via PUSHF / CALL FAR [old INT 21h].
        c->ip = pop16(c);
        c->cs = pop16(c);
        c->flags = pop16(c);
        interrupt(c, 0x21);
        return true;
    }
    if (entry == 0x1001) {
        seg = c->es;
        at = c->bx;
    } else if (entry == 0x1002)
        disc_request(c, seg, at);
    else
        return false;
    c->ip = pop16(c);
    c->cs = pop16(c);
    return true;
}
