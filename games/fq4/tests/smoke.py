"""Run the batch sequence with a fixed sound configuration and isolated slots."""

import hashlib
import re
import shutil

from common.replay import directory, replay

BOOT = [(6000, 1)] + [(24500 + i * 100, 2 + i) for i in range(5)]
FRAMES = {
    500: "3a88c000ba2a6800c5e457eaf4a7779a4efaea36f7506b2253be782388ad5242",
    15000: "67f1f380c8b34c544f7756f01c29079d09301fa4c6f5c332b1e93fda3b7dea8e",
    20000: "9a2f3d2b32ba7a4daaed6e9f94db0bbb7708e68708551b49c6457d272afa60bb",
    24000: "7bc58ba3cc986d16e7ead695af49281e767f460301d4e2e5198f861081bf4422",
    31500: "62d0c984e2ee71398e1ca3ccf826c5a4cce874d143fd76be047a497533f380d0",
}


def prepare(game, work):
    run = directory(work)
    for path in game.iterdir():
        name = path.name.upper()
        if path.is_file() and path.suffix.upper() not in {".BAT", ".EXE", ".ICO", ".ORI"}:
            shutil.copyfile(path, run / name)
    (run / "FQ4.SYS").write_bytes(b"SOUND=1,220h\r\n\x1a")
    return run


def play(exe, run, actions, frames, until, *, keys=()):
    events = [(t, "f", 0, 0, t) for t in frames]
    events.extend((t, "k", 0, 0, key) for t, key in keys)
    for t, *args in BOOT + actions:
        if len(args) == 1:
            key = args[0]
            events.extend([(t, "k", 0, 0, key), (t + 50, "k", 0, 0, key + 128)])
        elif args[0] == "drag":
            _, x, y, dest_x, dest_y = args
            events.extend([
                (t, "m", x, y, 0), (t + 60, "m", x, y, 1),
                (t + 415, "m", dest_x, dest_y, 1), (t + 920, "m", dest_x, dest_y, 0),
            ])
        else:
            x, y, button = args if len(args) == 3 else (*args, 1)
            events.extend([(t, "m", x, y, 0), (t + 60, "m", x, y, button), (t + 140, "m", x, y, 0)])
    events.append((until, "w", 0, 0, 0))
    script = "".join(f"{t} {op} {x} {y} {arg}\n" for t, op, x, y, arg in sorted(events))
    trace = replay(exe, run, script)
    assert re.findall(r"^\d+ load (\d+)", trace, re.MULTILINE)[:4] == list("0102"), trace
    assert "failed" not in trace and "mouse ffff 0a59:eed4" in trace, trace
    assert re.search(r"OPL [1-9]\d+ PCM 0 peak [1-9]", trace), trace
    for t, digest in frames.items():
        assert f"frame {t} module " in trace, trace
        actual = hashlib.sha256((run / f"frame{t}.raw").read_bytes()).hexdigest()
        assert actual == digest, (t, actual)
    return trace


def play_slot(exe, game, work, data, actions, frames, end, *, scenes=(), keys=(), save=False):
    """Load slot one in a clean copy and check every scene and slot write."""
    folder = prepare(game, work)
    first, fourth = folder / "FQ4GD.0", folder / "FQ4GD.3"
    first.write_bytes(data)
    fourth.write_bytes(bytes(len(data)))
    log = play(exe, folder, actions, frames, end, keys=keys)
    assert log.count("rb FQ4GD.0") >= 2 and first.read_bytes() == data
    actual = re.findall(r" scene (\w+)", log)
    assert actual == list(scenes), (folder, actual, scenes)
    assert ("rb+ FQ4GD.3" in log) == save, folder
    saved = fourth.read_bytes()
    if save:
        assert len(saved) == len(data) and saved[:4] == b"FQ-4", folder
    else:
        assert not any(saved), folder
    return saved


def check(exe, game, work):
    run = prepare(game, work)
    trace = play(exe, run, [(27000, 308, 248)], FRAMES, 32000)
    assert "rb MAPBANK" in trace and "rb FQ4MES" in trace, trace
    print("Verified publisher logo, intro, title, keyboard prompt, FM playback and new game")
