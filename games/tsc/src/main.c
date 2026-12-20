#include "port.h"
#include "step.h"

enum { FRAME_WIDTH = 640, FRAME_HEIGHT = 480 };

// The input routines at 424F30h and 42543Eh read the BIOS data area
// directly. Preserve the BIOS scan and ASCII pair in its 16-word ring.
static void key_event(int scan, int down) {
    static const char keys[2][59] = {
        "\0\0331234567890-=\b\tqwertyuiop[]\r\0asdfghjkl;'\140\0\\zxcvbnm,./\0*\0 ",
        "\0\033!@#$%^&*()_+\b\tQWERTYUIOP{}\r\0ASDFGHJKL:\"\176\0|ZXCVBNM<>?\0*\0 ",
    };
    if (scan < 1 || scan >= 128)
        return;
    dos32_key(scan, down);
    if (!down || scan == 42 || scan == 54 || scan == 29 || scan == 56)
        return;
    unsigned tail = MEM16(0x41c);
    unsigned next = tail == 0x3c ? 0x1e : tail + 2;
    if (tail >= 0x1e && tail <= 0x3c && next != MEM16(0x41a)) {
        unsigned ch = scan < 58 ? keys[!!(MEM8(0x417) & 3)][scan] : 0;
        MEM16(0x400 + tail) = scan << 8 | ch;
        MEM16(0x41c) = next;
    }
}

#define dos32_key key_event
#include "window32.h"
#undef dos32_key
#include "publisher.h"
#include "logo.h"

static bool introduction;

static void retrace(void) {
    if (!tick)
        MEM16(0x41a) = MEM16(0x41c) = 0x1e;
    frame();
}

static void replay(void) {
    if (introduction) {
        if (tick == 500 || tick == 1300) {
            static uint32_t pixels[480][640];
            int w, h;
            if (!dos32_frame(&pixels[0][0], 640, 480, &w, &h) || w != 640 || h != 480)
                fail("Missing INTRO picture");
            save_picture(tick == 500 ? "intro1.bmp" : "intro2.bmp", pixels);
        }
        if (tick == 12000)
            fail("INTRO did not return");
        return;
    }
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
            key_event(x, b);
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
    if (*end || n < 1 || n > INT_MAX / FRAME_WIDTH)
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
        window = dos_open_window("世纪末商业革命", FRAME_WIDTH, FRAME_HEIGHT, scale);
        if (!window)
            fail("Window creation failed: %s", SDL_GetError());
    }
    if (!publisher_logo()) {
        dos_close_window();
        SDL_Quit();
        return 0;
    }
    start_audio(replay_mode);
    dos32_on_retrace = retrace;
    dos32_config cfg = {.root = SDL_GetBasePath(),
                        .cwd = "\\",
                        .args = "",
                        .progname = "C:\\MAIN.EXE",
                        .image = program,
                        .image_base = 0x400000,
                        .image_size = program_size,
                        .entry = ENTRY,
                        .stack = STACK,
                        .log = getenv("TSC_TRACE") != NULL,
                        .interrupt = window_service};
    dos32_config intro = cfg;
    intro.progname = "C:\\INTRO.EXE";
    intro.args = "0";
    intro.entry = INTRO_ENTRY;
    intro.stack = INTRO_STACK;
    introduction = true;
    int rc = dos32_run(&intro);
    if (trace)
        fprintf(trace, "INTRO returned %d at %d\n", rc, tick);
    if (!dos32_quit) {
        introduction = false;
        g_backedges = 0;
        direction = fpu_cmp = 1;
        tick = 0;
        rc = dos32_run(&cfg);
    }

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
