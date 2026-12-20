"""Boot the original launcher with a fresh writable C: and an ISO on D:."""

import hashlib
import re

from common.replay import directory, replay

from ..generate import package_assets

BOOT = """500 m 315 178 0
520 m 315 178 1
620 m 315 178 0
1000 f 0 0 1
1600 m 280 230 1
1750 m 280 230 0
2000 k 0 0 1
2100 k 0 0 129
2500 m 221 210 1
2650 m 221 210 0
3000 k 0 0 1
3100 k 0 0 129
4000 k 0 0 28
4100 k 0 0 156
6000 f 0 0 2
"""


def prepare(game, work):
    run = directory(work)
    package_assets(game, run)
    return run


def click(t, x, y):
    return "".join(
        f"{t + dt} m {x} {y} {button}\n" for dt, button in [(0, 0), (35, 1), (145, 0)]
    )


def scenario(number):
    return BOOT + "".join(
        click(*event)
        for event in [
            (6200, 123, 313),
            (7700, 272, 79 + 20 * number),
            (9200, 222, 77),
            (10600, 467, 279),
            (12500, 172, 325),
            (14500, 509, 370),
            (18200, 430, 261),
        ]
    )


def frames(run, trace, expected):
    for number, (module, digest) in expected.items():
        assert f"frame {number} module {module} " in trace, trace[-500:]
        data = (run / f"frame{number}.raw").read_bytes()
        actual = hashlib.sha256(data).hexdigest()
        assert actual == digest, (number, actual)


def check(exe, game, work):
    run = prepare(game, work)
    trace = replay(exe, run, "10000 p 0 0 3\n" + BOOT)
    assert re.search(r"prelude PCM [1-9]\d+ peak [1-9]", trace)
    frames(run, trace, {3: (12, "ae4e255c558f5e684350ff0f57482d558f2e0e7b44b7c4ac3f3bbd7586c83389")})
    assert re.findall(r"^\d+ load (\d+)", trace, re.MULTILINE) == [
        "12",
        "10",
        "11",
        "0",
        "1",
        "2",
        "3",
        "4",
    ]
    assert "mouse 1f 09d1:02ff" in trace and "cd bgm418.o \n" in trace
    assert re.search(r"OPL [1-9]\d+ PCM 0 peak [1-9]", trace)
    frames(
        run,
        trace,
        {
            1: (2, "2cf40a1b619f8db064a2f0050d5e97ece7c870629138899b1b0446803c65e17d"),
            2: (4, "138735aebbdee97bd13db23e6708f9c41fbb3cbcb808bc47cd325775e998d5a2"),
        },
    )
    print("Verified FM setup, CD opening, mouse registration and title menu")
