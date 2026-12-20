// HR.BAT runs the DOS/4GW viewer PSH twice before the real-mode chain.
// Its 40015Bh reader uses one 8-bit plane and the trailing VGA palette.
static void show_pcx(const char *name, unsigned height) {
    SDL_IOStream *file = game_file(name, "rb");
    size_t size;
    uint8_t *data = file ? SDL_LoadFile_IO(file, &size, true) : NULL;
    if (!data || size < 128 + 769 || memcmp(data, "\x0a\x05\x01\x08", 4) ||
        memcmp(data + 4, "\0\0\0\0\x7f\x02", 6) ||
        1u + data[10] + 256u * data[11] != height ||
        data[65] != 1 || data[66] != 0x80 || data[67] != 2 || data[size - 769] != 12)
        fail("Invalid PSH image %s", name);

    const uint8_t *src = data + 128, *end = data + size - 769;
    uint32_t colors[256] = {0};
    for (unsigned i = 0; i < 256; i++)
        for (unsigned j = 0; j < 3; j++)
            colors[i] = (colors[i] << 8) | ((end[1 + i * 3 + j] >> 2) * 255 / 63);
    memset(pixels, 0, sizeof pixels);
    for (unsigned y = 0; y < height; ++y) {
        for (unsigned x = 0; x < SCREEN_WIDTH;) {
            if (src == end)
                fail("Truncated PCX row in %s", name);
            unsigned value = *src++, count = 1;
            if (value >= 192) {
                count = value & 63;
                if (!count || count > SCREEN_WIDTH - x || src == end)
                    fail("Invalid PCX run in %s", name);
                value = *src++;
            }
            while (count--)
                pixels[y][x++] = colors[value];
        }
    }
    SDL_free(data);
}

static bool prelude_ms(void) {
    static unsigned slide;
    if (!slide) {
        show_pcx("RAIN.PCX", 360);
        slide = 1;
    }
    // PSH 4009FCh waits on INT 21h/AH=08. Also accept a mouse press.
    bool advance = events & (2 | 8);
    events = 0;
    while (first != last)
        if (keys[first++ & 255] < 128)
            advance = true;
    if (advance && slide == 2)
        return true;
    if (advance) {
        show_pcx("H-TXT.PCX", 480);
        slide++;
    }
    return false;
}
