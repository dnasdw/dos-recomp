"""Capture the resident MZ image at the entry to the Microsoft LINK manager."""

import hashlib
import os
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

from common.dos import word

BASE = 0x1100
RESIDENT = 0x2C9AA
DIGEST = "f1dd18b6fb93a81caef2ece79aa0af362333f9d4373475934bf93e425e2cf567"


def snapshot(run, kb):
    state = run / "STATE.BIN"
    state.unlink(missing_ok=True)
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy",
               SDL_RENDER_DRIVER="software")
    result = subprocess.run(
        ["dosbox", "-noprimaryconf", "-nolocalconf", "-set", "cpu_cycles=20000",
         "-c", "mount c .", "-c", "c:", "-c", "cap", "-c", f"loadfix -{kb} main",
         "-c", "exit"],
        cwd=run, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=30,
    )
    if result.returncode or not state.is_file():
        raise RuntimeError(f"DOSBox Staging extraction failed: {result.stdout[-800:]!r}")
    data = state.read_bytes()
    if len(data) != 10 + 6 * 0x8000:
        raise ValueError("Incomplete DOS image capture")
    base, ss, sp, ip, cs = struct.unpack_from("<5H", data)
    if (ss - base, sp, ip, cs - base) != (0x36F9, 0x17F6, 0xBFA, 0x831):
        raise ValueError("Unexpected LINK entry")
    return base, data[10:10 + RESIDENT]


def extract(raw):
    work = Path(__file__).resolve().parents[2] / ".work" / "jxqy"
    work.mkdir(parents=True, exist_ok=True)
    if not shutil.which("nasm") or not shutil.which("dosbox"):
        raise RuntimeError("Install NASM and DOSBox Staging on PATH for JXQY extraction")
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        run = Path(tmp)
        (run / "MAIN.EXE").write_bytes(raw)
        subprocess.run(["nasm", "-f", "bin", Path(__file__).with_name("capture.asm"),
                        "-o", "CAP.COM"], check=True, cwd=run)
        base, data = snapshot(run, 64)
        other, second = snapshot(run, 65)

    # The same program loaded 1 KiB higher changes only relocated segment words.
    if other - base != 64:
        raise ValueError("Unexpected LOADFIX allocation")
    image = bytearray(data)
    sites = []
    pos = 0
    while pos < len(data):
        if data[pos] == second[pos]:
            pos += 1
            continue
        if word(second, pos) - word(data, pos) != 64:
            raise ValueError(f"Inconsistent relocation at {pos:#x}")
        struct.pack_into("<H", image, pos, word(data, pos) + BASE - base)
        sites.append(pos)
        pos += 2
    if len(sites) != 2407 or hashlib.sha256(image).hexdigest() != DIGEST:
        raise ValueError("Unexpected relocated MAIN image")
    return bytes(image), sites
