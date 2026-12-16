// Each port selects the frame segment, page count and handle limit before inclusion.
#include "ems.h"

static bool dos_ems(CPU *c) {
    uint16_t request = c->ax;
    if (request == 0x5800 || request == 0x5801) {
        uint16_t pairs[8];
        c->cx = ems_physical_pages(c->al ? NULL : pairs);
        if (!c->al)
            for (unsigned i = 0; i < 2u * c->cx; ++i)
                mem_write16(c, c->es, c->di + 2 * i, pairs[i]);
        c->ah = 0;
        return true;
    }
    ems_int67(c->mem, &c->ax, &c->bx, &c->dx);
    if (c->ah == 0x84)
        return false;
    if (c->ah)
        fail("EMS %04x failed with status %02x (BX=%04x DX=%04x)", request, c->ah, c->bx, c->dx);
    if (request >> 8 == 0x43)
        LOG("EMS allocate %u pages for %u\n", c->bx, c->dx);
    return true;
}
