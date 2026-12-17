#pragma once
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif
enum OplChip { OPL_GAME, OPL_MIDI, OPL_CHIPS };
int dos_opl_init(enum OplChip chip);
void dos_opl_write(enum OplChip chip, int reg, uint8_t value);
void dos_opl_frame(enum OplChip chip, int *left, int *right);
#ifdef __cplusplus
}
#endif
