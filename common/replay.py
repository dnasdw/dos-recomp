"""Run desktop replays in fresh directories beside isolated game assets."""

import shutil
import subprocess
import tempfile
from pathlib import Path


def directory(work: Path, prefix="smoke-"):
    run = Path(tempfile.mkdtemp(prefix=prefix, dir=work))
    print(f"Replay and frames: {run}", flush=True)
    return run


def replay(exe: Path, run: Path, events: str):
    binary = run / exe.name
    shutil.copy(exe, binary)
    (run / "replay.txt").write_text(events, encoding="ascii")
    subprocess.run([binary, "--replay"], check=True, cwd=run.parent, timeout=90)
    return (run / "trace.txt").read_text(errors="replace")
