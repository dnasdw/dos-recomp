#include "port.h"
#include "step.h"

enum { FRAME_WIDTH = 320, FRAME_HEIGHT = 200 };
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
        if (op == 'f')
            fprintf(trace, "map=%u x=%d y=%d dir=%d size=%u,%u disc=%u\n",
                    MEM32(0x491368), MEM32(0x488254), MEM32(0x488240), MEM32(0x4910f4),
                    MEM16(0x49184e), MEM16(0x491850), MEM8(0x492557));
        if (op == 'f') {
            unsigned level = MEM8(0x49171e);
            fprintf(trace, "hp=%u mp=%u cash=%u level=%u xp=%u next=%u steps=%u\n",
                    MEM16(0x49171f), MEM16(0x491727), MEM32(0x4899b4), level, MEM32(0x49172d),
                    level ? MEM32(0x447e90 + (level - 1) * 24) : 0, MEM16(0x49226a));
        }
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
        window = dos_open_window("SHK3", 320, 200, scale);
        if (!window)
            fail("Window creation failed: %s", SDL_GetError());
    }
    start_audio(replay_mode);
    dos32_on_retrace = frame;
    dos32_config cfg = {.root = SDL_GetBasePath(),
                        .cwd = "\\",
                        .args = "",
                        .progname = "C:\\SHK3_.EXE",
                        .image = program,
                        .image_base = 0x400000,
                        .image_size = program_size,
                        .entry = ENTRY,
                        .stack = STACK,
                        .log = getenv("SHK3_TRACE") != NULL,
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
