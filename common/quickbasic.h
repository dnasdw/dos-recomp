static bool quickbasic_video(CPU *c, unsigned n) {
    // QuickBASIC checks VGA support and the current display combination.
    if (n == 0x10 && c->ah == 0x1b && !c->bx) {
        mem_write16(c, c->es, c->di, 0x100);
        mem_write16(c, c->es, c->di + 2, 0xf000);
        mem_write16(c, 0xf000, 0x100, 0xffff);
        mem_write8(c, 0xf000, 0x102, 0x0f);
        mem_write8(c, c->es, c->di + 0x25, 8);
        mem_write8(c, c->es, c->di + 0x31, 3);
        c->al = 0x1b;
        return true;
    }
    return false;
}

static bool quickbasic_dos(CPU *c) {
    switch (c->ah) {
    case 0x52: // DOS list of lists, first MCB at ES:[BX-2]
        c->es = 0x170;
        c->bx = 2;
        mem_write16(c, c->es, 0, psp - 1);
        return true;
    case 0x36:
        c->ax = 8;
        c->bx = 8192;
        c->cx = 512;
        c->dx = 16384;
        return true;
    case 0x47:
        mem_write8(c, c->ds, c->si, 0);
        return true;
    case 0x29: // RUN has an empty command tail and two blank FCBs.
        c->al = 0;
        return true;
    case 0x67: // The requested 20 handles fit the host table.
    case 0x1a: // Restore PSP transfer area.
        return true;
    }
    return false;
}

static bool quickbasic_run(CPU *c) {
    // RUN moves the overlay loader above both images. The stub starts with
    // PUSH CS / POP DS / INT 21h and transfers to the packed entry on success.
    if (!c->ip && c->cs > 0x9000 && c->cs < 0xa000 && c->ax == 0x4b03 &&
        mem_read32(c, c->cs, 0) == 0x21cd1f0e) {
        c->ds = c->cs;
        return true;
    }
    return false;
}
