#include "opl.h"
#include "opl3.h"

static opl3_chip chip;

int dos_opl_init(void) {
    const int rate = 49716;
    OPL3_Reset(&chip, rate);
    return rate;
}

void dos_opl_write(int reg, uint8_t value) {
    OPL3_WriteRegBuffered(&chip, (uint16_t)reg, value);
}

void dos_opl_frame(int *left, int *right) {
    int16_t out[2];
    OPL3_Generate(&chip, out);
    *left = (int)out[0] * 2;
    *right = (int)out[1] * 2;
}
