"""Run desktop replays in fresh directories beside isolated game assets."""

import filecmp
import shutil
import subprocess
import tempfile
from pathlib import Path


def directory(work: Path, prefix="smoke-"):
    run = Path(tempfile.mkdtemp(prefix=prefix, dir=work))
    print(f"Replay and frames: {run}", flush=True)
    return run


def stage_binary(exe: Path, dest: Path, *, verify=False) -> Path:
    names = exe.with_name("audio-libraries.txt").read_text(encoding="utf-8").splitlines()
    files = [exe.with_name(name) for name in names] + [exe]
    for src in files:
        if not src.is_file():
            raise FileNotFoundError(src)
        if (dest / src.name).is_symlink():
            raise RuntimeError(f"Refusing to overwrite a symbolic link: {dest / src.name}")
    for src in files:
        target = dest / src.name
        shutil.copy(src, target)
        if verify and not filecmp.cmp(src, target, shallow=False):
            raise RuntimeError(f"Installed file differs from build: {target}")
    return dest / exe.name


def replay(exe: Path, run: Path, events: str, *, timeout=90):
    binary = stage_binary(exe, run)
    (run / "replay.txt").write_text(events, encoding="ascii")
    subprocess.run([binary, "--replay"], check=True, cwd=run.parent, timeout=timeout)
    return (run / "trace.txt").read_text(errors="replace")
