#pragma once
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif
int dos_opl_init(void);
void dos_opl_write(int reg, uint8_t value);
void dos_opl_frame(int *left, int *right);
#ifdef __cplusplus
}
#endif
