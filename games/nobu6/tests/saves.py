"""Prepare menu-loadable campaigns from the game's own 1534 save in slot three."""

import struct

SLOT = 1295 + 2 * 93758
OFFICERS = 2786
CASTLES = 37366
CORPS = 46140
CLANS = 50634


def campaign(saved, *, clan=1, season=0, year=1534, gold=None, points=None, ready=False):
    data = bytearray(saved)
    body = memoryview(data)[SLOT:SLOT + 93758]
    assert body[:3] == bytes((80, 0, 0))
    # Both the menu header and the full campaign store years since 1454.
    for at in (347, SLOT):
        struct.pack_into("<HB", data, at, year - 1454, season)
    _, corps, city = struct.unpack_from("<HHH", body, CLANS + (clan - 1) * 22)
    struct.pack_into("<HHH", body, 2608, clan, corps, city)
    struct.pack_into("<H", body, 2760, corps)
    order = list(struct.unpack_from("<67H", body, 2614))
    first, other = order.index(1), order.index(clan)
    order[first], order[other] = order[other], order[first]
    struct.pack_into("<67H", body, 2614, *order)
    if ready:
        body[CASTLES + (city - 1) * 33 + 31] = 3
    at = CORPS + (corps - 1) * 21
    if gold is not None:
        struct.pack_into("<H", body, at + 11, gold)
    if points is not None:
        body[at + 10] = points
    return data


def expedition(saved):
    data = campaign(saved)
    # Strengthen Kakizaki and reduce the Nanbu garrisons. Keep both
    # armies' command structure, locations and officers intact.
    for index in (0, 1, 2, 3, 4, 5, 7):
        data[SLOT + OFFICERS + 47 * index + 29] = 90 if index < 2 else 1
    struct.pack_into("<H", data, SLOT + CORPS + 13, 6500)
    return data


def unification(saved, *, complete):
    """MAIN checks all 214 castle owners at 3633:1A54, including vacant castle 178."""
    data = campaign(saved)
    body = memoryview(data)[SLOT:SLOT + 93758]
    # Leave the capital first. Relink the castles and transfer the serving
    # officers to the remaining clan and corps, keeping each garrison local.
    cities = [10] + [i for i in range(1, 215) if i not in (10, 178)]
    if complete:
        cities.append(178)
    for prev, city, following in zip([0] + cities, cities, cities[1:] + [-1]):
        at = CASTLES + (city - 1) * 33
        struct.pack_into("<hh", body, at, prev, following)
        struct.pack_into("<H", body, at + 17, 1)
    for index in range(500):
        at = OFFICERS + index * 47 + 21
        clan, _, city = struct.unpack_from("<hhh", body, at)
        if 1 <= clan <= 67 and 1 <= city <= 214:
            struct.pack_into("<hh", body, at, 1, 1)
    # Use the original vacant record formats and terminate the turn list.
    body[CORPS + 21:CORPS + 97 * 21] = bytes(body[CORPS + 99 * 21:CORPS + 100 * 21]) * 96
    body[CLANS + 22:CLANS + 67 * 22] = bytes(body[CLANS + 67 * 22:CLANS + 68 * 22]) * 66
    struct.pack_into("<73h", body, 2614, 1, *([-1] * 72))
    return data
