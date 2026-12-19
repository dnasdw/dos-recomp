enum { XMS_BASE = 0x100000, XMS_SIZE = 8 * 1024 * 1024 };
static uint8_t extended[XMS_SIZE];
static struct {
    unsigned start, size;
} blocks_xms[32];

static uint8_t *move_address(CPU *c, unsigned off, unsigned size) {
    unsigned handle = mem_read16(c, c->ds, c->si + off);
    unsigned pos = mem_read32(c, c->ds, c->si + off + 2);
    if (!handle)
        pos = seg_off(pos >> 16, pos);
    if (handle >= SDL_arraysize(blocks_xms))
        fail("Invalid XMS handle %u", handle);
    unsigned limit = handle ? blocks_xms[handle].size : MEM_SIZE;
    if (pos > limit || size > limit - pos) {
        // The original font TSR can request a glyph outside its Big5 table.
        // XMS Move returns an error and leaves the destination untouched.
        c->ax = 0;
        c->bl = pos >= limit ? (off == 4 ? 0xa4 : 0xa6) : 0xa7;
        LOG("XMS move %u:%x length %u status %02x\n", handle, pos, size, c->bl);
        return NULL;
    }
    return (handle ? extended + blocks_xms[handle].start : memory) + pos;
}

void xms(CPU *c) {
    unsigned h = c->dx;
    switch (c->ah) {
    case 8:
    case 9: {
        // The game allocates its buffers together and releases them on exit.
        unsigned end = 0, slot = 0;
        for (unsigned i = 1; i < SDL_arraysize(blocks_xms); i++) {
            if (blocks_xms[i].size)
                end = SDL_max(end, blocks_xms[i].start + blocks_xms[i].size);
            else if (!slot)
                slot = i;
        }
        unsigned available = (XMS_SIZE - end) / 1024;
        if (c->ah == 8) {
            c->dx = c->ax = available;
            c->bl = 0;
            return;
        }
        if (!slot || h > available) {
            c->ax = 0;
            c->bl = slot ? 0xa0 : 0xa1;
            return;
        }
        blocks_xms[slot].start = end;
        blocks_xms[slot].size = 1024 * h;
        c->dx = slot;
        break;
    }
    case 10:
    case 12:
    case 13:
        if (h >= SDL_arraysize(blocks_xms) || !blocks_xms[h].size)
            fail("Invalid XMS handle %u", h);
        if (c->ah == 10)
            blocks_xms[h].size = 0;
        if (c->ah == 12) {
            unsigned address = XMS_BASE + blocks_xms[h].start;
            c->dx = address >> 16;
            c->bx = address;
        }
        break;
    case 11: {
        unsigned size = mem_read32(c, c->ds, c->si);
        uint8_t *source = move_address(c, 4, size);
        if (!source)
            return;
        uint8_t *dest = move_address(c, 10, size);
        if (!dest)
            return;
        memmove(dest, source, size);
        break;
    }
    default:
        fail("Unexpected XMS %04x", c->ax);
    }
    c->ax = 1;
}
