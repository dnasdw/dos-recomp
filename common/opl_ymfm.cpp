// Keep consecutive register writes two samples apart, like Nuked-OPL3.
#include "opl.h"
#include "opl3.h"
#include "ymfm_opl.h"

namespace {
struct Write {
    uint64_t when;
    int reg;
    uint8_t value;
};
constexpr unsigned capacity = 1024;
struct Chip {
    ymfm::ymfm_interface iface;
    ymfm::ymf262 opl{iface};
    Write pending[capacity];
    unsigned first, count;
    uint64_t sample, last;

    void apply() {
        const Write &w = pending[first];
        opl.write((w.reg & 0x100) ? 2 : 0, (uint8_t)w.reg);
        opl.write_data(w.value);
        first = (first + 1) % capacity;
        --count;
    }
};
Chip chips[OPL_CHIPS];
} // namespace

int dos_opl_init(enum OplChip chip) {
    auto &c = chips[chip];
    c.first = c.count = 0;
    c.sample = c.last = 0;
    c.opl.reset();
    return (int)c.opl.sample_rate(OPL3_CLOCK);
}

void dos_opl_write(enum OplChip chip, int reg, uint8_t value) {
    auto &c = chips[chip];
    if (c.count == capacity) {
        c.sample = c.pending[c.first].when;
        c.apply();
    }
    c.last = c.last + 2 < c.sample ? c.sample : c.last + 2;
    c.pending[(c.first + c.count) % capacity] = {c.last, reg, value};
    ++c.count;
}

void dos_opl_frame(enum OplChip chip, int *left, int *right) {
    auto &c = chips[chip];
    if (c.count && c.pending[c.first].when <= c.sample)
        c.apply();
    ++c.sample;
    ymfm::ymf262::output_data out;
    c.opl.generate(&out);
    *left = out.data[0];
    *right = out.data[1];
}
