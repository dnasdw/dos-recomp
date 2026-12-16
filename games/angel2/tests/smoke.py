"""Exercise the linked desktop binary with isolated copies of the DOS files."""

import hashlib
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

# Golden frames for the Y13 sound configuration. No game bytes are stored here.
FRAMES = {
    1: "cb657106b44313a9b84ebe8d08895918179f98c1412d00a2e478c194e0907e6c",
    2: "9efd528620a915bd5bf29f9de7927e8b11d8a3ee14a517954536611bfe6e732d",
    3: "f2a5880e925f4f6dcd7453ad2608ff0429bfa20332e5859f3847fb2dda873496",
    4: "7969c91bced28ca40acf447175a6ccd3d68a0bc9c1dbc435a627504978608fa2",
    6: "d903c4c3b3615fd98fa2d1c82f6b30573d577dcf8b239473db83b8ec8bd39208",
    18: "5201a8703ab60b8b0953cfe69cb620d9de5a165334b3f4c89f234ec2ce9ca30b",
    22: "5d3612c1aaa1083dd6c75f1d49810301ce61292ef40e96ff4f984768dc911c22",
}


def replay_text():
    events = []

    def click(t, x, y, b=1):
        events.extend([(t - 180, "m", x, y, 0), (t, "m", x, y, b), (t + 150, "m", x, y, 0)])

    def escape(t):
        events.extend([(t, "k", 0, 0, 1), (t + 100, "k", 0, 0, 129)])

    def shot(t, n):
        events.append((t, "f", 0, 0, n))

    escape(5200)
    shot(10000, 1)  # title
    click(11200, 545, 83)
    shot(12000, 2)  # difficulty
    click(13000, 550, 60)
    shot(16200, 3)  # story
    escape(16500)
    shot(25000, 4)  # battle
    for i in range(28):
        click(25300 + 550 * i, 310, 286)
    click(43000, 345, 240, 2)
    shot(44500, 6)  # unit information
    click(46600, 323, 110)
    click(48000, 310, 125)
    click(50000, 330, 178, 2)
    escape(51800)
    shot(53100, 18)
    click(54000, 483, 277)
    click(56100, 275, 230)  # save in the copy's last slot
    escape(58000)
    click(58900, 477, 253)
    click(61000, 270, 230)
    shot(67000, 22)

    return "".join(" ".join(map(str, e)) + "\n" for e in sorted(events))


def check(exe: Path, game: Path, work: Path, *, fresh=False):
    # Never replay over a user's actual save slots, even after interrupted tests.
    run = Path(tempfile.mkdtemp(prefix="smoke-", dir=work))
    print(f"Replay and frames: {run}", flush=True)
    extensions = {".SWF"} if fresh else {".SWF", ".TST"}
    for src in game.iterdir():
        if src.suffix.upper() in extensions:
            shutil.copyfile(src, run / src.name.upper())
    # Keep timing independent of the user's sound card selection.
    (run / "SET.TXT").write_bytes(b"Y13\r\n\x1a")
    binary = run / exe.name
    shutil.copy(exe, binary)
    (run / "replay.txt").write_text(replay_text())
    subprocess.run([binary, "--replay"], check=True, cwd=work, timeout=90)
    log = (run / "trace.txt").read_text(errors="replace")
    for m in (0, 1, 23, 25, 27, 29):
        if not re.search(rf"^\d+ load {m}$", log, re.MULTILINE):
            raise RuntimeError(f"Missing module {m}")
    if not re.search(r"OPL [1-9]\d+ PCM [1-9]\d+ peak [1-9]\d+", log):
        raise RuntimeError("Missing sound output")
    if (
        log.partition("wb+ WAR4.TST ")[2].count("rb WAR4.TST ") < 2
        or (run / "WAR4.TST").stat().st_size < 100
    ):
        raise RuntimeError("Save and reload did not finish")
    for frame, expected in FRAMES.items():
        raw = (run / f"frame{frame}.raw").read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected:
            raise RuntimeError(f"Invalid frame {frame}")
        print(frame, hashlib.sha256(raw).hexdigest())
    print("Smoke test passed")
    return run
