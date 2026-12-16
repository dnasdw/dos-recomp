#define GAME_TITLE "天使帝國 II"
#define GAME_ID "Angel2"
#define GAME_ARCHIVE "UN.SWF"
#define IMAGE_COUNT 47
#define SCREEN_WIDTH 640
#define SCREEN_HEIGHT 350
#define MOUSE_SCALE 8
#define BLOCKS_PER_MS 1800
#ifdef SDL_PLATFORM_IOS
#define SETUP_WINDOW angel2_ios_window
#endif
void enter_overlay(CPU *);
