"""Original XMS call sites and reference states for the 26 DOS images."""

from common.tests.paths import AX, BP, BX, DI, DS, ES, SS, XMS, put

COUNTS = dict(enumerate((
    178, 300, 75, 859, 211, 138, 186, 284, 333, 785, 1348, 4079, 9251,
    656, 963, 980, 1531, 373, 434, 447, 378, 330, 312, 401, 87, 390,
)))
SERVICES = {
    (module, cs, ip): XMS
    for module, cs, sites in (
        (2, 0x700, (0x2F, 0xB2, 0xCB, 0x4D1, 0x5B2, 0x613)),
        (4, 0x1300, (0x2EA, 0x6FD, 0x752, 0x81D, 0x846)),
        (25, 0xB00, (0xCDD, 0xF2D, 0x128D, 0x1AE7, 0x1B10)),
    )
    for ip in sites
}

EXTRA = {"keyboard": [(1, 0x300, 0x1173)]}


def setup(key, block, variant, state, ram):
    module, cs, ip = key
    if module == 1 and ip in (0xB9C, 0x1173):
        # Chain IRQ0 and IRQ1 to the resident IRET stub.
        put(ram, cs, 0xAE1 if ip == 0xB9C else 0xACD, 0x1066, cs)
    elif module == 3 and ip in (0x251, 0x292):
        # The CRT calls a far initializer through the record at ES:BX.
        put(ram, state[ES], state[BX] + 2, 0x561, cs)
    elif key == (11, 0x2000, 0x7F99):
        # Divide 500 gold by a price of 100 for the first spell.
        state[AX] = 0
        put(ram, state[SS], state[BP] - 0x12, 0)
        put(ram, state[DS], 0x820, 100)
        put(ram, state[DS], 0x9E6, 500, 0)
        put(ram, state[DS], 0xAA, state[ES])
    elif module == 25 and 0xDBE <= ip <= 0xDD8:
        # Track zero. The generic DI would alias the DEC instruction itself.
        state[DI] = 0
