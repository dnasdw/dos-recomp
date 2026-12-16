// Support both BIOS calls and direct reads of the keyboard ring.
static unsigned next_key(unsigned offset) { return offset == 0x3c ? 0x1e : offset + 2; }

static void bios_key(unsigned scan) {
    static const char ascii[] =
        "\0\0331234567890-=\b\tqwertyuiop[]\r\0asdfghjkl;'\x60\0\\zxcvbnm,./\0*\0 ";
    unsigned tail = mem_read16(&cpu, 0x40, 0x1c);
    if (scan >= 128 || scan == 29 || scan == 42 || scan == 54 || scan == 56 ||
        next_key(tail) == mem_read16(&cpu, 0x40, 0x1a))
        return;
    mem_write16(&cpu, 0x40, tail, scan << 8 | (scan < sizeof ascii ? ascii[scan] : 0));
    mem_write16(&cpu, 0x40, 0x1c, next_key(tail));
}

static bool bios_keyboard(CPU *c, unsigned n) {
    if (n == 0x16 && c->ah <= 1) {
        unsigned head = mem_read16(c, 0x40, 0x1a);
        if (head == mem_read16(c, 0x40, 0x1c)) {
            c->flags |= FLAG_ZF;
            return true;
        }
        if (!c->ah)
            mem_write16(c, 0x40, 0x1a, next_key(head));
        c->flags &= ~FLAG_ZF;
        c->ax = mem_read16(c, 0x40, head);
        return true;
    }
    return false;
}
