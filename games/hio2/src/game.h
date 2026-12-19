#define GAME_TITLE "緋王傳 II"
#define GAME_ID "HIO2"
#define GAME_ARCHIVE "HIO.EXE"
#define IMAGE_COUNT 5
#define SCREEN_WIDTH 640
#define SCREEN_HEIGHT 400
#define MOUSE_SCALE 8
#define BLOCKS_PER_MS 1200
#define DOS_READONLY_ASSETS
#define DOS_TICKS_PER_MS 4
// HIOSYS installs both the detection and playback IRQs in its resident segment.
#define DOS_DSP_IRQ (8 + mem_read8(&cpu, images[0].base, 0x0f18))
