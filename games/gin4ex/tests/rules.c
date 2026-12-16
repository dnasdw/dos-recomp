// Enter the original scenario selector's INT 33h event procedure directly.
#include <stdio.h>
#include <SDL3/SDL.h>
#include "host.h"
#include "cdrom.h"

static uint8_t ram[MEM_SIZE];

static bool check_disc(const char *path, FILE *out) {
    CPU c;
    cpu_init(&c);
    c.ax = 0x1500;
    if (!cd_multiplex(&c) || c.bx != 1 || c.cx != 3)
        return false;
    c.ax = 0x150b;
    if (!cd_multiplex(&c) || !c.ax || c.bx != 0xadad)
        return false;
    c.ax = 0x150b;
    c.cx = 2;
    if (!cd_multiplex(&c) || c.ax || c.bx != 0xadad)
        return false;
    c.ah = 0x0e;
    c.dl = 3;
    char *cd = "file", *local = "C:\\file";
    if (!cd_dos(&c) || cd_path(&cd) != 3 || cd_path(&local) != 2 || strcmp(local, "file"))
        return false;
    SDL_IOStream *iso = SDL_IOFromFile(path, "rb");
    if (!iso || !cd_mount(iso))
        return false;
    SDL_CloseIO(iso);
    SDL_IOStream *a = cd_open("./g4xstr.exe"), *b = cd_open("G4XSTR.EXE");
    uint8_t buf[64];
    if (!a || !b || cd_open("../G4XSTR.EXE") || cd_open("G4X.ENV") ||
        SDL_SeekIO(a, -32, SDL_IO_SEEK_END) < 0 || SDL_ReadIO(a, buf, 64) != 32 ||
        SDL_ReadIO(b, buf + 32, 32) != 32 || SDL_WriteIO(b, buf, 1) != 0)
        return false;
    SDL_CloseIO(a);
    SDL_CloseIO(b);
    SDL_free(cd_image);
    return fwrite(buf, sizeof buf, 1, out) == 1;
}

int main(int argc, char **argv) {
    if (argc != 4)
        return 1;
    FILE *in = fopen(argv[1], "rb"), *out = fopen(argv[2], "wb");
    if (!in || !out || !check_disc(argv[3], out))
        return 2;
    const Image *im = &images[2];
    uint16_t event[3];
    while (fread(event, sizeof event, 1, in)) {
        memset(ram, 0, sizeof ram);
        memcpy(ram + im->base * 16, im->data, im->size);
        CPU c;
        cpu_init(&c);
        c.mem = ram;
        c.ss = c.sp = 0x8000;
        c.cs = 0x9d1;
        c.ip = 0x2ff;
        c.cx = event[0];
        c.dx = event[1];
        c.bx = event[2];
        c.si = c.cx - 320;
        c.di = c.dx - 200;
        mem_write8(&c, 0x1133, 0x611, 1);
        mem_write8(&c, 0x1133, 0x546, 1);
        push16(&c, 0xffff);
        push16(&c, 0xffff);
        for (int i = 0; c.cs != 0xffff; i++) {
            if (i == 4096)
                return 3;
            im->step(&c);
        }
        if (c.sp != 0x8000 || !fwrite(ram + 0x11330 + 0x53e, 8, 1, out))
            return 4;
    }
    fclose(in);
    return fclose(out) != 0;
}
