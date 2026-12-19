// SANMAIN plays TAIGEI.FLI through PLAYFLI.DRV before launching SANBEGIN.
// This 320x200 FLI uses a full six-bit palette, BRUN, LC and COPY chunks.
static unsigned fli16(const uint8_t *p) { return p[0] | p[1] << 8; }

static unsigned fli32(const uint8_t *p) { return fli16(p) | fli16(p + 2) << 16; }

static void logo_chunk(unsigned type, const uint8_t *p, const uint8_t *end,
                       uint32_t *palette, uint8_t *indices) {
    if (type == 11 && end - p == 772 && fli32(p) == 1) {
        p += 4;
        for (unsigned i = 0; i < 256; ++i, p += 3)
            palette[i] = (p[0] << 18) | (p[1] << 10) | (p[2] << 2);
        return;
    }
    if (type == 16 && end - p == 64000) {
        memcpy(indices, p, 64000);
        return;
    }
    unsigned y = 0, stop = 200;
    if (type == 12 && end - p >= 4) {
        y = fli16(p);
        stop = y + fli16(p + 2);
        p += 4;
    } else if (type != 15)
        fail("Unexpected logo chunk %u", type);
    if (stop > 200)
        fail("Invalid logo height");
    for (; y < stop; ++y) {
        if (p == end)
            fail("Truncated logo line");
        unsigned packets = *p++, x = 0;
        uint8_t *line = indices + 320 * y;
        for (unsigned i = 0; i < packets; ++i) {
            if (end - p < (type == 12 ? 2 : 1))
                fail("Truncated logo packet");
            if (type == 12)
                x += *p++;
            int n = (int8_t)*p++;
            if (type == 15)
                n = -n;
            if (x + abs(n) > 320 || end - p < (n < 0 ? 1 : n))
                fail("Invalid logo run");
            if (n < 0)
                memset(line + x, *p++, -n);
            else {
                memcpy(line + x, p, n);
                p += n;
            }
            x += abs(n);
        }
    }
}

static void logo(void) {
    static uint8_t indices[64000];
    static uint32_t palette[256], pixels[64000];
    SDL_IOStream *file = game_file("TAIGEI.FLI", "rb");
    if (!file)
        return;
    size_t size;
    uint8_t *data = SDL_LoadFile_IO(file, &size, true);
    if (!data || size < 128 || fli16(data + 4) != 0xaf11 || fli16(data + 8) != 320 ||
        fli16(data + 10) != 200 || fli16(data + 16) != 5)
        fail("Invalid TAIGEI.FLI");
    const uint8_t *frame_data = data + 128;
    uint64_t start = SDL_GetTicks();
    unsigned frames = fli16(data + 6);
    for (unsigned i = 0; i < frames; ++i) {
        if (data + size - frame_data < 16 || fli32(frame_data) < 16 ||
            fli32(frame_data) > data + size - frame_data)
            fail("Invalid logo frame");
        const uint8_t *p = frame_data + 16;
        unsigned count = fli16(frame_data + 6);
        frame_data += fli32(frame_data);
        while (count--) {
            if (frame_data - p < 6 || fli32(p) < 6 || fli32(p) > frame_data - p)
                fail("Invalid logo chunk");
            unsigned length = fli32(p);
            // The three COPY headers understate their full frame by two bytes.
            if (fli16(p + 4) == 16 && length == 64004 && frame_data - p == 64006)
                length += 2;
            logo_chunk(fli16(p + 4), p + 6, p + length, palette, indices);
            p += length;
        }
        if (script)
            continue;
        for (unsigned j = 0; j < 64000; ++j)
            pixels[j] = palette[indices[j]];
        if (!dos_present(pixels, 320, 200))
            fail("Logo display failed");
        while (SDL_GetTicks() < start + (i + 1) * 1000 / 14) {
            SDL_Event e;
            while (SDL_PollEvent(&e)) {
                if (e.type == SDL_EVENT_QUIT || e.type == SDL_EVENT_WINDOW_CLOSE_REQUESTED)
                    dos32_quit = 1;
                if (dos32_quit || e.type == SDL_EVENT_KEY_DOWN || e.type == SDL_EVENT_MOUSE_BUTTON_DOWN) {
                    SDL_free(data);
                    return;
                }
            }
            SDL_Delay(2);
        }
    }
    if (trace)
        fprintf(trace, "logo %u frames\n", frames);
    SDL_free(data);
}
