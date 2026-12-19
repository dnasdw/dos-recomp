#include "display.h"
#include "shader.h"
#include <stdio.h>
#include <string.h>
#define SDL_OPENGL_1_FUNCTION_TYPEDEFS
#include <SDL3/SDL_opengl.h>

#define CHECK(expr)                                                                                \
    do {                                                                                           \
        if (!(expr)) {                                                                             \
            fprintf(stderr, "Display test failed at line %d: %s (%s)\n", __LINE__, #expr,          \
                    SDL_GetError());                                                               \
            return 1;                                                                              \
        }                                                                                          \
    } while (0)

static int settings(void) {
    DosConfig config = dos_parse_config(NULL, "");
    CHECK(!config.fullscreen && !config.crt && !config.scale && !*config.shader && config.volume == 100);
    SDL_Rect area = {0, 0, 3840, 2160};
    SDL_Point size = dos_window_size(320, 200, 0, &config, &area);
    CHECK(size.x == 1600 && size.y == 1000);
    size = dos_window_size(640, 350, 0, &config, &area);
    CHECK(size.x == 1920 && size.y == 1050);
    SDL_Rect small = {0, 0, 300, 190};
    size = dos_window_size(320, 200, 0, &config, &small);
    CHECK(size.x == 300 && size.y == 190);

    char text[] = "\xef\xbb\xbf; comment\r\n window_mode = windowed \r\nscale=2.5\n"
                  "crt_4_3=true\nshader=My Shaders/fsr.glsl\nvolume=0\n";
    config = dos_parse_config(text, "game/");
    CHECK(!config.fullscreen && config.crt && config.scale == 2.5 && config.volume == 0);
    CHECK(!strcmp(config.shader, "game/My Shaders/fsr.glsl"));
    size = dos_window_size(320, 200, 0, &config, &area);
    CHECK(size.x == 800 && size.y == 600);
    size = dos_window_size(320, 200, 2, &config, &area);
    CHECK(size.x == 640 && size.y == 480);

    char fullscreen[] = "window_mode=borderless\nscale=0.5\nvolume=42\nshader=/fx.glsl\n";
    config = dos_parse_config(fullscreen, "game/");
    CHECK(config.fullscreen && config.volume == 42 && !strcmp(config.shader, "/fx.glsl"));
    size = dos_window_size(320, 200, 0, &config, &area);
    CHECK(size.x == 1600 && size.y == 1000);
    config.fullscreen = false;
    size = dos_window_size(320, 200, 0, &config, &area);
    CHECK(size.x == 160 && size.y == 100);

    char invalid[] = "window_mode=no\nscale=nan\nscale=-1\nscale=1e309\nscale=2x\n"
                     "crt_4_3=maybe\nvolume=-1\nvolume=101\nvolume=1.5\n";
    SDL_SetLogPriority(SDL_LOG_CATEGORY_APPLICATION, SDL_LOG_PRIORITY_WARN);
    config = dos_parse_config(invalid, "");
    SDL_ResetLogPriorities();
    CHECK(!config.fullscreen && !config.crt && !config.scale && config.volume == 100);
    SDL_Rect dst = dos_viewport(320, 200, false, 1920, 1080);
    CHECK(dst.x == 96 && !dst.y && dst.w == 1728 && dst.h == 1080);
    dst = dos_viewport(320, 200, true, 1920, 1080);
    CHECK(dst.x == 240 && !dst.y && dst.w == 1440 && dst.h == 1080);
    dst = dos_viewport(640, 480, false, 800, 800);
    CHECK(!dst.x && dst.y == 100 && dst.w == 800 && dst.h == 600);
    return 0;
}

// Optional real-driver test. Use a red upper half and a blue lower half to
// detect flipped coordinates, swapped channels, or a missing final pass.
static int exercise_shader(const char *path) {
    printf("Testing %s\n", path);
    SDL_Window *window = shader_open("GLSL test", 800, 600, SDL_WINDOW_HIDDEN, path);
    CHECK(window);
    PFNGLREADPIXELSPROC read_pixels = (PFNGLREADPIXELSPROC)SDL_GL_GetProcAddress("glReadPixels");
    CHECK(read_pixels);
    static Uint32 pixels[640 * 480];
    for (int i = 0; i < 2; ++i) {
        int w = i ? 640 : 320, h = i ? 480 : 200;
        for (int n = 0; n < w * h; ++n)
            pixels[n] = n < w * h / 2 ? 0xff0000 : 0x0000ff;
        SDL_Rect dst = dos_viewport(w, h, false, 800, 600);
        CHECK(shader_draw(pixels, w, h, dst, 600));
        Uint8 top[4], bottom[4], edge[4];
        read_pixels(400, 450, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE, top);
        read_pixels(400, 150, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE, bottom);
        read_pixels(400, 10, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE, edge);
        CHECK(top[0] > top[2] && bottom[2] > bottom[0]);
        if (!i)
            CHECK(!edge[0] && !edge[1] && !edge[2]);
    }
    shader_close();
    SDL_DestroyWindow(window);
    return 0;
}

int main(int argc, char **argv) {
    if (settings())
        return 1;
    puts("Verified desktop configuration, scaling and aspect ratios");
    if (argc > 1) {
        CHECK(SDL_Init(SDL_INIT_VIDEO));
        for (int i = 1; i < argc; ++i)
            if (exercise_shader(argv[i]))
                return 1;
        SDL_Quit();
    }
    return 0;
}
