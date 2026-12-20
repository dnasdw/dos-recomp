"""Menu replays. Times are VGA ticks. A bare tick records a frame.

A scan code taps a key, x,y[,button] clicks the mouse. Use k+ / k- and
m<button>,x,y for individual key transitions and mouse drag samples.
"""

import hashlib
import struct
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from common import replay as runs
from .smoke import click, key, prepare

STAGES = range(1, 13)
CREATE = (
    "980,160,102 1250,1 1370,1 1500,1 1640,1 1780,1 1920,1 2060,1 "
    "2190 2280,68 2420,155,78 2550 2610,105,43 2690,30 2730,28 2800,212,174 2950"
)
LOAD = "980,160,123 1170,100,43 1240,212,174"
OPTIONS = (
    "1730,68 1820,155,138 1910 1960,159,143 2070,68 2170,155,117 2270,211,73 "
    "2330,154,107 2390,181,137 2450,220,164 2530 2850 4050"
)
END = "1800 2020 2220 2300,1 2520 2600,1 2800 3120"
INTERLUDE = "2500 3800 4900 5100,1 5700 5900,1 6200 6400,1 7000"
AUDIO = "980,160,102 1060 1250,1 1370,1 1500,1 1750 2440"
BUILD = (
    "1730,155,50 1820,183,176 1900 1950,233,178 2010 2070,184,150 "
    "2300,135,88 2420 2700 3500 5500"
)
ACTIONS = {
    **{f"ba{i}": (i, OPTIONS) for i in STAGES},
    "play12": (12, "2030 4700 9100 14900 21000"),
    **{f"sustain{i}": (i, "2210 6000 14500 21100 27000 36000 45800 56500 63200") for i in range(1, 11)},
    # Mission three continues past defeat to the title screen.
    "aftermath3": (3, "2210 6000 14500 21100 27000 36000 45800 56500 63200 78500 108000 134000"),
    **{f"hp{i}": (9, "1690 1730,155,50 1800 1850,208,176 1940 2100 2790 4150") for i in (499, 500, 999, 1000)},
    **{
        f"heal{i}": (9, "1730,255,63 1830,209,177 1910 1940,225,53 2000 2470 3250 4440 5190 5440,225,53 5670")
        for i in (200, 1535, 1536)
    },
    **{
        f"arms{i}": (
            9,
            "1730,155,50 1820,183,176 1900,m0,184,177 1990 2040,184,177 2130 "
            "2250,m0,195,54 4450 6100,195,54 6230 6500,186,152 6710 "
            f"6810,{183 + i % 2 * 26},{151 + i // 2 * 26} 7000 7350 8820 11320",
        )
        for i in range(4)
    },
    "edit": (
        7,
        "1730,68 1810,155,78 1990,115,151 2080,30 2110,48 2140,46 2180,71 2200,77 "
        "2240,82 2280,32 2300 2320,79 2350,75 2380,83 2410,15 2450,57 2490,33 2520 "
        "2540,1 2620 2730,97,175 2900",
    ),
    "limit": (
        7,
        "1730,68 1810,155,78 1990,115,151 2070,2 2093,3 2116,4 2139,5 2162,6 2185,7 "
        "2208,8 2231,9 2254,10 2277,11 2300,2 2323,3 2346,4 2369,5 2392,6 2415,7 2438,8 "
        "2461,9 2484,10 2507,11 2530,2 2553,3 2576,4 2599,5 2622,6 2645,7 2668,8 2691,9 "
        "2714,10 2737,11 2800 2840,71 2880,83 2920,32 2960,28 3000 3070,212,174 3200",
    ),
    "names": (
        7,
        "1730,68 1810,155,78 1990,115,151 2080,60 2140,30 2180,32 2220,31 2250,57 2300 "
        "2340,61 2400,30 2430,22 2460,7 2510,57 2560 2600,2 2640,28 2670 2760,212,174 "
        "2900",
    ),
    "story": (
        1,
        "2550 3200,1 3440 3700,1 4100 4450,1 5000 5850 6730 8100 9900",
    ),
    "house1": (
        9,
        "1730,155,50 1820,183,176 1900,m0,208,151 1990 2040,208,151 2130 2250,m0,209,48 "
        "4150 6050,212,46 6190 6400,184,150 6620 6860,185,150 7040 8350",
    ),
    "raise2": (
        9,
        "1730,155,50 1820,183,176 1900,m0,234,151 1990 2040,234,151 2130 2250,m0,195,54 "
        "4450 6100,195,54 6230 6500,186,152 6710 7520 8260",
    ),
    "learn1": (
        9,
        "1730,155,50 1820,210,151 1880,m0,210,151 1950 1990,210,151 2110 2920 4400 5480 "
        "6290 6520,211,151 6820 6900,256,64 7100 7300,232,153 7580,228,52 7700 8200",
    ),
    "learn3": (
        9,
        "1730,155,50 1820,210,151 1880,m0,210,177 1950 1990,210,177 2110 2920 4400 5480 "
        "6290 6520,211,151 6820 6900,256,64 7100 7300,232,153 7580,228,52 7700 8200",
    ),
    "specialist0": (
        9,
        "1730,255,63 1800 1820,m0,184,151 1910 1950,184,151 2040 2160,219,88 2300 2750 "
        "3320 4280",
    ),
    "harbor": (
        9,
        "1730,155,50 1820,183,176 1900,208,177 2100,m0,155,135 2900,m0,168,90 3500 4700 "
        "5300,m0,193,135 5550,m0,170,117 5900 6100,182,94 6340 7010 8200 8300,181,151 "
        "8630 8820,182,151 9760 10900 13200 13800,157,117 14400,184,175 14900 17300",
    ),
    "garrison": (
        9,
        "1730,253,62 1800,213,153 1900,146,35 2200 3450 5500 5680,155,50 5800,184,176 "
        "5980,232,174 6290 8840 9990,208,42 10350 10990,210,35 11500 11800,183,151 12400 "
        "14100",
    ),
    **{f"vict{i}": (i, INTERLUDE) for i in (3, 6, 9, 12)},
    "won": (1, END),
    "lost": (1, END),
    "danger": (3, INTERLUDE),
    "music00": (0, AUDIO),
    "music30": (0, AUDIO),
    **{f"price{i}": (9, BUILD) for i in (699, 700, 701)},
    "place": (9, BUILD + " 5670,136,89 5830 5950,40,61 6240 6780 8450"),
    "market": (
        9,
        "1730,155,50 1820,183,150 1900,191,69 1940,305,84 1980,190,101 2020 2060,276,163 "
        "2150 2200,209,151 2290 2350,180,175 2420",
    ),
    "town": (
        9,
        "1730,155,50 1820,184,177 1940 1980,210,177 2080 2160,183,151 2240",
    ),
    "ship": (
        9,
        "1730,165,110 1810,184,176 1910 2020,184,176 2100 2490 4200",
    ),
    "recruit": (
        9,
        "1730,93,53 1820,183,177 1900 1980,182,177 2060 2150,182,150 2350 3850",
    ),
    "worker": (
        9,
        "1730,78,80 1820 1860,181,151 1920 1980,208,151 2060 2100,132,106 2320",
    ),
    "sail": (
        11,
        "1730,144,99 1820,186,177 1930,114,104 1980 2090,115,102,2 2190 2450,80,42 2580 "
        "2640,209,151 2920",
    ),
    "target": (
        7,
        "1730,98,41 1830,207,151 1930,155,86 2120 2300,188,91,2 2520 2830 3600",
    ),
    "forge": (
        6,
        "1730,146,42 1810 1920,185,151 2030 2160,183,178 2240 2310,209,148 2420",
    ),
    "drag": (
        9,
        "1750,m0,60,66 1760,m1,60,66 1770,m1,115,105 1780,m0,115,105 1860 1910,230,95,2 "
        "2010 2120,72 2180,75 2260,77 2370,80 2490 2580,15 2690,57 2810,57 3000",
    ),
    "setup": (
        7,
        "1730,68 1850,156,117 1980,235,75 2040,121,107 2110,121,138 2170 2220,224,165 "
        "2350 2410,68 2510,160,178 2610,216,99 2850 3200",
    ),
    "retreat": (
        7,
        "1730,68 1850,156,177 1950,95,100 2180 2350,68 2470,155,177 2630,212,99 2920 "
        "3180,160,144 3420",
    ),
    "empty": (
        9,
        "1730,155,50 1820,183,150 1900,191,69 1940,305,84 1980,190,101 2020 2100,279,162 "
        "2170,302,188 2270,156,51 2360,183,176 2430,232,178 2530 2650,90,60 2720,207,150 "
        "2930",
    ),
    "nav": (
        11,
        "1730,144,99 1820,182,176 1900,122,77 2000,83,43 2100,210,152 2210,138,82 2300 "
        "2600,143,83 2700,210,150 2790,30,22 2900 3300 5300",
    ),
    "reload": (
        8,
        "1730,68 1850,156,97 1970,150,96 2030,211,174 2150 2250,108,45 2340,210,175 2440 "
        "2930 3350",
    ),
    "mount": (
        6,
        "1740,150,126 1810 1850,183,152 1980,70,78 2170 2430,48,39 2520 2600,183,150 "
        "2770,100,75 2810 3200 4300",
    ),
    "purchase": (
        9,
        "1730,155,50 1820,183,150 1900,191,69 1940,305,84 1980,190,101 2010,191,69 2050 "
        "2120,280,164 2230 2320,301,188 2440,157,55 2540,207,151 2600 2680,173,177 2800 "
        "3500",
    ),
    "upgrade": (
        9,
        "1730,155,50 1820,210,151 1890 1950,185,155 2030,210,153 2110 2200,182,179 2300 "
        "2950 4600",
    ),
    "force": (
        7,
        "1730,68 1810,155,78 1990,115,151 2080,30 2110,48 2140,46 2170,14 2200,k+42 "
        "2210,32 2220,k-42 2250,2 2280,28 2350 2430,212,174 2560 2650,68 2790,155,98 "
        "3000,112,151 3080,210,174 3210 3840",
    ),
    "rice": (
        9,
        "1730,78,80 1810,210,153 1900,36,75 1980 2120 2270,80,94 2390,209,150 2500,86,43 "
        "2680 3420 5100",
    ),
    "boat": (
        11,
        "1730,72,35 1880,208,150 1980,144,99 2050 2410 2760,144,99 2950,210,150 "
        "3150,224,52 3800 5600",
    ),
    "raw": (
        0,
        "1150,160,102 1700,1 1910,1 2100,1 2360 2700 3250 3700",
    ),
    "supply": (
        4,
        "1730,259,72 1800 1880,184,151 1960 2050,208,151 2120 2220,183,176 2340 "
        "2470,155,110 2680 3250 5150",
    ),
    "fort": (
        4,
        "1730,256,27 1800 1860,185,151 2000 2200,208,151 2280 2400,184,176 2500 3540 "
        "5110",
    ),
    "horde": (
        9,
        "1730,m0,63,62 1740,m1,63,62 1790,m1,270,124 1880,m0,270,124 1980 2010,182,178 "
        "2090,38,28 2280 2540,37,108,2 2750 3200 4300",
    ),
    "rescue": (
        2,
        "1730,21,148 1850 1970,136,70 2050 2150,182,179 2240,299,115 2340 2480,286,23,2 "
        "2600 3050 5140",
    ),
    "artillery": (
        3,
        "1730,174,19 1820 1880,184,151 1930 2050,210,150 2110 2170,185,176 2280 2650 "
        "3870 5900",
    ),
    "temple": (
        4,
        "1730,257,20 1840,208,150 1920 1950,183,151 2020 2350 4400 5600",
    ),
    "field": (
        4,
        "1730,257,20 1840,184,177 1940 2380 3580 4710 6100",
    ),
    "troops": (
        8,
        "1730,m0,56,12 1740,m1,56,12 1780,m1,281,117 1870,m0,281,117 1920 2010,210,152 "
        "2080,162,53 2290 2360,211,177 2400,99,57 2540 2740,202,115,2 3100 3650 6100",
    ),
    "brigade": (
        11,
        "1730,m0,58,15 1740,m1,58,15 1780,m1,200,65 1870,m0,200,65 1930 2000,210,152 "
        "2120,142,88 2260 2440,205,91,2 3160 5200 7400",
    ),
    "loadout": (
        2,
        "1730,142,43 1900 1930,182,149 2010 2130,179,176 2290 2630,207,153 3250 5100",
    ),
}


def script(inputs):
    lines = []
    for item in inputs.split():
        tick, *args = item.split(",")
        tick = int(tick)
        if not args:
            lines.append(f"{tick} f\n")
        elif args[0].startswith("k"):
            lines.append(f"{tick} k {int(args[0][2:])} {int(args[0][1] == '+')}\n")
        elif args[0].startswith("m"):
            lines.append(f"{tick} m {args[1]} {args[2]} {args[0][1:]}\n")
        elif len(args) == 1:
            lines.append(key(tick, int(args[0])))
        else:
            lines.append(click(tick, *map(int, args)))
    return "".join(lines) + f"{tick + 2} q\n"


def save_for(name, original):
    data = bytearray(original)
    if name in ("lost", "danger", "won", "story") or name.startswith("vict"):
        # Intact HQ pair at the head of the variable-size object stream.
        # Trigger the game's own end-of-stage check on the next update.
        if struct.unpack_from("<3I", data, 144) != (0, 0x161, 0x171):
            raise AssertionError("Unexpected headquarters layout")
        offset = 748 if name in ("lost", "danger") else 748 + 306
        struct.pack_into("<h", data, offset, 0)
    if name.startswith(("hp", "heal")):
        # Stage 9 HQ and the soldier next to the healer. Validate the
        # slot number, class and health before changing just the hit points.
        if name.startswith("heal"):
            offset, slot, kind, health = 26679, 74, 1, int(name[4:])
        else:
            offset, slot, kind, health = 748, 1, 22, int(name[2:])
        if (struct.unpack_from("<h", data, offset)[0] != 1536
                or struct.unpack_from("<h", data, offset + 78)[0] != slot
                or data[offset + 9] != kind):
            raise AssertionError("Unexpected stage 9 unit")
        struct.pack_into("<h", data, offset, health)
    if name == "empty" or name.startswith("price"):
        resources = len(data) - 111866
        if struct.unpack_from("<4I", data, resources) != (2000, 1500, 1500, 1500):
            raise AssertionError("Unexpected stage 9 starting resources")
        if name == "empty":
            struct.pack_into("<4I", data, resources, 0, 0, 0, 0)
        else:
            struct.pack_into("<I", data, resources, int(name[5:]))
    return data


def check(exe, game, work):
    root = runs.directory(work, "missions-")
    manifest = Path(__file__).with_name("frames.sha256").read_text(encoding="ascii")
    expected = dict(line.split() for line in manifest.splitlines())
    if expected.keys() != set(ACTIONS) | {f"st{i}" for i in STAGES}:
        raise AssertionError("Frame manifest does not match the replay list")
    saves = {}

    def play(case):
        name, (stage, inputs) = case
        run = root / name
        run.mkdir()
        prepare(game, run)
        creating = inputs == CREATE
        special = creating and stage != 1
        if stage and not creating:
            (run / "savgame1.sav").write_bytes(save_for(name, saves[stage]))
            inputs = LOAD + " " + inputs
        if not stage:
            with (run / "DYNASTY.CFG").open("r+b") as config:
                config.write({"music00": b"\0\0", "music30": b"\3\0", "raw": b"\1\1"}[name])
        events = (f"0 e {stage}\n" if special else "") + script(inputs)
        # The game terminates itself before the scripted quit in these two cases.
        rc, tick = {"retreat": (236, 3337), "vict12": (236, 5240)}.get(
            name, (0, int(events.splitlines()[-1].split()[0]))
        )
        trace = runs.replay(exe, run, events, special=special, expected_exit=rc, timeout=300)
        if not trace.endswith(f"exit {rc} tick {tick}\n"):
            raise AssertionError(f"{name}: {trace[-120:]}")
        digest = hashlib.sha256()
        for line in events.splitlines():
            t, op, *_ = line.split()
            if op == "f" and int(t) < tick:
                digest.update((run / f"frame{t}.bmp").read_bytes())
        if digest.hexdigest() != expected[name]:
            raise AssertionError(f"{name}: frame sequence changed, see {run}")
        if not stage:
            channels = ("pcm=0 " not in trace, "midi=0 " not in trace)
            if channels != (name == "raw", name == "music30"):
                raise AssertionError(f"{name}: {trace[-120:]}")
        if creating:
            data = (run / "savgame1.sav").read_bytes()
            if struct.unpack_from("<3I", data) != (50, stage - 1, 60) or data[12:14] != b"a\0":
                raise AssertionError(f"{name}: unexpected mission or save name")
            return data
        if name == "force" and (run / "savgame7.sav").read_bytes()[12:17] != b"abD1\0":
            raise AssertionError("Edited name did not persist in slot 7")
        if name == "setup" and struct.unpack_from("<3i", (run / "CONFIG.SYS").read_bytes()) != (20, 90, 90):
            raise AssertionError("Speed or volume settings did not persist")

    with ThreadPoolExecutor(max_workers=8) as pool:
        created = pool.map(play, ((f"st{i}", (i, CREATE)) for i in STAGES))
        saves.update(zip(STAGES, created, strict=True))
        list(pool.map(play, ACTIONS.items()))
    print(f"Verified {len(saves)} stage saves and {len(ACTIONS)} replays", flush=True)
