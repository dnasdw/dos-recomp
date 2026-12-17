// Read-only ISO 9660 primary volume. Each DOS handle gets its own position
// within one extent. No host path is ever constructed from a CD filename.
#define CD_SECTOR 2048
static uint8_t *cd_image;
static size_t cd_size;
static const uint8_t *cd_root;
static unsigned current_drive = 2;

// C: is the port's local file policy. D: belongs exclusively to the ISO.
static unsigned cd_path(char **name) {
    char *path = *name;
    unsigned drive = current_drive;
    if (path[0] && path[1] == ':') {
        drive = SDL_toupper(path[0]) - 'A';
        path += 2;
    }
    if (*path == '/' || *path == '\\')
        path++;
    *name = path;
    return drive;
}

static bool cd_dos(CPU *c) {
    switch (c->ah) {
    case 0x0e:
        if (c->dl == 2 || c->dl == 3)
            current_drive = c->dl;
        c->al = 4;
        return true;
    case 0x19:
        c->al = current_drive;
        return true;
    case 0x36: {
        unsigned drive = c->dl ? c->dl - 1 : current_drive;
        c->ax = drive == 2 || drive == 3 ? 1 : 0xffff;
        c->bx = drive == 3 ? 0 : 32768;
        c->cx = CD_SECTOR;
        c->dx = drive == 3 ? SDL_min(cd_size / CD_SECTOR, 65535) : 65535;
        return true;
    }
    case 0x47:
        mem_write8(c, c->ds, c->si, 0);
        return true;
    }
    return false;
}

static uint32_t cd_word32(const uint8_t *p) {
    uint32_t value;
    memcpy(&value, p, sizeof value);
    return SDL_Swap32LE(value);
}

static const uint8_t *cd_extent(const uint8_t *r, size_t *size) {
    uint64_t start = (uint64_t)cd_word32(r + 2) * CD_SECTOR;
    *size = cd_word32(r + 10);
    if (r[1] || (r[25] & 128) || r[26] || r[27] || start + *size > cd_size)
        return NULL;
    return cd_image + start;
}

static bool cd_mount(SDL_IOStream *file) {
    cd_image = SDL_LoadFile_IO(file, &cd_size, false);
    if (!cd_image)
        return false;
    for (size_t i = 16; i < cd_size / CD_SECTOR; ++i) {
        const uint8_t *p = cd_image + i * CD_SECTOR;
        if (memcmp(p + 1, "CD001\1", 6) || *p == 255)
            break;
        if (*p == 1) {
            size_t size;
            const uint8_t *root = p + 156;
            if (p[128] || p[129] != 8 || root[0] != 34 || !(root[25] & 2) ||
                !cd_extent(root, &size) || !size)
                break;
            cd_root = root;
            return true;
        }
    }
    SDL_free(cd_image);
    cd_image = NULL;
    return false;
}

static SDL_IOStream *cd_open(const char *path) {
    if (!cd_root || !*path || strstr(path, "..") || strchr(path, ':'))
        return NULL;
    const uint8_t *record = cd_root;
    while (*path) {
        if (path[0] == '.' && (path[1] == '/' || path[1] == '\\')) {
            path += 2;
            continue;
        }
        size_t len = strcspn(path, "/\\"), size;
        const uint8_t *dir = cd_extent(record, &size);
        if (!dir || !(record[25] & 2) || !len)
            return NULL;
        record = NULL;
        for (size_t pos = 0; pos < size;) {
            const uint8_t *r = dir + pos;
            if (!*r) {
                pos += CD_SECTOR - pos % CD_SECTOR;
                continue;
            }
            if (*r < 34 || *r > size - pos || *r > CD_SECTOR - pos % CD_SECTOR || r[32] > *r - 33)
                return NULL;
            size_t n = 0;
            while (n < r[32] && r[33 + n] != ';')
                n++;
            if (len == n && !SDL_strncasecmp(path, (const char *)r + 33, n)) {
                record = r;
                break;
            }
            pos += *r;
        }
        if (!record)
            return NULL;
        path += len;
        if (*path)
            path++;
    }
    size_t size;
    const uint8_t *data = cd_extent(record, &size);
    return data && !(record[25] & 2) ? SDL_IOFromConstMem(data, size) : NULL;
}

#ifdef DOS_CD_AUDIO
#include "cd_audio.h"
#endif

static bool cd_multiplex(CPU *c) {
    switch (c->ax) {
    case 0x1100:
        c->al = 0xff;
        break;
    case 0x1500:
        c->bx = 1;
        c->cx = 3;
        break;
    case 0x150b:
        c->ax = c->cx == 3;
        c->bx = 0xadad;
        break;
#ifdef DOS_CD_AUDIO
    case 0x1510:
        cd_request(c);
        break;
#endif
    default:
        return false;
    }
    return true;
}
