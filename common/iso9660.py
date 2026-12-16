"""Read individual files from the primary ISO 9660 volume at build time."""

from struct import unpack_from

SECTOR = 2048


def extent(image, record):
    block, size = unpack_from("<I4xI", record, 2)
    start = block * SECTOR
    if (
        record[1]
        or record[25] & 128
        or record[26]
        or record[27]
        or start + size > len(image)
    ):
        raise ValueError("Invalid or unsupported ISO extent")
    return memoryview(image)[start : start + size]


def root_record(image):
    for at in range(16 * SECTOR, len(image) - SECTOR + 1, SECTOR):
        descriptor = image[at : at + SECTOR]
        if descriptor[1:7] != b"CD001\x01" or descriptor[0] == 255:
            break
        if descriptor[0] == 1:
            record = descriptor[156:]
            if unpack_from("<H", descriptor, 128)[0] != SECTOR or record[0] != 34:
                raise ValueError("Unsupported ISO volume")
            return record
    raise ValueError("Missing ISO volume")


def iso_file(image, name):
    record = root_record(image)
    for part in name.upper().replace("\\", "/").split("/"):
        if not record[25] & 2 or part in ("", ".."):
            raise FileNotFoundError(name)
        if part == ".":
            continue
        directory = extent(image, record)
        pos = 0
        while pos < len(directory):
            length = directory[pos]
            if not length:
                pos = (pos // SECTOR + 1) * SECTOR
                continue
            record = directory[pos : pos + length]
            if (
                len(record) != length
                or length < 34
                or record[32] + 33 > length
                or pos % SECTOR + length > SECTOR
            ):
                raise ValueError("Invalid ISO directory")
            pos += length
            entry = bytes(record[33 : 33 + record[32]]).split(b";")[0]
            if entry.upper() == part.encode("ascii"):
                break
        else:
            raise FileNotFoundError(name)
    if record[25] & 2:
        raise IsADirectoryError(name)
    return bytes(extent(image, record))
