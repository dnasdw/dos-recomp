// Mode 10h. One 64K address space per bit plane, including the hidden page.
static uint8_t planes[4][65536], latch[4], gc[256], seq[256], crtc[256];
static unsigned gi, si, ci, dac_index;
static uint8_t attr[16], dac[256][3];
static uint32_t pixels[350][640];

int recomp_mem_read8(CPU *c, uint32_t addr, uint8_t *out) {
    if ((addr >> 16) != 10)
        return 0;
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
    if ((addr >> 16) != 10)
        return 0;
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
    if (c->ah == 0) {
        if (c->al != 0x10)
            return;
        memset(planes, 0, sizeof planes);
        memset(gc, 0, sizeof gc);
        gc[8] = 255;
        gc[7] = seq[2] = 15;
        crtc[12] = crtc[13] = 0;
        for (int i = 0; i < 64; i++) {
            if (i < 16)
                attr[i] = i;
            for (int j = 0; j < 3; j++)
                dac[i][j] = ((i >> (2 - j)) & 1) * 42 + ((i >> (5 - j)) & 1) * 21;
        }
        return;
    }
    uint8_t *buf = c->mem + seg_off(c->es, c->dx);
    switch (c->ax) {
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
    case 0x3da:
        return (++vsync & 16) ? 9 : 0;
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

static void render(void) {
    uint32_t rgb[16];
    for (int i = 0; i < 16; i++) {
        uint8_t *v = dac[attr[i]];
        rgb[i] = 0;
        for (int j = 0; j < 3; j++)
            rgb[i] = (rgb[i] << 8) | ((v[j] & 63) * 255 / 63);
    }
    uint16_t at = (crtc[12] << 8) | crtc[13];
    for (int y = 0; y < 350; y++)
        for (int x = 0; x < 640; x += 8, at++) {
            for (int k = 0; k < 8; k++) {
                int color = 0;
                for (int p = 0; p < 4; p++)
                    color |= ((planes[p][at] >> (7 - k)) & 1) << p;
                pixels[y][x + k] = rgb[color];
            }
        }
}
