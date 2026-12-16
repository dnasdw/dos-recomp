// PLAY.BAT reuses the same conventional memory for each program.
static int stage;
static const struct {
    int module;
    const char *args;
} batch[] = {
    {0, " 12 130 HWAEI1.PIC g"}, {1, ""}, {0, " 4 200 FQ4CHI.PIC"}, {2, ""},
    {0, " 22 140 HWAEI.PIC g"},
};
static unsigned key;

static int code_module(const CPU *c) {
    // Record scene entry, the ending opcode and the sampled spell handlers for replays.
    if (trace && module == 2 && c->cs == 0xa59) {
        switch (c->ip) {
        case 0xa265:
            LOG("%llu scene %04x\n", elapsed, mem_read16(&cpu, c->ds, 0x7ea5));
            break;
        case 0xad63:
            LOG("%llu ending script\n", elapsed);
            break;
        case 0xd0be:
        case 0xd97c:
        case 0xd2a5:
        case 0xd9ee:
            LOG("%llu spell %u unit %04x handler %04x\n", elapsed, c->al,
                mem_read16(&cpu, c->ds, c->si + 0x12), c->ip);
            break;
        }
    }
    return module;
}

static bool allow_path(char *path) { return !strpbrk(path, ":/\\"); }
static bool save_file(const char *path) {
    return !SDL_strncasecmp(path, "FQ4GD.", 6) && path[6] >= '0' && path[6] <= '3' && !path[7];
}

enum { PAGE_SIZE = 16384, PAGE_COUNT = 16, FRAME = 0xd000 };
static uint8_t pages[PAGE_COUNT][PAGE_SIZE], extended[512 * 1024];
static int mapping[4], allocated;

static void start_image(int id) {
    static const unsigned entry[] = {0x200, 0x45f, 0xa59};
    static const char *names[] = {"SPIC.EXE", "FQ4OPN.EXE", "MAIN.EXE"};
    const char *args = batch[stage].args;
    psp = images[id].base - 16;
    cpu.cs = entry[id];
    cpu.ds = cpu.es = psp;
    mem_write16(&cpu, psp, 0x2c, 0x180);
    mem_write16(&cpu, 0x180, 2, 1);
    strcpy((char *)memory + 0x1804, names[id]);
    unsigned n = strlen(args);
    mem_write8(&cpu, psp, 0x80, n);
    memcpy(memory + psp * 16 + 0x81, args, n);
    mem_write8(&cpu, psp, 0x81 + n, 13);
    key = 0;
    if (id == 2) {
        // MAIN checks the device name at offset 10 of the INT 67h segment.
        memcpy(memory + 0xf000a, "EMMXXXX0", 8);
        for (int i = 0; i < 4; i++)
            mapping[i] = -1;
    }
}

static void execute(CPU *c, const char *path) { fail("Unexpected EXEC %s", path); }

static void terminate(CPU *c) {
    LOG("exit %d %04x\n", module, c->ax);
    if ((module && c->al >= 2) || ++stage == SDL_arraysize(batch)) {
        quit = 1;
        return;
    }
    for (int i = 5; i < 64; i++)
        if (handles[i]) {
            SDL_CloseIO(handles[i]);
            handles[i] = NULL;
        }
    mouse_mask = 0;
    memset(memory + psp * 16, 0, (0xa000 - psp) * 16);
    cpu_init(c);
    c->mem = memory;
    load(batch[stage].module);
}

static bool game_dos(CPU *c) {
    switch (c->ah) {
    case 0x43:
        if (c->al)
            return false;
        c->cx = 0x20;
        return true;
    case 0x44:
        c->dx = c->bx < 5 ? 0x80 : 0;
        return true;
    case 0x58:
    case 0x67:
        return true;
    }
    return false;
}

// The font reader keeps a single allocation. XMS move descriptors use
// segment:offset for handle zero and a linear byte offset for the allocation.
static uint8_t *move_address(CPU *c, unsigned off, unsigned size) {
    unsigned handle = mem_read16(c, c->ds, c->si + off);
    unsigned pos = mem_read32(c, c->ds, c->si + off + 2);
    if (!handle)
        pos = seg_off(pos >> 16, pos & 65535);
    unsigned limit = handle ? sizeof extended : MEM_SIZE;
    if (handle > 1 || pos > limit || size > limit - pos)
        fail("Invalid XMS move %u:%x length %u", handle, pos, size);
    return (handle ? extended : memory) + pos;
}

void xms(CPU *c) {
    switch (c->ah) {
    case 8:
        c->dx = c->ax = sizeof extended / 1024;
        c->bl = 0;
        return;
    case 9:
        if (c->dx > sizeof extended / 1024)
            fail("XMS request for %u KiB", c->dx);
        c->dx = 1;
        break;
    case 10:
    case 13:
        break;
    case 11: {
        unsigned size = mem_read32(c, c->ds, c->si);
        memmove(move_address(c, 10, size), move_address(c, 4, size), size);
        break;
    }
    case 12:
        c->dx = 0x10;
        c->bx = 0;
        break;
    default:
        fail("Unexpected XMS %04x", c->ax);
    }
    c->ax = 1;
}

// MAIN allocates two eight-page handles and maps four pages at a time.
// Write back each displaced page before reusing its conventional address.
static bool ems(CPU *c) {
    switch (c->ah) {
    case 0x40:
        break;
    case 0x42:
        c->bx = PAGE_COUNT - allocated * 8;
        c->dx = PAGE_COUNT;
        break;
    case 0x43:
        if (c->bx != 8 || allocated >= 2)
            fail("Unexpected EMS allocation %u", c->bx);
        c->dx = ++allocated;
        break;
    case 0x44: {
        unsigned slot = c->al;
        if (slot >= 4 || !c->dx || c->dx > allocated || c->bx >= 8)
            fail("Invalid EMS mapping %u:%u -> %u", c->dx, c->bx, slot);
        int page = (c->dx - 1) * 8 + c->bx;
        uint8_t *frame = memory + FRAME * 16 + slot * PAGE_SIZE;
        if (mapping[slot] == page)
            break;
        if (mapping[slot] >= 0)
            memcpy(pages[mapping[slot]], frame, PAGE_SIZE);
        memcpy(frame, pages[page], PAGE_SIZE);
        mapping[slot] = page;
        break;
    }
    case 0x45:
        break;
    case 0x46:
        c->al = 0x40;
        break;
    case 0x58:
        c->cx = 4;
        for (int i = 0; i < 4; i++) {
            mem_write16(c, c->es, c->di + 4 * i, FRAME + i * (PAGE_SIZE / 16));
            mem_write16(c, c->es, c->di + 4 * i + 2, i);
        }
        break;
    default:
        return false;
    }
    c->ah = 0;
    return true;
}

static void bios_key(unsigned scan) {
    // MAIN hooks the BIOS scan-code intercept, including key releases.
    if (mem_read16(&cpu, 0, 0x15 * 4 + 2) == 0xa59) {
        CPU saved = cpu;
        cpu.ax = 0x4f00 | scan;
        push16(&cpu, cpu.flags);
        push16(&cpu, 0xffff);
        push16(&cpu, 0xffff);
        cpu.cs = 0xa59;
        cpu.ip = mem_read16(&cpu, 0, 0x15 * 4);
        for (int i = 0; cpu.cs != 0xffff; i++) {
            if (i == 64)
                fail("Keyboard handler stalled at %04x:%04x", cpu.cs, cpu.ip);
            images[module].step(&cpu);
        }
        cpu = saved;
    } else if (scan < 128) {
        static const char ascii[] = "\0\0331234567890-=\b\tqwertyuiop[]\r";
        static const char keypad[] = "789-456+1230.";
        unsigned ch = scan < sizeof ascii ? ascii[scan] : 0;
        if (scan >= 71 && scan <= 83)
            ch = keypad[scan - 71];
        key = scan << 8 | ch;
    }
}

static bool game_interrupt(CPU *c, unsigned n) {
    if (n == 0x67)
        return ems(c);
    if (n == 0x1a && !c->ah) {
        c->al = c->cx = 0;
        c->dx = elapsed / 54925;
        return true;
    }
    if (n == 0x2f && c->ax == 0x4300) {
        c->al = 0x80;
        return true;
    }
    if (n == 0x2f && c->ax == 0x4310) {
        c->es = 0xf000;
        c->bx = 0x4300;
        return true;
    }
    if (n == 0x16 && c->ah <= 1) {
        if (!key) {
            c->flags |= FLAG_ZF;
            // Re-enter MAIN's blocking read while the host processes events.
            if (!c->ah)
                c->ip = 0xfe49;
        } else {
            c->flags &= ~FLAG_ZF;
            bool consume = !c->ah;
            c->ax = key;
            if (consume)
                key = 0;
        }
        return true;
    }
    return false;
}
