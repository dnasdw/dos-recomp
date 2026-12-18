"""Derive slot-one checkpoints from the 189 campaign saved by the game."""

from struct import pack_into, unpack_from


def city(number):
    return 446 + 74 * (number - 1)


def officer(index):
    return 21585 + 49 * index


def roster(data, number):
    index, = unpack_from("<H", data, city(number) + 2)
    seen = set()
    while index != 0xFFFF:
        assert index < 600 and index not in seen
        seen.add(index)
        yield index
        index, = unpack_from("<H", data, officer(index))


def govern(data, cities):
    # City links are offsets from file byte 84. The ruler's seat stays first.
    for number, following in zip(cities, cities[1:] + [None]):
        addr = city(number)
        pack_into("<H", data, addr, city(following) - 84 if following else 0)
        data[addr + 28] = 0
        for index in roster(data, number):
            pos = officer(index)
            data[pos + 22:pos + 24] = bytes((number - 1, 0))
            if index != 13:
                if data[pos + 12] == 0:  # Former ruler becomes a general.
                    data[pos + 12] = 2
                data[pos + 21] = 100


def province(saved, *, advisor=False):
    data = bytearray(saved)
    assert list(roster(data, 2)) == [13, 60, 61] and not list(roster(data, 1))
    pack_into("<H", data, officer(60), 0xFFFF)
    pack_into("<H", data, city(1) + 2, 61)
    govern(data, [2, 1])
    if advisor:
        for index in roster(data, 2):
            pos = officer(index)
            pack_into("<H", data, pos + 2, 10000)
            data[pos + 13:pos + 19] = bytes([95] * 6)
            data[pos + 28:pos + 30] = bytes([95] * 2)
        data[officer(60) + 12] = 1
    return data


def frontier(saved):
    """Leave Xiangping neutral. Occupation and victory must happen in play."""
    data = bytearray(saved)
    cities = list(range(2, 47))
    assert not list(roster(data, 1))
    original = [index for number in cities for index in roster(data, number)]
    reserves = []
    for number in cities:
        staff = list(roster(data, number))
        if len(staff) > 3:
            reserves.extend(staff[3:])
            pack_into("<H", data, officer(staff[2]), 0xFFFF)
    for number in cities:
        if not list(roster(data, number)):
            index = reserves.pop()
            pack_into("<H", data, city(number) + 2, index)
            pack_into("<H", data, officer(index), 0xFFFF)
            data[officer(index) + 12] = 3
    for index in reversed(reserves):
        number = saved[officer(index) + 22] + 1
        tail = list(roster(data, number))[-1]
        pack_into("<H", data, officer(tail), index)
        pack_into("<H", data, officer(index), 0xFFFF)
    govern(data, cities)
    assigned = [index for number in cities for index in roster(data, number)]
    assert sorted(assigned) == sorted(original) and len(assigned) == len(set(assigned))

    # Copy the unused faction template and rebuild the monthly order table.
    for index in range(1, 18):
        start = 4400 + 48 * index
        data[start:start + 48] = saved[5264:5312]
    data[155] = 1
    data[5408:5450] = bytes(42)
    pack_into("<H", data, 5408, 4400 - 84)
    data[5473] = 0
    return data


def siege(saved):
    data = bytearray(saved)
    for index in roster(data, 5):
        pos = officer(index)
        pack_into("<H", data, pos + 2, 100 if index == 0 else 0)
        data[pos + 28:pos + 30] = bytes((5, 5))
    pack_into("<HI", data, city(5) + 20, 10, 100)
    return data


def settlement(saved, month, *, year=189, shortage=False):
    data = bytearray(saved)
    pack_into("<HB", data, 10, year, month)
    pack_into("<HB", data, 152, year, month - 1)
    if shortage:
        data[city(2) + 43] = 0
        pack_into("<HI", data, city(2) + 20, 0, 0)
    return data
