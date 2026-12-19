// SKING uses mode 12h write modes 0, 1 and 2. A byte read loads all four
// latches. The following write can change just one bit on selected planes.
static uint8_t planes[4][65536], latch[4], gc[16], map_mask, seq_index, gc_index;
static bool dirty;

static void screen_reset(void) {
    memset(planes, 0, sizeof planes);
    memset(latch, 0, sizeof latch);
    seq_index = gc_index = 0;
    memset(gc, 0, sizeof gc);
    gc[8] = 255;
    map_mask = 15;
    dirty = true;
}

void screen_out8(uint32_t port, uint8_t v) {
    switch (port) {
    case 0x3c4: seq_index = v; break;
    case 0x3c5:
        if (seq_index == 2)
            map_mask = v;
        break;
    case 0x3ce: gc_index = v; break;
    case 0x3cf: gc[gc_index & 15] = v; break;
    default: recomp_out8(port, v);
    }
}

void screen_out16(uint32_t port, uint16_t v) {
    screen_out8(port, v);
    screen_out8(port + 1, v >> 8);
}

static bool video_address(uint32_t a) { return a - 0xa0000u < 65536; }

uint8_t screen_read(uint32_t a) {
    if (!video_address(a))
        return MEM8(a);
    for (int i = 0; i < 4; i++)
        latch[i] = planes[i][(uint16_t)a];
    return latch[gc[4] & 3];
}

void screen_write(uint32_t a, uint8_t value) {
    if (!video_address(a)) {
        MEM8(a) = value;
        return;
    }
    dirty = true;
    int mode = gc[5] & 3, rotate = gc[3] & 7;
    for (int i = 0; i < 4; ++i) {
        unsigned bit = 1u << i;
        if (!(map_mask & bit))
            continue;
        uint8_t *dest = &planes[i][(uint16_t)a];
        if (mode == 1) {
            *dest = latch[i];
            continue;
        }
        uint8_t v = (value >> rotate) | (value << (8 - rotate));
        if (mode == 2)
            v = value & bit ? 255 : 0;
        else if (gc[1] & bit)
            v = gc[0] & bit ? 255 : 0;
        switch (gc[3] & 24) {
        case 8: v &= latch[i]; break;
        case 16: v |= latch[i]; break;
        case 24: v ^= latch[i]; break;
        }
        *dest = (v & gc[8]) | (latch[i] & ~gc[8]);
    }
}

void screen_copy(uint32_t dst, uint32_t src, uint32_t count, uint32_t size, int df) {
    if (!video_address(dst) && !video_address(src)) {
        recomp_rep_movs(dst, src, count, size, df);
        return;
    }
    for (; count; --count, dst += df * size, src += df * size)
        for (unsigned i = 0; i < size; ++i)
            screen_write(dst + i, screen_read(src + i));
}

// Publish complete planes at retrace. Reuse the DOS32 DAC and frame decoder.
void screen_flush(void) {
    if (!dirty)
        return;
    for (int i = 0; i < 4; ++i) {
        recomp_out16(0x3c4, (0x100 << i) | 2);
        memcpy(dos32_mem(0xa0000), planes[i], 640 * 480 / 8);
    }
    dirty = false;
}
