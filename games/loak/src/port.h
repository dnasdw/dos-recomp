#pragma once
#include <stdio.h>
#include <SDL3/SDL.h>
#include "dos32.h"

void fail(const char *format, ...);
void close_files(void);
void start_audio(bool replay);
void end_audio(FILE *trace);
void mix_frame(void);
SDL_IOStream *game_file(const char *name, const char *mode);
SDL_IOStream *disc_file(const char *name);
int service(int n, dos32_regs *r);

void select_disc(unsigned n);
bool miles(uint32_t pc, uint32_t *result, uint32_t sp);
