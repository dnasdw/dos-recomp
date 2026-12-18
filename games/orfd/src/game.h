#define GAME_TITLE "天晴傳"
#define GAME_ID "ORFD"
#define GAME_ARCHIVE "OR.DAT"
#define IMAGE_COUNT 8
#define SCREEN_WIDTH 640
#define SCREEN_HEIGHT 400
#define MOUSE_SCALE 1
#define BLOCKS_PER_MS 1200
#define DOS_TICKS_PER_MS 4
#define DOS_REUSE_MEMORY
#define DOS_READONLY_ASSETS
#define DOS_EMS_DEVICE
#define DOS_DSP_IRQ 13
#define DOS_BIOS_SERVICE
#define DOS_PORT_CLOSE() close_disc()
#define DOS_PCM_MIX(l, r) mix_disc(rate, l, r)
