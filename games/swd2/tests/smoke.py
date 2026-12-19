"""Run the supplied launcher through the name screen and into DEMO."""

import hashlib
import re
import shutil

from common.dos import checked_file
from common.replay import directory, replay

RESOURCES = {
    "NAME1.DSK": "0f1649f7d9c32bf8884185e848cf8283f00031d3a7f617353260bb7033df2d53",
    "SAVE.DA1": "e74279b0156dd91de4241c780223c3c971fda9828881b3bf1c1b3570412148f0",
    "MAPZ.DA1": "b9e31ff2d3dac2efbd314b6dfe7426eab88c7757315a1ae10695aad961eea917",
}
TITLE = [(700, 28), (1200, 28), (1700, 28), (9500, 28)]
NEW = TITLE + [(10500, 28), (15000, 1)]
LOAD = TITLE + [(10500, 80), (11000, 28), (13500, 28), (14200, 28)]
FRAMES = {
    500: "b5ea79e8f9977063c7d709c71e95661660113183510517e14229d217b8c77e0e",
    10200: "2c5b19993bc0edcf52b6df8f3bf437906bbb4938c4ed4a8016bec6a27260b8e9",
    14500: "13a8bafb1695df626331d1889f69ba507d21f13efc664a77f075eae506331471",
    20000: "be9794f8e086a1f213333e1634bdb63865b7b5b713e77430783ee8baf156e83f",
}


def prepare(game, work, name=None):
    run = work / name if name else directory(work)
    if name:
        run.mkdir()
    resources = {
        "MAPA.EXE", "MAP0.EXE", "ITEM.EXE", "ITEM2.EXE", "ORC.EXE", "DATE2.EXE",
        *(f"CHNA{i}.EXE" for i in range(7)),
    }
    for path in game.iterdir():
        name = path.name.upper()
        if path.is_dir() and name in "AD BA CD DE RX SA SP ST SW T1 T2 T3 T4 T5 T6 T7 T8 T9 VC".split():
            shutil.copytree(path, run / name)
        elif path.is_file() and (path.suffix.upper() in (".RSK", ".RIX", ".DSK") or name in resources):
            if not name.startswith("NAME"):
                shutil.copyfile(path, run / name)
    (run / "NAMEQ.DSK").write_bytes(checked_file(game, "NAME1.DSK", RESOURCES))
    return run


def play(exe, run, keys, frames, *, special=False):
    events = [(t, "f", t) for t in frames]
    for t, key, *duration in keys:
        events.extend([(t, "k", key), (t + (duration or [60])[0], "k", key + 128)])
    script = "".join(f"{t} {op} 0 0 {arg}\n" for t, op, arg in sorted(events))
    log = replay(exe, run, script, special=special, timeout=180)
    for t, digest in frames.items():
        if f"frame {t} module " not in log:
            raise RuntimeError(f"Replay ended before frame {t} in {run}")
        raw = (run / f"frame{t}.raw").read_bytes()
        if digest and hashlib.sha256(raw).hexdigest() != digest:
            raise RuntimeError(f"Unexpected frame at {t} ms in {run}")
    return log


def check(exe, game, work):
    run = prepare(game, work)
    log = play(exe, run, NEW, FRAMES)
    if re.findall(r"^\d+ load (\d+)$", log, re.M) != ["0", "1", "2", "4"]:
        raise RuntimeError("Missing title or opening program")
    if "wb+ NAMEQ.DSK " not in log or not re.search(r"OPL [1-9]\d+ PCM 0 peak [1-9]", log):
        raise RuntimeError("Missing name record or opening music")
    print("Verified launcher, title, naming, sword animation and OPL output")
