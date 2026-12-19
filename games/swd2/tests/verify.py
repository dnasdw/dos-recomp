"""Verify the DOS launcher, original scripts and menu-loaded save scenarios."""

import re
import shutil
import threading
from concurrent.futures import ThreadPoolExecutor

from common.dos import checked_file, word
from common.replay import directory

from . import scenarios, smoke
from .saves import prepare_slot

# Visually checked transitions, the weapon shop's price boundary and combat.
FRAMES = {
    "opening": {
        60000: "d4648d814dd8f78feb158bd58eca216a699e067e4cb18db04718aea8ef607144",
        200000: "83b9540ff388c94728f7deca3c74ea5b1ae04bc6b69c495b1a93ac5e50aeeb17",
        236000: "b1be2b2510755e397dd57339c966f63a862062907c2b07cdc90d4dea25e67663",
    },
    "naming": {18900: "d8b5d09b9b4797632683f916576969a56536d2c859e13bf0cd19cb9b88c4f713"},
    "exit": {22900: "cb55ca8484bacd0068ba2cbd61db217a7efabc95c2f59ab2e8bbf3427448edac"},
    "save": {23500: "fc038592a623b3cdc6c5340b35c21e3e3cd2d5e584ad9a9e25e3a4ab0f6e2e50"},
    "shop-24": {20200: "f9e7bcf375ab3e5b6ae1b5fcfd03234840070ab93645de8ed54213ec80fe321b"},
    "shop-25": {20200: "986c2d3209658256bf09f371dbc02667ba2ec29272b7c8019412bf2b270e7b5c"},
    "combine-285": {33600: "8e4358f7f7fbf46bd7e8dc52a7e4fbf66b7c539bdd9a375b5411a62995526714"},
    "combine-316": {33600: "c3b9b9db5fdea2d422be1feb925e619a76067c525e7fc1c2911f251f6905fb57"},
    "combine-68": {33600: "46fce6f665f8c09de86322b28f4dd0ded440facea643bec38937cf05dd641a40"},
    "poison-1": {29000: "d57c7082b1da472ea5d4f8cd1114027e43f54538a09d7bd95bce1e25529fc6c1"},
    "poison-2": {29000: "fb305303b512e3f702083748f9610f60a01eb6ec679503ebead0401a7786d52e"},
    "settings": {28500: "fe9ce62a5fab54021a87ad1080befcf606205239d15e42dd6b29e0846b68b99a"},
    "skill-48": {35600: "955db1da75974ab813537fa8d0c684ebb49ab4da97c131ac9c760ab3c6e8a765"},
    "skill-no-herbs": {35600: "11d683c9e87198325854b7d3a380721c78f25876027f6db665d164a93b9686a8"},
    "scene-216-2": {44000: "d3529150824223b1f829fac321a374d8493c0486c7b0354d48ca06198117a23f"},
    "scene-664-1": {44000: "1badddd211e1a77da4a4d6e89c51ca14a6246221e0db1bd8357dc602b9202c2b"},
    "trial-message": {21000: "4da8589e2148f2b0e8de89742951938d45503dcb3f03d242ab7b9490bd002ec9"},
    "field-unavailable": {23000: "f0b7094f48dcab3bab36de85e59bbfc7492ce83fd03b405590c298ab56ab86c5"},
    "field-low": {24500: "d25879b9e6b459538763d4eaf43c0c87ab2040ab7e79112a96dbaa783cc846f9"},
    "skill-low": {35600: "52d03df5a80954d9fd8c7f544dcc1055239662760478dd0c861871c2b181d4c3"},
    "level-14": {35600: "e30d451266d11996a4165ad5a0515388b8829ba63f63af5afef8ec3c75be7763"},
    "level-15": {35600: "ed577b0656728ebcb4e5bf915ee4904efc8478ddb0ab0e20b23883b0ab1f50b6"},
    "venom": {40500: "8dae62090f3937baa9e3c64b254ceecc7e24127a5231e6548fd087a6345dedd8"},
    "party-110-600": {89000: "a0bc5eae9a475ff38b9763ea907ad87cfc6530a8b8864ffbde715b68fd7db896"},
    "party-800-600": {89000: "01e85c3a541178873f35a106273736631b44c0ffd980a4cd9bc69eb0d092287c"},
    "attack": {
        21600: "9ac6965826967efd50cfc9493066e22fe657b2527c5ef6217bfc14e0be1c3029",
        28000: "a172982e16db093723be59d03c99acf900a1126e3de09c6b594a0b6864784f3e",
        36500: "95469c96480f99a11dad478cb2e0b422b34bd7c8c033f81e8e33778c414c7d73",
    },
}


def expect(value, expected, label):
    if value != expected:
        raise RuntimeError(f"{label}: expected {expected}, got {value}")


def reload(exe, run, source):
    for part in ("SAVE.DA", "MAPZ.DA", "NAME"):
        name = part + "2" + (".DSK" if part == "NAME" else "")
        data = bytearray((run / name).read_bytes())
        original = source[name.replace("2", "1")]
        if part == "SAVE.DA":
            # The DOS clock advances the random table cursor at 4CB4h.
            expect(word(data, 0x49C), 0x102F, "random cursor")
            data[0x49C:0x49E] = original[0x49C:0x49E]
        expect(data == original, True, name)
    keys = smoke.LOAD[:6] + [(12000, scenarios.RIGHT)] + smoke.LOAD[6:]
    log = smoke.play(exe, run, keys, {
        23500: "da2ee16362f72c0e6942e9a8396d2c116a5a498323a18ca30bb3b70c917e0c9b"
    })
    for name in ("SAVE.DA2", "MAPZ.DA2", "NAME2.DSK", "T1/AREA1.RRO"):
        expect(f"rb {name} " in log, True, "cold reload " + name)
    (run / "NAME2.DSK").write_bytes(b"")
    log = smoke.play(exe, run, keys, {
        18000: "197e29dc882043a7e8e7038814d320bcb93b7e758653c15132fe1dbdfd982c64"
    })
    expect("cancel incomplete slot 2" in log and "rb SAVE.DA2 " not in log, True, "short slot")


def verify_result(exe, name, run, log, source):
    expect("wb+ MAPZ.DA0 " in log, True, "working map")
    missing = [s for s in log.splitlines() if s.endswith(" failed") and s != "rb NAME.DSK failed"]
    expect(missing, [], "missing resource")
    modules = re.findall(r"^\d+ load (\d+)$", log, re.M)
    expect(modules[:3], ["0", "1", "2"], name)
    if name not in ("opening", "naming", "colors", "cancel"):
        for marker in ("rb SAVE.DA1 ", "rb MAPZ.DA1 ", "rb NAME1.DSK "):
            expect(marker in log, True, marker)
    if name.startswith(("actor-", "scene-", "shop-")):
        expect(bool(re.search(r"rb CHNA\d\.EXE ", log)), True, name)
    if name.startswith("door-"):
        maps = re.findall(r"^rb (\S+\.RRO) ", log, re.M)
        expect(len(maps) >= 2 or "rb CHNA" in log, True, "transition or script")
    if name == "scene-288-2":
        expect("rb T4/FOG.RRO " in log and "rb T4/AREA2.RRO " in log, True, "leave fog")
    if name == "opening":
        expect(modules, ["0", "1", "2", "4", "2"], name)
        for marker in ("rb SWORD8.RSK ", "rb DE/DE004.RAP ", "rb T1/AREA1.RRO "):
            expect(marker in log, True, marker)
    elif name == "save":
        reload(exe, run, source)
    elif name == "trial-message":
        expect("rb CHNA1.EXE " in log and "return 2 fe08" in log, True, name)
    elif name == "exit":
        expect("vector 08=f000:0008\nvector 09=f000:0009\nreturn 2 " in log, True, name)
        expect("frame 25500 module 0 0200:009a" in log, True, name)
    elif name == "venom" or name.startswith("duration-"):
        expect(modules, ["0", "1", "2", "3", "2"], name)
        expect("return 3 434f" in log, True, "return after status effect")
    elif (name in ("walk", "guard", "escape", "focus", "four", "scene-216-2", "scene-132-2",
                   "scene-220-1", "scene-668-1", "scene-872-1")
          or name.startswith(("item-", "skill-", "level-", "encounter-", "cure-", "party-", "summon-", "capture-"))):
        expect("return 2 4649" in log and "3" in modules, True, "battle entry")
    elif name == "attack":
        expect(modules, ["0", "1", "2", "3", "2"], name)
        expect("rb RX/WI01.RIX " in log and "return 3 434f" in log, True, "victory")
        expect("rb VC/SP106.VOC " in log and " PCM 18296 " in log, True, "direct DAC")
        party = (run / "SAVE.DAQ").read_bytes()
        expect([word(party, k) for k in (0x104, 0x133, 0x1D2, 0x271)], [47, 59, 56, 65], name)
    if name in ("capture-4098", "capture-4118"):
        expect("rb RX/WI01.RIX " in log and "return 3 434f" in log, True, "capture battle")
        party = (run / "SAVE.DAQ").read_bytes()
        expect(word(party, 0x382), 446 if name == "capture-4098" else 0, name)
    if name in ("encounter-110", "encounter-540", "encounter-828"):
        expect("rb RX/DEAD.RIX " in log and "return 3 434f" in log, True, "defeat")
        party = (run / "SAVE.DAQ").read_bytes()
        expect([word(party, k) for k in (0x133, 0x1D2, 0x271)], [0, 0, 0], name)
        expect(log.count("rb SAVE.DA1 ") >= 4, True, "reload after defeat")


def check(exe, game, work):
    source = {k: checked_file(game, k, smoke.RESOURCES) for k in smoke.RESOURCES}
    smoke.check(exe, game, work)
    out = directory(work, "verify-")
    local = threading.local()

    def run_case(case):
        name, keys, end, fields = case
        if not hasattr(local, "run"):
            local.run = smoke.prepare(game, out, threading.current_thread().name)
        run = local.run
        # Each worker owns a private resource tree. Reset every writable file
        # between cold starts, including RPG's scratch map and battle return.
        for filename in ("MAPZ.DA0", "MAPZ.DAQ", "SAVE.DAQ", "NAME2.DSK", "SAVE.DA2", "MAPZ.DA2"):
            (run / filename).unlink(missing_ok=True)
        prepare_slot(run, source, fields)
        frames = {end: None, **FRAMES.get(name, {})}
        try:
            log = smoke.play(exe, run, keys, frames)
            shutil.copyfile(run / "trace.txt", out / f"{name}.txt")
            for t in frames:
                shutil.copyfile(run / f"frame{t}.raw", out / f"{name}-{t}.raw")
            verify_result(exe, name, run, log, source)
        except Exception as exc:
            raise RuntimeError(f"{name} failed in {run}") from exc
        return name

    with ThreadPoolExecutor(max_workers=8) as pool:
        passed = list(pool.map(run_case, scenarios.cases(source["MAPZ.DA1"])))
    print(f"Verified {len(passed)} scenarios plus cold reload and incomplete slot in {out}")
