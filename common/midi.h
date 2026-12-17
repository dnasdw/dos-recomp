#pragma once
#include <stdbool.h>
#include <stdint.h>

// An explicit SoundFont is required for deterministic replay with MIDI.
bool dos_midi_init(unsigned rate, const char *soundfont, bool headless);
void dos_midi_close(void);

// MPU-401 data (also used by DSP command 38h) and command/status ports.
void dos_midi_write_data(uint8_t value);
void dos_midi_write_cmd(uint8_t value);
uint8_t dos_midi_read_data(void);
uint8_t dos_midi_read_status(void);

void dos_midi_mix(int *left, int *right);
unsigned dos_midi_count(void);
