"""Deterministic replays with private copies of the DOS resources."""

import hashlib
import re
import shutil

from common.replay import directory, replay

BLANK = b"    " + bytes(12250)
NEW = (800, 203, 279)


def prepare(game, work, *, name=None):
    if name is None:
        run = directory(work, "darkag-")
    else:
        run = work / name
        run.mkdir()
    for path in game.iterdir():
        name = path.name.upper()
        if path.is_file() and (
            path.suffix.upper() in {".CHR", ".DAT", ".G", ".ASV"}
            or name.startswith(("BGMBANK", "MAPBANK"))
            or name in {"MICRO.MTV", "MICRO.LOG", "MAPH", "DKIBANK", "CHRBANK", "HITOBUF.COM"}
        ):
            shutil.copyfile(path, run / name)
    for i in range(4):
        (run / f"DKGD.{i}").write_bytes(BLANK)
    (run / "DARKS.SYS").write_bytes(b"SOUND=2,220h")
    return run


def play(exe, run, actions, frames, until=None, *, keys=(), special=False, logo=False):
    """Click with (ms, x, y), hold with a button mask, or tap a scan code."""
    events = [(t, "f", 0, 0, t) for t in frames]
    events.extend((t, "k", 0, 0, scan) for t, scan in keys)
    for t, *args in actions:
        if len(args) == 1:
            scan = args[0]
            events.extend([(t, "k", 0, 0, scan), (t + 60, "k", 0, 0, scan + 128)])
        elif len(args) == 2:
            x, y = args
            events.extend(
                [(t, "m", x, y, 0), (t + 60, "m", x, y, 1), (t + 150, "m", x, y, 0)]
            )
        else:
            events.append((t, "m", *args))
    if until:
        events.append((until, "w", 0, 0, 0))
    script = "".join(f"{t} {op} {x} {y} {arg}\n" for t, op, x, y, arg in sorted(events))
    if logo:
        script = "3000 p 0 0 30000\n10000 p 0 0 30001\n" + script
    trace = replay(exe, run, script, special=special)
    if logo:
        assert re.search(r"prelude PCM [1-9]\d+ peak [1-9]", trace)
        assert hashlib.sha256((run / "frame30000.raw").read_bytes()).hexdigest() == (
            "f63c3de0e2715d204bbd7c6ef314bf141d431fd6378905d980b48a5145d84659"
        )
        assert hashlib.sha256((run / "frame30001.raw").read_bytes()).hexdigest() == (
            "ae4e255c558f5e684350ff0f57482d558f2e0e7b44b7c4ac3f3bbd7586c83389"
        )
    assert "failed" not in trace and "vector 15=0200:0136" in trace, trace
    assert "vector 15=0746:0adc" in trace and "mouse ffff 0746:f9b4" in trace, trace
    assert re.search(r"OPL [1-9]\d+ PCM 0 peak [1-9]", trace), trace
    for t, expected in frames.items():
        assert f"frame {t} module " in trace, trace
        digest = hashlib.sha256((run / f"frame{t}.raw").read_bytes()).hexdigest()
        assert digest == expected, (t, digest)
    return trace


def check(exe, game, work):
    run = prepare(game, work)
    frames = {
        500: "c8fdc036a71b2b62575fd971c83f23f507e5f60cd270ef015480d54c12fdff36",
        3200: "4f444313eb84f3b86548cdc9ce3f63ee88941c86c649cf4378ecdbd4f252adfd",
        5300: "e32aee514d178a0622a29d85d2a7465eec1881f2e0feb3f7ddccd01672fe7415",
        6600: "38d4eb82413b601c35b991fb6b229130b1ac597d3980f82f03d47aab65446857",
    }
    trace = play(exe, run, [NEW, (4300, 28), (5900, 300, 331)], frames, logo=True)
    assert "rb MAPBANK3" in trace and trace.count("rb SERI.DAT") >= 3, trace
    print("Verified font installation, FM sound, new game, keyboard and mouse dialogue")
