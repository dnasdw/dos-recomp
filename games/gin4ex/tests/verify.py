"""Compare the original DOS mouse callback and replay two campaigns."""

import hashlib
import struct
import subprocess

from analyze import load_mz
from unicorn import UC_ARCH_X86, UC_MODE_16, Uc
from unicorn.x86_const import (
    UC_X86_REG_BX,
    UC_X86_REG_CS,
    UC_X86_REG_CX,
    UC_X86_REG_DI,
    UC_X86_REG_DX,
    UC_X86_REG_IP,
    UC_X86_REG_SI,
    UC_X86_REG_SP,
    UC_X86_REG_SS,
)

from common.dos import checked_file, dos_file
from common.iso9660 import iso_file
from common.replay import directory, replay

from ..generate import HASHES
from . import campaigns, checkpoints, smoke


def compare(exe, game, work):
    run = directory(work, "rules-")
    iso = checked_file(game, "G4X.ISO", HASHES)
    image = load_mz(iso_file(iso, "G4XSELSD.EXE"), 0x600)[0]
    strategy = iso_file(iso, "G4XSTR.EXE")
    expected = bytearray(strategy[-32:] + strategy[:32])
    requests = bytearray()
    for x, y, buttons in [
        (0, 0, 0),
        (639, 399, 1),
        (319, 200, 2),
        (320, 201, 3),
        (33, 155, 0),
    ]:
        requests.extend(struct.pack("<HHH", x, y, buttons))
        uc = Uc(UC_ARCH_X86, UC_MODE_16)
        uc.mem_map(0, 0x110000)
        uc.mem_write(0x6000, image)
        uc.mem_write(0x11330 + 0x611, b"\1")
        uc.mem_write(0x11330 + 0x546, b"\1")
        uc.reg_write(UC_X86_REG_CS, 0x9D1)
        uc.reg_write(UC_X86_REG_SS, 0x8000)
        uc.reg_write(UC_X86_REG_SP, 0x7FFC)
        uc.reg_write(UC_X86_REG_BX, buttons)
        uc.reg_write(UC_X86_REG_CX, x)
        uc.reg_write(UC_X86_REG_DX, y)
        uc.reg_write(UC_X86_REG_SI, x - 320)
        uc.reg_write(UC_X86_REG_DI, y - 200)
        uc.emu_start(0x9D10 + 0x2FF, 0x9D10 + 0x351, count=20000)
        assert (
            uc.reg_read(UC_X86_REG_IP) == 0x351 and uc.reg_read(UC_X86_REG_SP) == 0x7FFC
        )
        state = uc.mem_read(0x11330 + 0x53E, 8)
        assert struct.unpack("<4H", state) == (
            x,
            y,
            1 - (buttons & 1),
            1 - (buttons >> 1),
        ), state
        expected.extend(state)
    src, dst = run / "input.bin", run / "output.bin"
    src.write_bytes(requests)
    subprocess.run(
        [
            exe.with_name("gin4ex_rules" + exe.suffix),
            src,
            dst,
            dos_file(game, "G4X.ISO"),
        ],
        check=True,
        timeout=15,
    )
    assert dst.read_bytes() == expected, run
    print("Verified independent read-only CD streams and five DOS mouse callback cases")


def opening(exe, game, work):
    run = smoke.prepare(game, work)
    events = smoke.click(900, 315, 178) + "14000 f 0 0 14\n46000 f 0 0 46\n"
    trace = replay(exe, run, events + smoke.click(47000, 260, 160) + "52000 f 0 0 52\n")
    smoke.frames(
        run,
        trace,
        {
            14: (3, "2d076096d87a7d9774fa04de12ba7a5a2fa9a6545afaeeffe39c00387571507c"),
            46: (3, "18281ea0f45275810cdd57fbfd3df178b34d643613f7ea249da6771f5e014108"),
        },
    )
    assert "frame 52 module 4 " in trace
    print("Verified opening credits, animation and click to skip")


def mouse_sweep(run):
    # The game draws its own pointer. Locate its left edge on the map against
    # the original background, away from systems with a hover highlight.
    before = (run / "frame8.raw").read_bytes()
    for i in range(32):
        frame = (run / f"frame{i + 10}.raw").read_bytes()
        changed = []
        for y in range(120, 136):
            for x in range(96, 240):
                p = 4 * (640 * y + x)
                if frame[p : p + 4] != before[p : p + 4]:
                    changed.append(x)
        expected = 110 + 3 * i
        assert changed and expected <= min(changed) <= expected + 2, (i, changed[:5])
    print("Verified 32 consecutive strategic map cursor positions at 16 ms intervals")


def campaign(exe, game, work):
    run = smoke.prepare(game, work)
    events = smoke.scenario(4) + "20800 f 0 0 8\n"
    for i in range(32):
        t = 20810 + 16 * i
        events += f"{t} m {110 + 3 * i} 120 0\n{t + 16} f 0 0 {i + 10}\n"
    events += "21400 m 200 100 0\n21900 f 0 0 3\n"
    events += (
        smoke.click(22000, 610, 356)
        + smoke.click(23500, 495, 338)
        + smoke.click(25100, 210, 92)
    )
    trace = replay(exe, run, events + "26500 f 0 0 4\n")
    mouse_sweep(run)
    smoke.frames(
        run,
        trace,
        {
            3: (5, "dc1cb23c5934e4a7ae7db82a5929702160b791c489d46f21fc8fa811176ceb71"),
            4: (5, "de9690c4da0711528a475b0d120310bbb98d57e3e17fc65a43264816981eb94c"),
        },
    )
    slot = dos_file(run, "G4XUSR00.DAT")
    saved = slot.read_bytes()
    assert len(saved) == 102964 and saved[:8] == bytes.fromhex("996493b403003200")
    trace = replay(
        exe, run, smoke.BOOT + smoke.click(6300, 200, 100) + "8800 f 0 0 5\n"
    )
    smoke.frames(
        run,
        trace,
        {5: (5, "916373e4dbed6e772834660f99d62f09cc213cd59fd13552005035f1291fd881")},
    )
    assert trace.count("rb g4xusr00.dat \n") >= 2 and slot.read_bytes() == saved
    transit = dos_file(run, "$TRANSIT.TMP").read_bytes()
    assert checkpoints.disk_slot(transit) == saved
    assert (
        hashlib.sha256((run / "G4X.ISO").read_bytes()).hexdigest() == HASHES["G4X.ISO"]
    )
    print(
        "Verified scenario 4, saving to the first slot and reloading in a new process"
    )

    run = smoke.prepare(game, work)
    events = smoke.scenario(1) + smoke.click(23000, 455, 383)
    trace = replay(exe, run, events + "41000 f 0 0 6\n140000 f 0 0 7\n")
    smoke.frames(
        run,
        trace,
        {
            6: (6, "88d5c3eb404625015c11a3679e0dfabe018d9fbbfd1722bf900f564ee6e091d6"),
            7: (5, "07f2268286312f8bb89a60976a583ff3ab85c60a9343fe9201178eeb9c6dabea"),
        },
    )
    assert "exit 6 4c03" in trace
    print("Verified scenario 1, tactical resolution and return to strategy")
    return saved


def check(exe, game, work):
    compare(exe, game, work)
    smoke.check(exe, game, work)
    opening(exe, game, work)
    saved = campaign(exe, game, work)
    pack = checkpoints.check(exe, game, work, saved)
    campaigns.check(exe, game, work, pack)
