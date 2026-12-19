"""Exercise the game menus, a cold reload, the ending and compiled DOS blocks."""

import struct

from common import replay as runs
from .smoke import START, campaign, click, frame, key

SAVE = (click(2450, 616, 456) + click(2590, 545, 435) + click(2710, 300, 205)
        + click(2800, 425, 150) + "2920 f\n2940 q\n")


def load(slot):
    return (START + click(1100, 310, 245) + click(1180, 365, 180)
            + click(1380, 300, 185 + 20 * slot) + click(1450, 425, 150) + key(1850, 28))


def clicks(points):
    return "".join(click(*p) for p in points)


# Walk east to the city gate, take all four officers, 100 troops and
# 100 gold. Follow the road through the pass and save on the coast.
DEPART = clicks([
    (2000, 260, 399), (2220, 432, 198), (2460, 448, 199), (2600, 376, 266),
    (2750, 376, 294), (2900, 245, 188), (2990, 311, 277), (3050, 310, 297),
])
MARCH = clicks([
    (3200, 565, 119), (3600, 410, 357), (3800, 218, 252), (4000, 247, 410),
    (4200, 26, 237), (4400, 152, 108), (4600, 82, 233), (4800, 246, 90),
    (5000, 31, 204), (5200, 121, 234), (5400, 247, 417),
])
COAST = clicks([
    (5600, 247, 407), (5800, 247, 405), (6000, 248, 410), (6200, 30, 239),
    (6400, 32, 235), (6600, 210, 390), (6800, 228, 405), (7000, 30, 245),
    (7200, 614, 455), (7300, 545, 435), (7400, 290, 225), (7500, 425, 149),
])


def expedition(exe, run):
    route = load(1) + DEPART + "3140 f\n" + MARCH + "5580 f\n" + COAST
    runs.replay(exe, run, route + "7700 f\n7720 q\n")
    frame(run, 3140, "b66b8a3cc27905373be00f68c6a2073fb64f095599682fba18c11c340aae606d")
    frame(run, 5580, "707895bd77fdafc6a608009e5c2a18cdc77a35b3294e4bedd8cb2722bd86552c")
    frame(run, 7700, "a55a62f139c0d4c6e21e97e3defd76e5691852db7e25bb405be7a63f90ee04aa")

    # Move the group west to the approach to Beiping (325, 28) from
    # BIGMAP.EVT. The header and all five 71-byte actor records carry
    # tile coordinates. Preserve formation, resources and event state.
    slot = run / "DATA/SANDATA2.SAV"
    data = bytearray(slot.read_bytes())
    original = bytes(data)
    offsets = [43, *range(287, 572, 71)]
    xs = (343, 343, 344, 345, 346, 347)
    for offset, x in zip(offsets, xs):
        if struct.unpack_from("<HH", data, offset) != (x, 26):
            raise AssertionError("Unexpected coastal formation")

    def position(left, row):
        for offset, x in zip(offsets, xs):
            struct.pack_into("<HH", data, offset, left + x - xs[0], row)
        slot.write_bytes(data)

    position(328, 26)
    battle = (load(2) + clicks([
        (2010, 153, 302), (2430, 209, 160), (2550, 165, 182), (2650, 491, 161),
        (2730, 438, 192), (2820, 375, 159), (2950, 514, 117),
    ]) + "3220 f\n" + click(3250, 190, 292) + "3320 f\n" + click(3350, 270, 293)
        + click(3500, 293, 218) + "3720 f\n" + click(3820, 578, 293))
    runs.replay(exe, run, battle + "4700 f\n9500 f\n11000 f\n11020 q\n")
    frame(run, 3220, "7a5dbab3911a43a852b096c0e2a6595b21e2c2b70efd3047aa17876a66b37bea")
    frame(run, 3320, "001707f45e9eb1b445a176c5836de800e7a523835147d2a4997596b413854056")
    frame(run, 3720, "400843b6fc81bcc21abcb30d49cf46ee70cf41a12d0516fa94d0aad1ea744653")
    frame(run, 4700, "cb96f9b0ef63d93e260ab904f91849ee781ffbad028ebd7484b875180954234e")
    frame(run, 9500, "68f3d50240b3043415523e2d30b0cce6fa3932317acdd67be97a18c0bb911310")
    frame(run, 11000, "8f53f8419d67dc22831a4f531ce5949ed3ce1ba4cedda6bd9be46e1cc5f41261")

    # Treasure 4 is at (208,94). The comparison at 40E34Bh accepts
    # Manhattan distance two. A second search cannot collect it again.
    search = load(2) + click(2010, 562, 346) + "2080 f\n"
    position(206, 94)
    trace = runs.replay(exe, run, search + click(2190, 240, 390) + "2300 f\n"
                        + click(2410, 562, 346) + "2500 f\n2520 q\n")
    if "pcm=0 " in trace or "exit 0 tick 2520" not in trace:
        raise AssertionError(trace)
    frame(run, 2080, "2e8d8a9e324da8d63db5adf77767f37b89d286f478a4709d5fc817f6e17f6af6")
    frame(run, 2300, "34cebe913a7de6a37eadb239e93b9ea25213b2100fdf17eedb079a63acd3e5b4")
    frame(run, 2500, "0da9d3b4b02dc12f631ce986b13633140ebaea0ca8b93501095bdb6dc002cf5b")

    position(205, 94)
    trace = runs.replay(exe, run, search + "2100 q\n")
    if "pcm=0 " not in trace or "exit 0 tick 2100" not in trace:
        raise AssertionError(trace)
    frame(run, 2080, "32706c1f2a8af9c6023624a882b19c8874726f0a5a95fd4b2d6d0aedf52bbeb9")

    return original


EXIT = (click(2040, 616, 456) + click(2170, 605, 433) + "2250 f\n"
        + click(2340, 175, 315) + "2650 q\n")


def check(exe, game, work):
    run = campaign(exe, game, work, SAVE)
    data = (run / "DATA/SANDATA1.SAV").read_bytes()
    if (len(data) != 47921 or data[:18] != b"data\\sandata1.sav\0"
            or struct.unpack_from("<5H", data, 19) != (0, 0, 187, 2, 1)
            or struct.unpack_from("<II", data, 233) != (88000, 15000)):
        raise AssertionError("Unexpected city save")
    frame(run, 2920, "12c442c5674c0f018d84fca6336b69459a981cb1df935b1a10ef8f28047cca86")
    trace = runs.replay(exe, run, load(1) + "1990 f\n" + EXIT)
    if "exit 0 tick" not in trace or "2650 q" in trace:
        raise AssertionError(trace)
    frame(run, 1990, "a5484f4c9d1f61bdad54a0a2f0f74cd2de3c9c0227403f3147b92a909cdd2d24")
    frame(run, 2250, "aec431026cbbd7f08c5a1b9b025ee36fa8a3583ba52ebb87db845af517bbe650")

    from . import orders

    world = expedition(exe, run)
    orders.check(exe, game, work, load, data, world)
    if runs.coverage_dir:
        from . import paths

        return paths.check(exe, game, runs.coverage_dir)
