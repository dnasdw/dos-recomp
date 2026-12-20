// Planar EGA and unchained VGA share the same latches and graphics controller.
static uint8_t planes[4][65536], latch[4], gc[256], seq[256], crtc[256];
static unsigned gi, si, ci, dac_index, dac_read;
static uint8_t attr[16], dac[256][3];
static uint32_t pixels[SCREEN_HEIGHT][SCREEN_WIDTH];
static bool indexed;
#ifdef DOS_SVGA_61
// Mode 61h exposes 640x480 indexed pixels through a 64 KiB window at A000.
static bool mode61;
static unsigned bank61;
static uint8_t vram61[8][65536];
static uint32_t pixels61[480][640];
#endif
#ifdef DOS_VBE_102
static bool vbe_102;
#endif

int recomp_mem_read8(CPU *c, uint32_t addr, uint8_t *out) {
    if ((addr >> 16) != 10 || (indexed && (seq[4] & 8)))
        return 0;
#ifdef DOS_SVGA_61
    if (mode61) {
        *out = vram61[bank61][addr & 65535];
        return 1;
    }
#endif
    uint8_t matches = 255;
    for (int p = 0; p < 4; p++) {
        latch[p] = planes[p][addr & 65535];
        if (gc[7] & (1 << p))
            matches &= (gc[2] & (1 << p)) ? latch[p] : ~latch[p];
    }
    *out = (gc[5] & 8) ? matches : latch[gc[4] & 3];
    return 1;
}
int recomp_mem_write8(CPU *c, uint32_t addr, uint8_t val) {
    if ((addr >> 16) != 10 || (indexed && (seq[4] & 8)))
        return 0;
#ifdef DOS_SVGA_61
    if (mode61) {
        vram61[bank61][addr & 65535] = val;
        return 1;
    }
#endif
    int mode = gc[5] & 3, rot = gc[3] & 7;
    uint8_t data = (val >> rot) | (val << (8 - rot));
    uint8_t mask = mode == 3 ? gc[8] & data : gc[8];
    for (int p = 0; p < 4; p++) {
        unsigned bit = 1 << p;
        if (!(seq[2] & bit))
            continue;
        uint8_t v = data, old = latch[p];
        if (mode == 2)
            v = val & bit ? 255 : 0;
        else if (mode == 3 || (gc[1] & bit))
            v = gc[0] & bit ? 255 : 0;
        switch (gc[3] & 24) {
        case 8:
            v &= old;
            break;
        case 16:
            v |= old;
            break;
        case 24:
            v ^= old;
            break;
        }
        planes[p][addr & 65535] = mode == 1 ? old : ((v & mask) | (old & ~mask));
    }
    return 1;
}

static void video_bios(CPU *c) {
    static uint8_t mode = 3;
#ifdef DOS_VBE_102
    // Planar 800x600x4 fits entirely in the four VGA planes.
    if (c->ah == 0x4f) {
        uint16_t at = c->di;
        if (c->al == 0) {
            mem_write32(c, c->es, at, 0x41534556); // VESA
            mem_write16(c, c->es, at + 4, 0x100);
            mem_write16(c, c->es, at + 14, at + 0x20);
            mem_write16(c, c->es, at + 16, c->es);
            mem_write16(c, c->es, at + 0x20, 0x102);
            mem_write16(c, c->es, at + 0x22, 0xffff);
        } else if (c->al == 1 && c->cx == 0x102) {
            mem_write16(c, c->es, at, 0x1b);
            mem_write16(c, c->es, at + 16, 100);
        } else if (c->al == 2 && c->bx == 0x102) {
            c->ax = 0x12;
            video_bios(c);
            vbe_102 = true;
        } else {
            c->ax = 0x014f;
            return;
        }
        c->ax = 0x004f;
        return;
    }
#endif
    if (c->ah == 0x0f) {
        c->al = mode;
        c->ah = mode == 0x13 ? 40 : 80;
        c->bh = 0;
        return;
    }
    if (c->ah == 0) {
#ifdef DOS_VBE_102
        vbe_102 = false;
#endif
        mode = c->al;
#ifdef DOS_SVGA_61
        mode61 = mode == 0x61;
        if (mode61) {
            bank61 = 0;
            indexed = true;
            seq[4] = 6;
            memset(vram61, 0, sizeof vram61);
            return;
        }
#endif
        if (c->al != 0x0e && c->al != 0x10 && c->al != 0x12 && c->al != 0x13)
            return;
        indexed = c->al == 0x13;
        seq[4] = indexed ? 0x0e : 0x06;
        if (indexed)
            memset(memory + 0xa0000, 0, 65536);
        memset(planes, 0, sizeof planes);
        memset(gc, 0, sizeof gc);
        gc[8] = 255;
        gc[7] = seq[2] = 15;
        crtc[12] = crtc[13] = 0;
        for (int i = 0; i < 16; i++)
            attr[i] = i;
#ifdef VGA_EGA_PALETTE
        // Mode 12h uses EGA brown and bright DAC entries until INT 10h/1000h.
        if (mode == 0x12) {
            attr[6] = 20;
            for (int i = 8; i < 16; i++)
                attr[i] = 48 + i;
        }
#endif
        for (int i = 0; i < 64; i++) {
            for (int j = 0; j < 3; j++)
                dac[i][j] = ((i >> (2 - j)) & 1) * 42 + ((i >> (5 - j)) & 1) * 21;
        }
        return;
    }
    uint8_t *buf = c->mem + seg_off(c->es, c->dx);
    switch (c->ax) {
    case 0x1000:
        attr[c->bl & 15] = c->bh;
        break;
    case 0x1002:
        memcpy(attr, buf, 16);
        break;
    case 0x1012:
    case 0x1017: {
        unsigned len = 3 * SDL_min(c->cx, 256 - (c->bx & 255));
        if (buf + len > memory + MEM_SIZE)
            fail("Bad palette pointer");
        if (c->al == 0x12)
            memcpy(dac[c->bx & 255], buf, len);
        else
            memcpy(buf, dac[c->bx & 255], len);
        break;
    }
    default:
        LOG("video %04x\n", c->ax);
        break;
    }
}

void port_out8(CPU *c, uint16_t port, uint8_t v) {
    switch (port) {
#ifdef DOS_IRQ0_EOI
    case 0x20:
        if (v == 0x20)
            timer_active = false;
        break;
#endif
#ifdef DOS_PIC_MASK
    case 0x21:
        pic_mask = v;
        break;
#endif
#ifdef DOS_SVGA_61
    case 0x3c2:
        if (mode61)
            bank61 = (bank61 & 6) | ((v >> 5) & 1);
        break;
    case 0x3d0:
        if (mode61)
            bank61 = (bank61 & 1) | ((v & 3) << 1);
        break;
#endif
    case 0x3c4:
        si = v;
        break;
    case 0x3c5:
        seq[si] = v;
        break;
    case 0x3ce:
        gi = v;
        break;
    case 0x3cf:
        gc[gi] = v;
        break;
    case 0x3d4:
        ci = v;
        break;
    case 0x3d5:
        crtc[ci] = v;
        break;
    case 0x3c7:
        dac_read = 3 * v;
        break;
    case 0x3c8:
        dac_index = 3 * v;
        break;
    case 0x3c9:
        ((uint8_t *)dac)[dac_index++ % 768] = v;
        break;
    case 0x43:
        if ((v >> 6) == 0)
            pit_low = -1;
        break;
    case 0x40:
        if (pit_low < 0)
            pit_low = v;
        else {
            period = ((v << 8) | pit_low);
            pit_low = -1;
            if (!period)
                period = 65536;
            LOG("pit %d\n", period);
        }
        break;
    default:
        sound_write(port, v);
    }
}
void port_out16(CPU *c, uint16_t p, uint16_t v) {
    port_out8(c, p, v);
    port_out8(c, p + 1, v >> 8);
}
uint8_t port_in8(CPU *c, uint16_t port) {
    static unsigned vsync;
    switch (port) {
    case 0x3c9:
        return ((uint8_t *)dac)[dac_read++ % 768];
    case 0x3da:
#ifdef DOS_VGA_70HZ
        // A 400-line VGA mode uses retrace both for fades and for input pacing.
        return elapsed % 14286 < 1000 ? 9 : 0;
#endif
#ifdef DOS_DOUBLE_MODE13
        // The 320x200 logo counts VGA retraces to pace its animation.
        if (indexed)
            return elapsed % 14286 < 1000 ? 9 : 0;
#endif
        return (++vsync & 16) ? 9 : 0;
#ifdef DOS_PIC_MASK
    case 0x21:
        return pic_mask;
#endif
    case 0x3c4:
        return si;
    case 0x3ce:
        return gi;
    case 0x3c5:
        return seq[si];
    case 0x3cf:
        return gc[gi];
    case 0x3d5:
        return crtc[ci];
    case 0x60:
        return keycode;
    case 0x40:
        // Keep the original Windows replay sequence on every C library.
        {
            static uint32_t seed = 1;
            seed = seed * 214013u + 2531011u;
            return seed >> 16;
        }
    }
    return sound_read(port);
}
uint16_t port_in16(CPU *c, uint16_t p) { return port_in8(c, p) | (port_in8(c, p + 1) << 8); }

static void render_screen(void) {
    uint32_t rgb[256];
    for (int i = 0; i < (indexed ? 256 : 16); i++) {
        uint8_t *v = dac[indexed ? i : attr[i]];
        rgb[i] = 0;
        for (int j = 0; j < 3; j++)
            rgb[i] = (rgb[i] << 8) | ((v[j] & 63) * 255 / 63);
    }
#ifdef DOS_SVGA_61
    if (mode61) {
        for (int y = 0; y < 480; y++)
            for (int x = 0; x < 640; x++) {
                unsigned pos = y * 640 + x;
                pixels61[y][x] = rgb[vram61[pos >> 16][pos & 65535]];
            }
        return;
    }
#endif
    uint16_t at = (crtc[12] << 8) | crtc[13];
#ifdef VGA_TOP_MARGIN
    at += VGA_TOP_MARGIN * (SCREEN_WIDTH / 8);
#endif
    if (indexed) {
        int rows = SCREEN_HEIGHT;
#ifdef DOS_DOUBLE_MODE13
        rows = 400;
#endif
        for (int y = 0; y < rows; y++)
            for (int x = 0; x < SCREEN_WIDTH; x++) {
#ifdef DOS_DOUBLE_MODE13
                unsigned offset = (y / 2) * 320 + x / 2;
#else
                unsigned offset = y * SCREEN_WIDTH + x;
#endif
                uint8_t color = (seq[4] & 8) ? memory[0xa0000 + offset]
                                             : planes[x & 3][(uint16_t)(at + offset / 4)];
                pixels[y][x] = rgb[color];
            }
        return;
    }
    int left = 0, top = 0;
#ifdef DOS_VBE_102
    if (!vbe_102) {
        // Centre the shell's 640x480 mode 12h within the VBE window.
        left = (SCREEN_WIDTH - 640) / 2;
        top = (SCREEN_HEIGHT - 480) / 2;
        memset(pixels, 0, sizeof pixels);
    }
#endif
    for (int y = top; y < SCREEN_HEIGHT - top; y++)
        for (int x = left; x < SCREEN_WIDTH - left; x += 8, at++) {
            for (int k = 0; k < 8; k++) {
                int color = 0;
                for (int p = 0; p < 4; p++)
                    color |= ((planes[p][at] >> (7 - k)) & 1) << p;
                pixels[y][x + k] = rgb[color];
            }
        }
}

static const void *render(int *width, int *height) {
#ifdef DOS_PRELUDE
    if (prelude) {
        *width = SCREEN_WIDTH;
        *height = SCREEN_HEIGHT;
        return pixels;
    }
#endif
    render_screen();
#ifdef DOS_SVGA_61
    if (mode61) {
        *width = 640;
        *height = 480;
        return pixels61;
    }
#endif
    *width = SCREEN_WIDTH;
    *height = SCREEN_HEIGHT;
#ifdef DOS_DOUBLE_MODE13
    if (indexed)
        *height = 400;
#endif
#ifdef DOS_MOUSE_CURSOR
    // The DOS mouse driver draws on top of the game without changing guest VRAM.
    if (mouse_visible) {
        static const char *arrow[] = {
            "#", "#.", "#..", "#...", "#....", "#.....", "#......", "#.......",
            "#........", "#.....####", "#..#..#", "#.# #..#", "##  #..#", "     #..#", "     #..#",
            "      ##"};
        int x = mx / MOUSE_SCALE, y = my / MOUSE_SCALE_Y;
        for (int j = 0; j < SDL_arraysize(arrow) && y + j < SCREEN_HEIGHT; ++j)
            for (int i = 0; arrow[j][i] && x + i < SCREEN_WIDTH; ++i)
                if (arrow[j][i] != ' ')
                    pixels[y + j][x + i] = arrow[j][i] == '#' ? 0 : 0xffffff;
    }
#endif
    return pixels;
}
