"""Create endgame, story and skill fixtures from a fresh, isolated playthrough."""

import hashlib
import os
import re
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from itertools import groupby
from pathlib import Path
from struct import pack, pack_into, unpack_from

from . import rules, smoke

# Hash the displayed checkpoint, never embed frames, saves or resource data.
FRAMES = {
    ("both", 21000): "bdc041720ea98f2e299063a5ecca910e1f5ae0924f76c91f0a2c8008b7ecfa95",
    ("only-25", 17000): "70c0ce9460dec41c3fcac1dca562d1d6260d1b1f97ba97d17c6142f6e8a556f1",
    ("only-25", 41000): "727085d5c2b7eb8cb51ace43c6647e154fd239a09033ca0402b8fab3e6cef6c3",
    ("only-26", 17000): "e3a72428cb59b536335c2c504a7d1bb51d9991ef40aae10bdd7f2a2be4d8655e",
    ("only-26", 41000): "2cc9a11e1b854045594af81293cd088ed9d4e8b1a493da2cc8fbb74dcca6ba97",
    ("annihilate", 22000): "6cb9e6cea7b3f294f11ddc0305f18728c59e8fbbbae75aa6d0b31006bb7992a4",
    ("board", 22000): "26b61fce7920f6e7a68743bf254144e9603d5bd87779c8ca4f0e59bc956550ce",
    ("board", 26500): "a3af2cbe86b8831011c3e67df0085be4cfbbd7dd60d9b34aa18d39e881253f55",
    ("board", 50500): "dd355493b1989b442513a79bf5c03787475c2285a7ea5b466e0a896f82c950e4",
    ("boss-108", 193000): "656a606e5a4c798702e6c3a6438d70f2d69cf0071fd900eaddf332fa82556486",
    ("boss-108", 238000): "c28db6d6c524ee03a9269b64d855dfcfea6ff78bf848f804faac77c7af60595e",
    ("boss-108", 28000): "eb641d03b0cb4ef8bf808abdb53e1c58699bf6b08c5821eb31f7e69a5b03be81",
    ("boss-108", 281000): "fb7dd77246fb63c07bdb5164cf32bd4af717b28fc2ee438d94113c3e6bfe528e",
    ("boss-108", 49000): "7c1b35cf662b03c5672ffe9fbe087b00a366f5389c5cfa437e6f158774aef27d",
    ("boss-108", 85000): "33822a6cbcf392512edff5ab05f9d7b3ee3f3614445896c2acd810fa0f9ce60f",
    ("boss-109", 28000): "eb641d03b0cb4ef8bf808abdb53e1c58699bf6b08c5821eb31f7e69a5b03be81",
    ("boss-109", 36000): "f8aa749dabeb587c96a159d326a09084a9934555e441d43fe6dff7aa988e3a61",
    ("boss-109", 43000): "c6c9b7aee08c3a1975d2578b53a8cd509a1b464a23812dc255c608677288f6a3",
    ("cemetery", 184000): "2b69e9c2fa08a731910b1f4f39c4a910575938b0f7a526557f18927c57c7aff8",
    ("cemetery", 29000): "5b00cc951c95fdf76fa896dbb7de42eb9bc6606ae97e7c1f966069268afff58a",
    ("cemetery", 47000): "4bc2fe3ee8573c2dfa891e127037a3007a0093dee404d3f1b1e571574db56ad8",
    ("cemetery", 71000): "52559b850232587898d56b91f3c90797a42493ed031583cd6e5d696244e6569e",
    ("checkpoint", 23200): "76c09a85d8e78c3d65b0aeafd7882d9de4e53f1dae9e9bdddd24deac925d3bfe",
    ("checkpoint", 27000): "cba71e74ff8f5744302e3ce9760ada45632b1f47566905a1624df57cdb07a4dc",
    ("direct", 21000): "e3839290f0032fd106937f0e3b683664067d70626a6007010e279e446d8f32b6",
    ("direct", 51000): "d6c12996ba765cbe33e50255cddf9396b6373a2630a3e74aa72b9756c4cb5166",
    ("direct", 80800): "e74babf62d1bf684804ad244af4f48341139bc8587a765d6cf60fe0c07ed4ca4",
    ("dragon-100", 21000): "59f19c4061f7fa42185433a55a1fe0ce3eaabb619a9cf44d6dfeabf132417ff9",
    ("dragon-99", 19600): "37971952d54da0a6259bfa971936bd8fe0743cb2404691e88cceff0d45c16a82",
    ("dragon-99", 30700): "ea9517a21f1fcd10edf73ef9fb15798ca9491b4e407be085900b9b60eb9f7395",
    ("dragon-99", 41800): "ef4909375c0f3069ec91b6b7f6fc772a55727122dd0fa92b256787d29764538a",
    ("dragon-99", 63600): "46d9195e5fc5fafc052460e3debf44ac8ada11a49b7a2747ef22fa77386657ef",
    ("dragon-99", 80100): "168e588135783713ff8dff54535b860dad556cb09d19096525627f7d4431c23d",
    ("fire", 26500): "5f328a62e07a99944c679e6e6ad7252217ea20fd24eb3079f68069b5343c0e9f",
    ("fire", 37000): "ba49fb0aef0ceb62971b7fba3033d5d69b0573535cc742f3c09117ba2b8222ff",
    ("fire", 42300): "969ce9df468489e4ca15022890fd654507c1243594d105770e9f1ee2b102e17f",
    ("heal", 26500): "8f09ca181a3488941f75d738ea789ff3bbba24059f7cdc7fbfddd3b770728ba3",
    ("heal", 37000): "6db0bf570e8630b7fc28185d50beec6a75a642cb10371e3546533a13cd4306bb",
    ("heal", 42300): "12957368647b26f4e76e40757f3d5af6da66a1c27f94ed6d2a0fa909f833c291",
    ("ice", 26500): "5f328a62e07a99944c679e6e6ad7252217ea20fd24eb3079f68069b5343c0e9f",
    ("ice", 37000): "ff963c2a937f652ccf368ec344378d38c471fe205c7bc710d44ce99094b92396",
    ("ice", 42300): "58cf3588197caad9c0cdf8bfce2f4419286e8e415f5977d8702de993770de2e7",
    ("lightning", 26500): "5f328a62e07a99944c679e6e6ad7252217ea20fd24eb3079f68069b5343c0e9f",
    ("lightning", 37000): "fac2ac8e07646baff589fc46529886734a12404913da509cd6c03938af7dc3ef",
    ("lightning", 42300): "1603983b4df6ae595c951e202f2677cec34c2a6a4e823aa6e90de9a49f5d91e5",
    ("loss", 22000): "0ef0e201a296a22392ddacfff2b1903e15c32c4bcfcd26b4907c62c8e309c936",
    ("resume", 46000): "c89e00c651681e815deb06cf0db17b27b671ede2c4d6c19084a71b8217006122",
    ("resume", 76300): "e74babf62d1bf684804ad244af4f48341139bc8587a765d6cf60fe0c07ed4ca4",
    ("short", 22000): "be17e25d09a31e2459099b4c96b5662204a9384fb0cab2d9f57f975e2d32e922",
}


def expect(got, expected, test):
    if got != expected:
        raise RuntimeError(f"{test}: got {got!r}, expected {expected!r}")


def word(data, at):
    return unpack_from("<H", data, at)[0]


def put(data, at, value):
    pack_into("<H", data, at, value)


class Save:
    """WAR slots for the version checked by extract.py, overlay 29 at 18801h."""

    def __init__(self, src):
        end = word(src, 0)
        expect(len(src), end + 18, "WAR size")
        self.header = bytearray(src[:50])
        self.body = bytearray()
        # The DOS writer leaves 18 bytes *after* the end of the coded stream.
        values = iter(v ^ src[2 + i % 16] for i, v in enumerate(src[50:end]))
        for v in values:
            if v >= 0xC0:
                self.body.extend([next(values)] * (v & 63))
            else:
                self.body.append(v)
        expect(len(self.body), 11972, "decoded WAR length")

    def encode(self):
        out = self.header.copy()
        for value, group in groupby(self.body):
            count = sum(1 for _ in group)
            while count:
                size = min(63, count)
                if size > 1 or value >= 0xC0:
                    out.append(0xC0 | size)
                out.append(value)
                count -= size
        put(out, 0, len(out))
        for i in range(50, len(out)):
            out[i] ^= out[2 + (i - 50) % 16]
        out.extend(bytes(18))
        expect(Save(out).body, self.body, "WAR round trip")
        return out

    def stage(self):
        return unpack_from("<HH", self.header, 26)

    def scenario(self, stage, side=2):
        pack_into("<HH", self.header, 26, stage, 2)
        self.clear(side)

    def clear(self, side=None):
        for i in range(2500):
            if side is None or self.body[2508 + i] == side:
                self.body[8 + i] = self.body[2508 + i] = 0

    def unit(self, pos, side, uid, hp=None):
        self.body[8 + pos] = uid
        self.body[2508 + pos] = side
        if hp is not None:
            put(self.body, 7808 + 24 * (uid + 60 * (side - 1)), hp)

    def caster(self, pos, job):
        self.unit(pos, 1, 0, 160)
        put(self.body, 5158, job)
        put(self.body, 7810, 605)


class Replay:
    def __init__(self, base, name, seed):
        self.run = base.parent / name
        self.run.mkdir()
        self.binary = self.run / ("Angel2.exe" if os.name == "nt" else "Angel2")
        for f in [*base.glob("*.SWF"), base / "SET.TXT", base / self.binary.name]:
            shutil.copy(f, self.run / f.name)
        self.save = Save(seed)
        self.events = []
        self.esc(5200)
        self.click(11200, 549, 104)
        self.click(13400, 230, 110)

    def click(self, t, x, y):
        self.events.extend([(t - 180, "m", x, y, 0), (t, "m", x, y, 1), (t + 150, "m", x, y, 0)])

    def esc(self, t):
        self.events.extend([(t, "k", 0, 0, 1), (t + 100, "k", 0, 0, 129)])

    def dialogue(self, t, count):
        for i in range(count):
            self.click(t + 550 * i, 310, 286)

    def intermission(self, t):
        # The three colour choices displayed by this version of PLAY.COM.
        for i in range(3):
            self.click(t + 2400 * i, 540, 78)
        self.click(t + 7500, 322, 270)

    def cast(self, menu_y, x, y):
        self.click(22700, 220, 178)
        self.click(25200, 468, 255)
        self.click(27000, 468, menu_y)
        # Move off the scrolling margin as soon as the menu closes.
        self.events.append((27151, "m", x, y, 0))
        self.click(28900, x, y)

    def save_slot(self, t):
        self.esc(t)
        self.click(t + 1100, 483, 277)
        self.click(t + 3100, 275, 230)

    def play(self, frames, modules=(), *, saved=None):
        name = self.run.name
        (self.run / "WAR0.TST").write_bytes(self.save.encode())
        for t in frames:
            self.events.append((t, "f", 0, 0, t))
        (self.run / "replay.txt").write_text(
            "".join(" ".join(map(str, e)) + "\n" for e in sorted(self.events))
        )
        subprocess.run([self.binary, "--replay"], cwd=self.run, timeout=100, check=True)
        log = (self.run / "trace.txt").read_text(errors="replace")
        expect(
            [int(n) for n in re.findall(r"^\d+ load (\d+)$", log, re.MULTILINE)],
            [0, 1, 23, 29, *modules],
            name,
        )
        if log.count("rb WAR0.TST ") < 2:
            raise RuntimeError(f"{name}: slot was not loaded")
        for t in frames:
            data = (self.run / f"frame{t}.raw").read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            print(name, t, digest, flush=True)
            expect(digest, FRAMES[name, t], f"{name} frame {t}")
        if saved:
            expect(log.count("wb+ WAR4.TST "), 1, name)
            raw = (self.run / "WAR4.TST").read_bytes()
            expect(Save(raw).stage(), saved, name)
            return raw


def skill(base, seed, name, role, y, expected):
    r = Replay(base, name, seed)
    s = r.save
    s.scenario(0, None)
    s.caster(1277, role)
    s.unit(1278, 1, 1, 30)
    s.unit(1275, 2, 44, 170)
    r.cast(y, 260 if role == 30 else 140, 178)
    r.save_slot(37300)
    after = Save(r.play([26500, 37000, 42300], saved=(0, 2))).body
    # The camera and scratch space change. Check every other byte through
    # the status tables, including non-target units and the action bit.
    own, ally, enemy, xp, ice = expected
    wanted = s.body.copy()
    for offset, value in [(7808, own), (7832, ally), (10304, enemy), (7810, xp)]:
        put(wanted, offset, value)
    wanted[1285] |= 128
    wanted[11529] = ice
    diff = [(i, wanted[i], after[i]) for i in range(8, 11600) if wanted[i] != after[i]]
    expect(diff[:10], [], name)
    return f"{name}: caster {own}, ally {ally}, enemy {enemy}, XP {xp}, freeze {ice}"


def commanders(base, seed, present):
    # SAY 108 mentions both commanders. Overlay 29 at 125f4h returns
    # victory as soon as either one is missing. Keep the DOS behaviour.
    name = "both" if len(present) == 2 else f"only-{present[0]}"
    r = Replay(base, name, seed)
    r.save.scenario(5)
    for unit in present:
        r.save.unit(1227 + 2 * (unit - 25), 2, unit)
    if name == "both":
        r.play([21000])
    else:
        r.dialogue(18600, 40)
        r.play([17000, 41000])
    return f"{name}: " + ("battle continues" if name == "both" else "victory prompt")


def airship(base, seed, name, pos, enemy):
    r = Replay(base, name, seed)
    r.save.scenario(9)
    if pos is not None:
        r.save.unit(pos, 1, 9)
    if enemy:
        r.save.unit(1481, 2, 40)
    if name == "board":
        r.dialogue(18500, 15)
        r.click(29000, 475, 230)
        r.intermission(33500)
        r.play([22000, 26500, 50500], (21, 27, 29))
    else:
        r.play([22000])
    return f"{name}: escort {pos}, enemy present {enemy}"


def dragon(base, seed, hp):
    r = Replay(base, f"dragon-{hp}", seed)
    r.save.scenario(20)
    r.save.unit(1229, 2, 28, hp)
    if hp == 99:
        r.dialogue(18400, 105)
        r.play([19600, 30700, 41800, 63600, 80100])
    else:
        r.play([21000])
    return f"dragon-{hp}: " + (
        "battle continues" if hp == 100 else "four story segments and victory prompt"
    )


def finale(base, seed):
    # Compare declining the between-battle save with accepting it and
    # restarting from the special turn-1000 slot.
    r = Replay(base, "direct", seed)
    r.save.scenario(36)
    r.click(21300, 475, 230)
    r.intermission(25300)
    r.click(42700, 580, 45)
    r.dialogue(50000, 40)
    r.save_slot(75800)
    direct = r.play([21000, 51000, 80800], (21, 27, 29), saved=(37, 1))

    r = Replay(base, "checkpoint", seed)
    r.save.scenario(36)
    r.click(21300, 475, 208)
    r.click(23900, 270, 230)
    checkpoint = r.play([23200, 27000], (21,), saved=(36, 1000))
    r = Replay(base, "resume", checkpoint)
    r.intermission(19000)
    r.click(38000, 580, 45)
    r.dialogue(45500, 40)
    r.save_slot(71300)
    resumed = r.play([46000, 76300], (21, 27, 29), saved=(37, 1))
    expect(Save(direct).body == Save(resumed).body, True, "stage 37 after resume")

    for hp in (109, 108):
        r = Replay(base, f"boss-{hp}", resumed)
        s = r.save
        expect((s.body[8 + 573], s.body[2508 + 573]), (56, 2), "boss position")
        s.clear()
        pack_into("<4H", s.body, 0, 20, 8, 24, 11)
        s.caster(574, 6)
        s.unit(575, 1, 1)
        s.unit(573, 2, 56, hp)
        r.cast(207, 180, 88)
        if hp == 109:
            r.save_slot(38000)
            after = Save(r.play([28000, 36000, 43000], saved=(37, 1)))
            expect(word(after.body, 7808 + 24 * 116), 1, "boss survives")
        else:
            r.intermission(38000)
            r.dialogue(49000, 60)
            r.esc(88000)
            r.dialogue(91000, 78)
            r.esc(140000)
            r.dialogue(204000, 29)
            r.click(224000, 580, 45)
            r.dialogue(232000, 72)
            r.save_slot(276000)
            cemetery = r.play(
                [28000, 49000, 85000, 193000, 238000, 281000],
                (21, 25, 33, 35, 27, 29),
                saved=(38, 1),
            )

    r = Replay(base, "cemetery", cemetery)
    s = r.save
    expect((word(s.body, 5158), word(s.body, 7810)), (6, 614), "class and XP across ending")
    s.clear()
    pack_into("<4H", s.body, 0, 23, 22, 27, 25)
    s.unit(1277, 1, 0)
    s.unit(1278, 1, 1)
    s.unit(1275, 2, 45, 1)
    r.cast(207, 140, 178)
    r.dialogue(35400, 34)
    r.intermission(56600)
    r.play([29000, 47000, 71000, 184000], (21, 46))
    return "direct and resumed stage 37 match, boss 109 survives at 1, 108 reaches stage 38 and The End"


def report(out):
    # A BMP header makes the unchanged BGRX capture viewable in a browser.
    groups = {
        "过关条件": [
            ("both", 21000, "两名首领都在场，战斗继续"),
            ("only-25", 41000, "仅剩 25 号首领，出现过关存档提示"),
            ("only-26", 41000, "仅剩 26 号首领，也出现过关存档提示"),
            ("short", 22000, "多莉还差一格，敌军仍在"),
            ("board", 22000, "多莉到达登船区域"),
            ("annihilate", 22000, "多莉还差一格，敌军全灭也可登船"),
            ("loss", 22000, "多莉缺席，战斗失败"),
            ("board", 50500, "登船后进入救援苏兰达的剧情"),
            ("dragon-100", 21000, "妖龙剩 100 点生命，战斗继续"),
            ("dragon-99", 41800, "妖龙剩 99 点生命，触发龙王对白"),
            ("dragon-99", 80100, "龙塔剧情结束，出现存档提示"),
        ],
        "初级技能": [
            ("fire", 37000, "炎暴使敌方生命从 170 降到 140"),
            ("lightning", 37000, "落雷使敌方生命从 170 降到 120"),
            ("ice", 37000, "冰雪使目标冻结，生命仍为 170"),
            ("heal", 37000, "回复使施法者和友军分别恢复 45、60 点生命"),
        ],
        "终战与结局": [
            ("resume", 46000, "从关间存档恢复，进入究极女神战"),
            ("boss-109", 36000, "首领起始生命 109，战后存档中剩 1 点"),
            ("boss-108", 49000, "首领起始生命 108，施放同一技能后进入结局"),
            ("boss-108", 85000, "角色战绩"),
            ("boss-108", 193000, "战后尾声"),
            ("boss-108", 238000, "玛姬的墓园"),
            ("cemetery", 47000, "墓园最后一名敌人被击败后的对白"),
            ("cemetery", 71000, "工作人员名单"),
            ("cemetery", 184000, "The End"),
        ],
    }
    page = [
        """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>天使帝国 II · 回归记录</title><style>
    body{max-width:1280px;margin:auto;padding:24px;font:16px/1.6 system-ui;color:#1c3044}
    section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,360px),1fr));gap:20px}
    img{width:100%;display:block;margin-bottom:8px}figure{margin:0}a{color:#146456}
    </style><h1>天使帝国 II · 回归通过</h1>
    <p>所有场景使用测试存档。点击截图查看原图，点击记录查看回放日志。</p>
    <a href="rules.csv">胜负对照</a> · <a href="effects.csv">技能对照</a> ·
    <a href="passed.txt">版本哈希与结果</a>"""
    ]
    for title, items in groups.items():
        page.append(f"<h2>{title}</h2><section>")
        for name, t, label in items:
            stem = f"{name}/frame{t}"
            pixels = (out / f"{stem}.raw").read_bytes()
            header = pack("<2sIII", b"BM", 54 + len(pixels), 0, 54)
            header += pack("<IiiHH", 40, 640, -350, 1, 32) + bytes(24)
            (out / f"{stem}.bmp").write_bytes(header + pixels)
            page.append(
                f'<figure><a href="{stem}.bmp"><img src="{stem}.bmp" alt="{label}"></a>'
                f'{label} · <a href="{name}/trace.txt">记录</a></figure>'
            )
        page.append("</section>")
    (out / "index.html").write_text("".join(page) + "</html>", encoding="utf-8")


def check(exe: Path, game: Path, work: Path):
    driver = exe.with_name("angel2_rules" + exe.suffix)
    out = Path(tempfile.mkdtemp(prefix="verify-", dir=work))
    print(f"Evidence: {out}", flush=True)
    base = smoke.check(exe, game, out, fresh=True)
    seed = (base / "WAR4.TST").read_bytes()
    expect(Save(seed).stage(), (0, 1), "fresh seed")
    results = [hashlib.sha256(exe.read_bytes()).hexdigest()]
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = [
            pool.submit(finale, base, seed),
            pool.submit(rules.check, driver, game, out),
        ]
        jobs.extend(pool.submit(commanders, base, seed, ids) for ids in [(25, 26), (25,), (26,)])
        for args in [
            ("fire", 6, 207, (160, 30, 140, 614, 0)),
            ("lightning", 6, 233, (160, 30, 120, 614, 0)),
            ("ice", 6, 255, (160, 30, 170, 614, 1)),
            ("heal", 30, 230, (205, 90, 170, 616, 0)),
        ]:
            jobs.append(pool.submit(skill, base, seed, *args))
        for args in [
            ("short", 934, True),
            ("board", 933, True),
            ("annihilate", 934, False),
            ("loss", None, True),
        ]:
            jobs.append(pool.submit(airship, base, seed, *args))
        jobs.extend(pool.submit(dragon, base, seed, hp) for hp in (99, 100))
        for job in jobs:
            results.append(job.result())
    results.append(rules.check_effects(game, out, lambda path: Save(path.read_bytes()).body))
    results.append(
        f"{len(FRAMES)} verified frames in {len({name for name, _ in FRAMES})} save scenarios"
    )
    report(out)
    (out / "passed.txt").write_text("\n".join(results) + "\n")
    print(*results, sep="\n")
    print(f"Verified in {out}")
