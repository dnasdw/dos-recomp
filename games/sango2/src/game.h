#define GAME_TITLE "吞食天地 II"
#define GAME_ID "SANGO2"
#define GAME_ARCHIVE "MAP3"
#define IMAGE_COUNT 10
#define SCREEN_WIDTH 320
#define SCREEN_HEIGHT 200
// The mode 13h mouse driver returns 640 horizontal units and 200 rows.
#define MOUSE_SCALE 2
#define MOUSE_SCALE_Y 1
#define BLOCKS_PER_MS 1800
#define BIOS_KEYBOARD
#define DOS_MOUSE_CURSOR
#define DOS_DSP_E2
#define DOS_READONLY_ASSETS
#define DOS_VGA_70HZ
void xms(CPU *);
