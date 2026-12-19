#include "port.h"
#include "step.h"

enum { FRAME_WIDTH = 1024, FRAME_HEIGHT = 768 };
static void pointer(int x, int y, int buttons) {
    pointer_x = x;
    pointer_y = y;
    dos32_mouse(x, y, buttons);
}

#define dos32_mouse pointer
#include "window32.h"
#undef dos32_mouse
#include "logo.h"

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
            pointer(x, y, b);
        else
            fail("Invalid replay event");
        op = 0;
    }
}

static int parse_scale(const char *s) {
    char *end;
    long n = strtol(s, &end, 10);
    if (*end || n < 1 || n > INT_MAX / 640)
        fail("Invalid scale");
    return (int)n;
}

int main(int argc, char **argv) {
    int scale = 0;
    bool replay_mode = false;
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
        dos32_virtual_clock = 1;
    } else {
        window = dos_open_window("\xe9\xbe\x99\xe8\x85\xbe\xe4\xb8\x89\xe5\x9b\xbd", 640, 480, scale);
        if (!window)
            fail("Window creation failed: %s", SDL_GetError());
    }
    logo();
    start_audio(replay_mode);
    dos32_on_retrace = frame;
    dos32_config cfg = {.root = SDL_GetBasePath(),
                        .cwd = "\\DTK",
                        .args = "LJY&CJP",
                        .image = program,
                        .image_base = 0x400000,
                        .image_size = program_size,
                        .log = getenv("DTK_TRACE") != NULL,
                        .interrupt = service};
    // SANMAIN starts the ending only on the campaign victory return code.
    const struct {
        const char *path;
        uint32_t entry, stack;
    } children[] = {
        {"C:\\DTK\\SANBEGIN.XXX", SANBEGIN_ENTRY, SANBEGIN_STACK},
        {"C:\\DTK\\SANGOW.XXX", SANGOW_ENTRY, SANGOW_STACK},
        {"C:\\DTK\\SANEND.XXX", SANEND_ENTRY, SANEND_STACK},
    };
    int rc = 0;
    for (unsigned i = 0; i < SDL_arraysize(children) && !dos32_quit; ++i) {
        cfg.progname = children[i].path;
        cfg.entry = children[i].entry;
        cfg.stack = children[i].stack;
        rc = dos32_run(&cfg);
        close_files();
        if (trace)
            fprintf(trace, "%s returned %d at %d\n", cfg.progname, rc, tick);
        if (i == 2 && rc == 1)
            rc = 0;
        if (rc == 255 || (i == 1 && rc != 0x42))
            break;
    }
    if (rc == 0x21)
        rc = 0;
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
    dos_close_window();
    SDL_Quit();
    return rc;
}
