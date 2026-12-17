#include "opl.h"
#include "opl3.h"

static opl3_chip chips[OPL_CHIPS];

int dos_opl_init(enum OplChip chip) {
    const int rate = 49716;
    OPL3_Reset(&chips[chip], rate);
    return rate;
}

void dos_opl_write(enum OplChip chip, int reg, uint8_t value) {
    OPL3_WriteRegBuffered(&chips[chip], (uint16_t)reg, value);
}

void dos_opl_frame(enum OplChip chip, int *left, int *right) {
    int16_t out[2];
    OPL3_Generate(&chips[chip], out);
    int gain = chip == OPL_GAME ? 2 : 1;
    *left = (int)out[0] * gain;
    *right = (int)out[1] * gain;
}
