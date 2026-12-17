// Keep consecutive register writes two samples apart, like Nuked-OPL3.
#include "opl.h"
#include "opl3.h"

namespace {
struct Write {
    uint64_t when;
    int reg;
    uint8_t value;
};
constexpr unsigned capacity = 1024;
Write pending[capacity];
unsigned first, count;
uint64_t sample, last;

void apply() {
    const Write &w = pending[first];
    opl3_write(w.reg, w.value);
    first = (first + 1) % capacity;
    --count;
}
} // namespace

int dos_opl_init(void) {
    first = count = 0;
    sample = last = 0;
    return opl3_init();
}

void dos_opl_write(int reg, uint8_t value) {
    if (count == capacity) {
        sample = pending[first].when;
        apply();
    }
    last = last + 2 < sample ? sample : last + 2;
    pending[(first + count) % capacity] = {last, reg, value};
    ++count;
}

void dos_opl_frame(int *left, int *right) {
    if (count && pending[first].when <= sample)
        apply();
    ++sample;
    opl3_frame(left, right);
}
