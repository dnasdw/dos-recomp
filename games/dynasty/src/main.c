#include "port.h"
#include "step.h"
#include "scancode.h"
#include <limits.h>

static SDL_Window *window;
static SDL_Renderer *renderer;
static SDL_Texture *texture;
static uint32_t pixels[1024 * 768];
static int width, height, tick, scale;
static bool pressed[128];
static FILE *script, *trace;
extern const char notices[];

static void present(bool dump) {
    int w, h;
    if (!dos32_frame(pixels, 1024, 768, &w, &h))
        return;
    if (dump) {
        char name[32];
        snprintf(name, sizeof name, "frame%d.bmp", tick);
        SDL_Surface *s = SDL_CreateSurfaceFrom(w, h, SDL_PIXELFORMAT_XRGB8888, pixels, w * 4);
        if (!s || !SDL_SaveBMP_IO(s, game_file(name, "wb"), true))
            fail("%s", SDL_GetError());
        SDL_DestroySurface(s);
        return;
    }
    if (!texture || w != width || h != height) {
        if (texture)
            SDL_DestroyTexture(texture);
        width = w;
        height = h;

        SDL_SetRenderLogicalPresentation(renderer, w, h, SDL_LOGICAL_PRESENTATION_LETTERBOX);
        texture = SDL_CreateTexture(renderer, SDL_PIXELFORMAT_XRGB8888, SDL_TEXTUREACCESS_STREAMING,
                                    w, h);
        if (!texture)
            fail("%s", SDL_GetError());
        SDL_SetTextureScaleMode(texture, SDL_SCALEMODE_NEAREST);
    }
    SDL_UpdateTexture(texture, NULL, pixels, w * 4);
    SDL_RenderClear(renderer);
    SDL_RenderTexture(renderer, texture, NULL, NULL);
    SDL_RenderPresent(renderer);
}

static void replay(void) {
    static int at;
    static char op;
    for (;;) {
        if (!op && fscanf(script, "%d %c", &at, &op) != 2)
            fail("Missing replay end");
        if (at > tick)
            break;
        int x, y, b;
        fprintf(trace, "%d %c pc=%x mode=%x\n", tick, op, g_cur_func, dos32_video_mode());
        fflush(trace);
        if (op == 'q') {
            dos32_quit = 1;
            break;
        }
        if (op == 'f')
            present(true);
        else if (op == 'k' && fscanf(script, "%d%d", &x, &b) == 2)
            dos32_key(x, b);
        else if (op == 'm' && fscanf(script, "%d%d%d", &x, &y, &b) == 3)
            dos32_mouse(x, y, b);
        else
            fail("Invalid replay event");
        op = 0;
    }
}

static void frame(void) {
    ++tick;
    mix_frame();
    if (script) {
        replay();
        return;
    }
    SDL_Event e;
    while (SDL_PollEvent(&e)) {
        if (e.type == SDL_EVENT_QUIT || e.type == SDL_EVENT_WINDOW_CLOSE_REQUESTED)
            dos32_quit = 1;
        if (e.type == SDL_EVENT_WINDOW_FOCUS_LOST) {
            for (int i = 1; i < 128; i++) {
                if (pressed[i])
                    dos32_key(i, 0);
                pressed[i] = false;
            }
        }
        if (e.type == SDL_EVENT_KEY_DOWN || e.type == SDL_EVENT_KEY_UP) {
            int sc = scan_code(e.key.scancode);
            if (sc == 87 || (sc == 28 && (e.key.mod & SDL_KMOD_ALT))) {
                if (e.key.down && !e.key.repeat)
                    SDL_SetWindowFullscreen(window,
                                            !(SDL_GetWindowFlags(window) & SDL_WINDOW_FULLSCREEN));
            } else if (sc && pressed[sc] != e.key.down) {
                pressed[sc] = e.key.down;
                dos32_key(sc, e.key.down);
            }
        }
    }
    float x, y;
    Uint32 b = SDL_GetMouseState(&x, &y);
    SDL_RenderCoordinatesFromWindow(renderer, x, y, &x, &y);
    if (width && height)
        dos32_mouse(SDL_clamp((int)x, 0, width - 1), SDL_clamp((int)y, 0, height - 1),
                    (b & SDL_BUTTON_LMASK ? 1 : 0) | (b & SDL_BUTTON_RMASK ? 2 : 0));
    present(false);
}

static void open_window(void) {
    int w = 320, h = 200;
    SDL_Rect bounds;
    if (!scale && SDL_GetDisplayUsableBounds(SDL_GetPrimaryDisplay(), &bounds)) {
        scale = SDL_min((bounds.w - 16) / w, SDL_min(1080, bounds.h - 48) / h);
        if (scale < 1) {
            w = SDL_min(w, bounds.w);
            h = SDL_min(h, bounds.h);
        }
    }
    scale = SDL_max(1, scale);
    if (!SDL_CreateWindowAndRenderer("Magic Dynasty", w * scale, h * scale, SDL_WINDOW_RESIZABLE, &window,
                                     &renderer))
        fail("%s", SDL_GetError());
    SDL_HideCursor();
}

static int parse_scale(const char *s) {
    char *end;
    long n = strtol(s, &end, 10);
    if (*end || n < 1 || n > INT_MAX / 320)
        fail("Invalid scale");
    return (int)n;
}

// The DOS launcher asks COMMAND.COM to stay in the current directory.
// No guest command is forwarded to the host shell.
static int command(const char *path, const char *tail) {
    return !SDL_strcasecmp(path, "C:\\COMMAND.COM") && !strcmp(tail, "/c cd .") ? 0 : -1;
}

int main(int argc, char **argv) {
    bool replay_mode = false;
    char tail[16] = "";
    for (int i = 1; i < argc; i++) {
        if (!strcmp(argv[i], "--licenses")) {
            puts(notices);
            return 0;
        } else if (!strcmp(argv[i], "--replay"))
            replay_mode = true;
        else if (!strcmp(argv[i], "--scale") && i + 1 < argc)
            scale = parse_scale(argv[++i]);
        else if (!strncmp(argv[i], "--scale=", 8))
            scale = parse_scale(argv[i] + 8);
        else
            fail("Unknown option %s", argv[i]);
    }
    if (!SDL_Init(replay_mode ? 0 : SDL_INIT_VIDEO))
        fail("%s", SDL_GetError());
    if (replay_mode) {
#ifdef _WIN32
        _putenv_s("DOS32_EPOCH", "946684800");
#else
        setenv("DOS32_EPOCH", "946684800", 1);
#endif
        char path[1024];
        snprintf(path, sizeof path, "%sreplay.txt", SDL_GetBasePath());
        script = fopen(path, "r");
        snprintf(path, sizeof path, "%strace.txt", SDL_GetBasePath());
        trace = fopen(path, "w");
        if (!script || !trace)
            fail("Replay files unavailable");
        // A special replay may use the original program's stage=N argument.
        // Normal launches and menu-loaded saves always get an empty DOS tail.
        int at, stage;
        char op;
        if (fscanf(script, "%d %c", &at, &op) == 2 && !at && op == 'e') {
            if (fscanf(script, "%d", &stage) != 1 || stage < 1 || stage > 12)
                fail("Invalid campaign stage");
            snprintf(tail, sizeof tail, "stage=%d", stage);
        } else {
            rewind(script);
        }
        dos32_virtual_clock = 1;
    } else {
        open_window();
    }
    start_audio(replay_mode);
    dos32_on_retrace = frame;
    dos32_on_exec = command;
    dos32_config cfg = {.root = SDL_GetBasePath(),
                        .cwd = "\\DYNASTY",
                        .args = tail,
                        .progname = "C:\\DYNASTY\\GAME.EXE",
                        .image = program,
                        .image_base = 0x400000,
                        .image_size = program_size,
                        .entry = ENTRY,
                        .stack = STACK,
                        .log = getenv("DYNASTY_TRACE") != NULL,
                        .interrupt = service};
    int rc = dos32_run(&cfg);
    close_files();
    end_audio(trace);
    if (script) {
        fprintf(trace, "exit %d tick %d\n", rc, tick);
        fclose(script);
        fclose(trace);
#ifdef DOS_COVERAGE
        SDL_IOStream *out = game_file("blocks.bin", "wb");
        if (!out || SDL_WriteIO(out, hits, sizeof hits) != sizeof hits || !SDL_CloseIO(out))
            fail("coverage");
#endif
    }
    if (texture)
        SDL_DestroyTexture(texture);
    if (renderer)
        SDL_DestroyRenderer(renderer);
    if (window)
        SDL_DestroyWindow(window);
    SDL_Quit();
    return rc;
}
