// The game supplies unsigned mono samples and XMIDI sequences to the resident
// DIGPAK / MIDPAK interrupt. No COM driver or real-mode code runs on the host.
#include "xmidi.h"

int driver(dos32_regs *r) {
    unsigned fn = (uint16_t)r->eax;
    if (getenv("SUPER2_LOG"))
        LOG("driver %x bx=%x cx=%x dx=%x si=%x di=%x\n", fn, r->ebx, r->ecx, r->edx, r->esi,
            r->edi);
    r->eax = 0;
    switch (fn) {
    case 0:
    case 0x301:
    case 0x710:
    case 0x6a0:
        break;
    case 0x689:
        r->ebx = 0x154;
        break;
    case 0x68c:
        r->eax = !!dsp.remaining;
        break;
    case 0x68f:
        dsp.remaining = 0;
        break;
    case 0x698:
        r->eax = r->edx == 0;
        break;
    case 0x688: {
        if (r->esi > 0xffff4)
            return 1;
        uint16_t params[6];
        memcpy(params, dos32_mem(r->esi), sizeof params);
        unsigned addr = params[1] * 16u + params[0];
        if (addr + params[2] > 0x100000 || !params[5])
            return 1;
        dsp.page = addr;
        dsp.addr = 0;
        dsp.remaining = params[2];
        dsp.time_constant = 256 - 1000000 / params[5];
        dsp.fraction = 0;
        r->eax = 1;
        break;
    }
    case 0x702:
        music.playing = music.p && music.p < music.end;
        break;
    case 0x704: {
        uint32_t addr = (uint16_t)r->ecx * 16u + (uint16_t)r->ebx;
        uint32_t size = (r->edi << 16) | (uint16_t)r->esi;
        sequence(addr < 0x100000 ? dos32_mem(addr) : NULL,
                 addr < 0x100000 && size <= 0x100000 - addr ? size : 0);
        break;
    }
    case 0x705:
        stop_music();
        break;
    case 0x70c:
        r->eax = music.playing;
        break;
    case 0x70f:
        music.volume = SDL_min(100u, r->ebx);
        break;
    default:
        fail("Unknown driver call %x", fn);
    }
    return 1;
}
