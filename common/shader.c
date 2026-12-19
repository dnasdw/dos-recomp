#include "shader.h"

#ifdef DOS_OPENGL
#define SDL_OPENGL_1_FUNCTION_TYPEDEFS
#include <SDL3/SDL_opengl.h>
#include <string.h>

// Resolve even GL 1.x at runtime so the portable builds need no OpenGL SDK.
#define GL_FUNCTIONS(X) \
    X(ActiveTexture, ACTIVETEXTURE) \
    X(AttachShader, ATTACHSHADER) \
    X(BindBuffer, BINDBUFFER) \
    X(BindFramebuffer, BINDFRAMEBUFFER) \
    X(BindTexture, BINDTEXTURE) \
    X(BindVertexArray, BINDVERTEXARRAY) \
    X(BufferData, BUFFERDATA) \
    X(CheckFramebufferStatus, CHECKFRAMEBUFFERSTATUS) \
    X(Clear, CLEAR) \
    X(CompileShader, COMPILESHADER) \
    X(CreateProgram, CREATEPROGRAM) \
    X(CreateShader, CREATESHADER) \
    X(DeleteShader, DELETESHADER) \
    X(Disable, DISABLE) \
    X(DrawArrays, DRAWARRAYS) \
    X(EnableVertexAttribArray, ENABLEVERTEXATTRIBARRAY) \
    X(FramebufferTexture2D, FRAMEBUFFERTEXTURE2D) \
    X(GenBuffers, GENBUFFERS) \
    X(GenFramebuffers, GENFRAMEBUFFERS) \
    X(GenTextures, GENTEXTURES) \
    X(GenVertexArrays, GENVERTEXARRAYS) \
    X(GetAttribLocation, GETATTRIBLOCATION) \
    X(GetError, GETERROR) \
    X(GetProgramInfoLog, GETPROGRAMINFOLOG) \
    X(GetProgramiv, GETPROGRAMIV) \
    X(GetShaderInfoLog, GETSHADERINFOLOG) \
    X(GetShaderiv, GETSHADERIV) \
    X(GetUniformLocation, GETUNIFORMLOCATION) \
    X(LinkProgram, LINKPROGRAM) \
    X(ShaderSource, SHADERSOURCE) \
    X(TexImage2D, TEXIMAGE2D) \
    X(TexParameteri, TEXPARAMETERI) \
    X(TexSubImage2D, TEXSUBIMAGE2D) \
    X(Uniform1i, UNIFORM1I) \
    X(Uniform2f, UNIFORM2F) \
    X(UniformMatrix4fv, UNIFORMMATRIX4FV) \
    X(UseProgram, USEPROGRAM) \
    X(VertexAttribPointer, VERTEXATTRIBPOINTER) \
    X(VertexAttrib4f, VERTEXATTRIB4F) \
    X(Viewport, VIEWPORT)

#define DECLARE(name, type) PFNGL##type##PROC name;
static struct {
    GL_FUNCTIONS(DECLARE)
} gl;
#undef DECLARE

static bool load_functions(void) {
#define LOAD(name, type) \
    gl.name = (PFNGL##type##PROC)SDL_GL_GetProcAddress("gl" #name); \
    if (!gl.name) return SDL_SetError("Missing gl" #name);
    GL_FUNCTIONS(LOAD)
#undef LOAD
    return true;
}

typedef struct {
    GLuint program, vao;
    GLint frame, input_size, texture_size, output_size, original_size;
} Pass;

typedef struct {
    GLuint id;
    int w, h;
} Texture;

static struct {
    SDL_GLContext context;
    bool core, scale_last;
    Pass first, second;
    Texture source, intermediate;
    GLuint fbo;
    Uint32 frame;
} shader;

// Preserve the version directive before defining the stage, including for files
// with an initial license comment. Core contexts use GLSL 150 as in cnc-ddraw.
static const char *version_line(const char *s) {
    for (;;) {
        while (SDL_isspace(*s))
            s++;
        if (!strncmp(s, "//", 2)) {
            s = strchr(s, '\n');
            if (!s)
                return NULL;
        } else if (!strncmp(s, "/*", 2)) {
            s = strstr(s + 2, "*/");
            if (!s)
                return NULL;
            s += 2;
        } else {
            return !strncmp(s, "#version", 8) ? s : NULL;
        }
    }
}

static bool compile(GLuint program, const char *path, const char *source, GLenum stage) {
    const char *version = version_line(source);
    const char *body = version ? strchr(version, '\n') : source;
    if (!body)
        return SDL_SetError("%s: missing shader body", path);
    const char *header = shader.core ? "#version 150" : "#version 130";
    GLint length = -1;
    if (version && !(shader.core && (!strncmp(version, "#version 130", 12) ||
                                     !strncmp(version, "#version 140", 12)))) {
        header = version;
        length = (GLint)(body - version);
    }
    const char *define = stage == GL_VERTEX_SHADER ? "\n#define VERTEX\n" : "\n#define FRAGMENT\n";
    const GLchar *strings[] = {header, define, body};
    GLint lengths[] = {length, -1, -1};
    GLuint id = gl.CreateShader(stage);
    gl.ShaderSource(id, 3, strings, lengths);
    gl.CompileShader(id);
    GLint ok = 0;
    gl.GetShaderiv(id, GL_COMPILE_STATUS, &ok);
    if (ok)
        gl.AttachShader(program, id);
    else {
        char log[2048] = "";
        gl.GetShaderInfoLog(id, sizeof log, NULL, log);
        SDL_SetError("%s (%s): %s", path, stage == GL_VERTEX_SHADER ? "vertex" : "fragment", log);
    }
    gl.DeleteShader(id);
    return ok != 0;
}

static GLint uniform(GLuint program, const char *name, const char *alias) {
    GLint location = gl.GetUniformLocation(program, name);
    return location < 0 ? gl.GetUniformLocation(program, alias) : location;
}

static bool load_pass(Pass *pass, const char *path, bool final) {
    char *file = SDL_LoadFile(path, NULL);
    if (!file)
        return false;
    const char *source = !strncmp(file, "\xef\xbb\xbf", 3) ? file + 3 : file;
    GLuint program = pass->program = gl.CreateProgram();
    bool ok = compile(program, path, source, GL_VERTEX_SHADER) &&
              compile(program, path, source, GL_FRAGMENT_SHADER);
    SDL_free(file);
    if (!ok)
        return false;
    gl.LinkProgram(program);
    GLint linked = 0;
    gl.GetProgramiv(program, GL_LINK_STATUS, &linked);
    if (!linked) {
        char log[2048] = "";
        gl.GetProgramInfoLog(program, sizeof log, NULL, log);
        return SDL_SetError("%s (link): %s", path, log);
    }

    gl.UseProgram(program);
    // A missing uniform has location -1, which glUniform ignores.
    gl.Uniform1i(uniform(program, "Texture", "rubyTexture"), 0);
    gl.Uniform1i(gl.GetUniformLocation(program, "PassPrev2Texture"), 1);
    gl.Uniform1i(uniform(program, "FrameDirection", "rubyFrameDirection"), 1);
    pass->frame = uniform(program, "FrameCount", "rubyFrameCount");
    pass->input_size = uniform(program, "InputSize", "rubyInputSize");
    pass->texture_size = uniform(program, "TextureSize", "rubyTextureSize");
    pass->output_size = uniform(program, "OutputSize", "rubyOutputSize");
    pass->original_size = gl.GetUniformLocation(program, "PassPrev2TextureSize");
    static const GLfloat identity[16] = {1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1};
    gl.UniformMatrix4fv(gl.GetUniformLocation(program, "MVPMatrix"), 1, GL_FALSE, identity);

    // Source row zero is the top of the DOS screen. Keep it at texture y=0
    // through the intermediate pass, flipping only for the window.
    const GLfloat top = final ? 1 : -1;
    const GLfloat vertices[] = {-1, top, 0, 0,  1, top, 1, 0,
                                -1,-top, 0, 1,  1,-top, 1, 1};
    GLuint buffer;
    gl.GenVertexArrays(1, &pass->vao);
    gl.BindVertexArray(pass->vao);
    gl.GenBuffers(1, &buffer);
    gl.BindBuffer(GL_ARRAY_BUFFER, buffer);
    gl.BufferData(GL_ARRAY_BUFFER, sizeof vertices, vertices, GL_STATIC_DRAW);
    GLint position = gl.GetAttribLocation(program, "VertexCoord");
    if (position < 0)
        position = gl.GetAttribLocation(program, "a_position");
    if (position >= 0) {
        gl.VertexAttribPointer(position, 2, GL_FLOAT, GL_FALSE, 4 * sizeof(GLfloat), NULL);
        gl.EnableVertexAttribArray(position);
    }
    GLint tex = gl.GetAttribLocation(program, "TexCoord");
    if (tex >= 0) {
        gl.VertexAttribPointer(tex, 2, GL_FLOAT, GL_FALSE, 4 * sizeof(GLfloat),
                               (const void *)(2 * sizeof(GLfloat)));
        gl.EnableVertexAttribArray(tex);
    }
    GLint color = gl.GetAttribLocation(program, "COLOR");
    if (color < 0)
        color = gl.GetAttribLocation(program, "Color");
    if (color >= 0)
        gl.VertexAttrib4f(color, 1, 1, 1, 1);
    return true;
}

static void init_texture(Texture *texture, GLint filter) {
    gl.GenTextures(1, &texture->id);
    gl.BindTexture(GL_TEXTURE_2D, texture->id);
    gl.TexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, filter);
    gl.TexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, filter);
    gl.TexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE);
    gl.TexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
}

static bool init_shader(const char *path) {
    if (!load_functions())
        return false;
    char *next = NULL;
    if (SDL_asprintf(&next, "%s.pass1", path) < 0)
        return false;
    bool two = SDL_GetPathInfo(next, NULL);
    bool ok = load_pass(&shader.first, path, !two) && (!two || load_pass(&shader.second, next, true));
    SDL_free(next);
    if (!ok)
        return false;

    GLint filter = SDL_strcasestr(path, "bilinear.glsl") ? GL_LINEAR : GL_NEAREST;
    init_texture(&shader.source, filter);
    if (two) {
        // Some pairs encode per-source-pixel data in the intermediate RGBA channels.
        shader.scale_last = SDL_strcasestr(path, "xbrz-freescale-multipass.glsl") ||
                            SDL_strcasestr(path, "-pass1scale");
        init_texture(&shader.intermediate, filter);
        gl.GenFramebuffers(1, &shader.fbo);
        gl.BindFramebuffer(GL_FRAMEBUFFER, shader.fbo);
        gl.FramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D,
                                shader.intermediate.id, 0);
        gl.BindFramebuffer(GL_FRAMEBUFFER, 0);
    }
    gl.Disable(GL_DITHER);
    return gl.GetError() == GL_NO_ERROR || SDL_SetError("Cannot initialize shader %s", path);
}

SDL_Window *shader_open(const char *title, int w, int h, SDL_WindowFlags flags, const char *path) {
    SDL_Window *window = NULL;
    // Drivers without a core profile may still support GLSL 130 and FBOs.
    for (int core = 1; core >= 0; --core) {
        SDL_GL_SetAttribute(SDL_GL_CONTEXT_MAJOR_VERSION, 3);
        SDL_GL_SetAttribute(SDL_GL_CONTEXT_MINOR_VERSION, core ? 2 : 0);
        SDL_GL_SetAttribute(SDL_GL_CONTEXT_PROFILE_MASK, core ? SDL_GL_CONTEXT_PROFILE_CORE : 0);
        window = SDL_CreateWindow(title, w, h, flags | SDL_WINDOW_OPENGL | SDL_WINDOW_HIDDEN);
        if (window) {
            shader.context = SDL_GL_CreateContext(window);
            if (shader.context) {
                shader.core = core;
                break;
            }
            SDL_DestroyWindow(window);
            window = NULL;
        }
    }
    SDL_GL_ResetAttributes();
    if (!window)
        return NULL;
    if (!init_shader(path)) {
        char error[2304];
        SDL_strlcpy(error, SDL_GetError(), sizeof error);
        shader_close();
        SDL_DestroyWindow(window);
        SDL_SetError("%s", error);
        return NULL;
    }
    SDL_GL_SetSwapInterval(0);
    if (!(flags & SDL_WINDOW_HIDDEN))
        SDL_ShowWindow(window);
    return window;
}

static void bind_texture(Texture *texture, int w, int h, GLint format) {
    gl.BindTexture(GL_TEXTURE_2D, texture->id);
    if (texture->w != w || texture->h != h) {
        texture->w = w;
        texture->h = h;
        gl.TexImage2D(GL_TEXTURE_2D, 0, format, w, h, 0, GL_BGRA, GL_UNSIGNED_BYTE, NULL);
    }
}

static void draw_pass(const Pass *pass, const Texture *input, SDL_Rect viewport, SDL_Rect output) {
    gl.Viewport(viewport.x, viewport.y, viewport.w, viewport.h);
    gl.UseProgram(pass->program);
    gl.BindVertexArray(pass->vao);
    gl.BindTexture(GL_TEXTURE_2D, input->id);
    gl.Uniform1i(pass->frame, shader.frame);
    gl.Uniform2f(pass->input_size, (float)input->w, (float)input->h);
    gl.Uniform2f(pass->texture_size, (float)input->w, (float)input->h);
    gl.Uniform2f(pass->output_size, (float)output.w, (float)output.h);
    gl.Uniform2f(pass->original_size, (float)shader.source.w, (float)shader.source.h);
    gl.DrawArrays(GL_TRIANGLE_STRIP, 0, 4);
}

bool shader_draw(const void *pixels, int w, int h, SDL_Rect viewport, int output_h) {
    viewport.y = output_h - viewport.y - viewport.h;
    // Ignore X in the host's little-endian XRGB8888 pixels, sampling opaque RGB.
    bind_texture(&shader.source, w, h, GL_RGB8);
    gl.TexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, w, h, GL_BGRA, GL_UNSIGNED_BYTE, pixels);
    gl.Clear(GL_COLOR_BUFFER_BIT);
    if (shader.second.program) {
        SDL_Rect intermediate = {0, 0, shader.scale_last ? w : viewport.w,
                                       shader.scale_last ? h : viewport.h};
        bind_texture(&shader.intermediate, intermediate.w, intermediate.h, GL_RGBA8);
        gl.BindFramebuffer(GL_FRAMEBUFFER, shader.fbo);
        if (gl.CheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE)
            return SDL_SetError("Incomplete shader framebuffer");
        gl.Clear(GL_COLOR_BUFFER_BIT);
        draw_pass(&shader.first, &shader.source, intermediate, viewport);
        gl.BindFramebuffer(GL_FRAMEBUFFER, 0);
        gl.ActiveTexture(GL_TEXTURE1);
        gl.BindTexture(GL_TEXTURE_2D, shader.source.id);
        gl.ActiveTexture(GL_TEXTURE0);
        draw_pass(&shader.second, &shader.intermediate, viewport, viewport);
    } else {
        draw_pass(&shader.first, &shader.source, viewport, viewport);
    }
    ++shader.frame;
    GLenum error = gl.GetError();
    return error == GL_NO_ERROR || SDL_SetError("OpenGL drawing error 0x%x", error);
}

void shader_close(void) {
    // This private context owns every GL object and shares none with SDL's renderer.
    if (shader.context)
        SDL_GL_DestroyContext(shader.context);
    SDL_zero(shader);
}
#endif
