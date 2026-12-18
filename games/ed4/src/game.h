#define GAME_TITLE "英雄傳說 IV 朱紅血"
#define GAME_ID "ED4"
#define GAME_ARCHIVE "CD/ED4.CUE"
#define IMAGE_COUNT 10
#define FIRST_IMAGE 8
#define DOS_DOUBLE_MODE13 1
#define SCREEN_WIDTH 640
#define SCREEN_HEIGHT 400
#define MOUSE_SCALE 1
#define BLOCKS_PER_MS 1600
#define DOS_TICKS_PER_MS 4
// INT 64h installs its Sound Blaster handler below the active overlay.
#define DOS_DSP_IRQ (8 + (mem_read16(&cpu, images[3].base, 0x4d0) & 7))
#define DOS_READONLY_ASSETS 1
#define DOS_CDROM 1
#define DOS_CD_AUDIO 1
