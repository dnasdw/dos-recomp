// Store swapped channels and a marker in the unscaled intermediate texture.
#version 140
#ifdef VERTEX
in vec4 a_position;
in vec2 TexCoord;
uniform mat4 MVPMatrix;
out vec2 uv;

void main() {
    gl_Position = MVPMatrix * a_position;
    uv = TexCoord;
}
#elif defined(FRAGMENT)
in vec2 uv;
out vec4 frag;
uniform sampler2D rubyTexture;
uniform vec2 rubyTextureSize, rubyInputSize, rubyOutputSize;
uniform int FrameDirection, rubyFrameCount;

void main() {
    vec2 src = rubyFrameCount == 0 ? vec2(320, 200) : vec2(640, 480);
    vec2 dst = rubyFrameCount == 0 ? vec2(800, 500) : vec2(800, 600);
    bool valid = rubyInputSize == src && rubyTextureSize == src &&
                 rubyOutputSize == dst && FrameDirection == 1;
    frag = valid ? vec4(texture(rubyTexture, uv).bgr, 0.5) : vec4(0);
}
#endif
