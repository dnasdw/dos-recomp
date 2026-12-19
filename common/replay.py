"""Run desktop replays in fresh directories beside isolated game assets."""

import filecmp
import shutil
import subprocess
import tempfile
from pathlib import Path

coverage_dir = None


def check_no_disc_prompt(module: str, pc: int):
    """Catch even a transient insert-disc message between captured frames."""
    blocks = (coverage_dir / "blocks.txt").read_text(encoding="ascii").splitlines()
    index = blocks.index(f"{module} {pc:08x}")
    for bitmap in coverage_dir.glob("play-*.bin"):
        if bitmap.read_bytes()[index]:
            raise AssertionError(f"{module} reached the disc prompt at {pc:08x} in {bitmap.name}")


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
        # Windows may still hold the previous process image open after
        # wait(). Reuse identical replay files across cold starts.
        if not verify and target.is_file() and filecmp.cmp(src, target, shallow=False):
            continue
        shutil.copy(src, target)
        if verify and not filecmp.cmp(src, target, shallow=False):
            raise RuntimeError(f"Installed file differs from build: {target}")
    return dest / exe.name


def replay(exe: Path, run: Path, events: str, *, timeout=90, special=False, expected_exit=0):
    binary = stage_binary(exe, run)
    (run / "replay.txt").write_text(events, encoding="ascii")
    # Several suites reuse a directory to test a save followed by a cold restart.
    if coverage_dir is not None:
        (run / "blocks.bin").unlink(missing_ok=True)
    result = subprocess.run([binary, "--replay"], cwd=run.parent, timeout=timeout)
    if result.returncode != expected_exit:
        raise subprocess.CalledProcessError(result.returncode, result.args)
    if coverage_dir is not None:
        # An entry event starts a module directly, bypassing the normal launcher.
        special = special or any(line.split()[1:2] == ["e"] for line in events.splitlines())
        prefix = "special-" if special else "play-"
        with tempfile.NamedTemporaryFile(dir=coverage_dir, prefix=prefix, suffix=".bin", delete=False) as out:
            out.write((run / "blocks.bin").read_bytes())
    return (run / "trace.txt").read_text(errors="replace")
