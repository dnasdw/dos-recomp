#include "port.h"
#include "step.h"

enum { FRAME_WIDTH = 1024, FRAME_HEIGHT = 768 };
#include "window32.h"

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
    int scale = 0;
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
        window = dos_open_window("Magic Dynasty", 320, 200, scale);
        if (!window)
            fail("Window creation failed: %s", SDL_GetError());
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
                        .interrupt = window_service};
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
    dos_close_window();
    SDL_Quit();
    return rc;
}
