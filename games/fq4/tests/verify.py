"""Compare compiled routines with MAIN.EXE, then exercise gameplay and saving."""

import hashlib
import struct
import subprocess

from analyze import load_mz
from unicorn import UC_ARCH_X86, UC_MODE_16, Uc
from unicorn.x86_const import (
    UC_X86_REG_CS,
    UC_X86_REG_CX,
    UC_X86_REG_DI,
    UC_X86_REG_DS,
    UC_X86_REG_ES,
    UC_X86_REG_SI,
    UC_X86_REG_SP,
    UC_X86_REG_SS,
)

from common.dos import checked_file
from common.replay import directory

from ..generate import BASE, HASHES
from . import checkpoints, smoke


def compare(exe, game, work):
    image, ss, sp, cs, _ = load_mz(checked_file(game, "MAIN.EXE", HASHES), BASE)
    run = directory(work, "rules-")
    requests = bytearray()
    expected = bytearray()

    def reference(ip, ds, cx=0):
        uc = Uc(UC_ARCH_X86, UC_MODE_16)
        uc.mem_map(0, 0x100000)
        uc.mem_write(BASE * 16, image)
        uc.mem_write(ss * 16 + sp - 2, b"\xff\xff")
        uc.reg_write(UC_X86_REG_CS, cs)
        uc.reg_write(UC_X86_REG_DS, ds)
        uc.reg_write(UC_X86_REG_SS, ss)
        uc.reg_write(UC_X86_REG_SP, sp - 2)
        uc.reg_write(UC_X86_REG_ES, 0x6000)
        uc.reg_write(UC_X86_REG_CX, cx)
        requests.extend(struct.pack("<H", ip))
        return uc

    def execute(uc, ip):
        uc.emu_start(cs * 16 + ip, cs * 16 + 0xFFFF, count=1024)
        assert uc.reg_read(UC_X86_REG_SP) == sp
        for reg in (UC_X86_REG_CX, UC_X86_REG_SI, UC_X86_REG_DI, UC_X86_REG_SP):
            expected.extend(struct.pack("<H", uc.reg_read(reg)))

    # Compare the shuffled table and state after both index and seed wraparound.
    for index, offset, seed in [(0, 0, 0), (255, 0, 0), (254, 127, 128), (255, 255, 255)]:
        for limit in [0, 1, 2, 100, 255]:
            state = struct.pack("<HHB", index, offset, seed)
            table = bytes(range(256))
            uc = reference(0xCB33, 0x24EC, limit)
            requests.extend(struct.pack("<H", limit) + state + table)
            uc.mem_write(0x24EC0 + 0xDA, state)
            uc.mem_write(ss * 16 + 0x7600, table)
            execute(uc, 0xCB33)
            expected.extend(uc.mem_read(0x24EC0 + 0xDA, 5))
            expected.extend(uc.mem_read(ss * 16 + 0x7600, 256))

    # A zero run count encodes 256 bytes. Surround the run with two literals.
    for length in [1, 2, 127, 128, 255, 256]:
        data = struct.pack("<HH5B", 0xFE, length + 2, 13, 0xFE, 42, length & 255, 9)
        uc = reference(0xED06, 0x5000)
        requests.extend(data.ljust(16, b"\0"))
        uc.mem_write(0x50000, data)
        execute(uc, 0xED06)
        expected.extend(uc.mem_read(0x60000, 260))

    src, dst = run / "in.bin", run / "out.bin"
    src.write_bytes(requests)
    subprocess.run([exe.with_name("fq4_rules" + exe.suffix), src, dst], check=True, timeout=10)
    assert dst.read_bytes() == expected, run
    print("20 random number and 6 run-length decoding cases matched DOS")


def campaign(exe, game, work):
    run = smoke.prepare(game, work)
    source = (run / "FQ4GD.0").read_bytes()
    # World-map positions and available commands depend on the supplied campaign.
    if (
        hashlib.sha256(source).hexdigest()
        != "78df19e104715dad882d0c4f0fc83a685ec38b6ad1da58309518e3549c22f79c"
    ):
        print("Skipped battle, map save/reload and checkpoints (different slot 1 campaign)")
        return
    # Explore with the third unit, then use the keyboard in battle.
    smoke.play(
        exe,
        run,
        [(27000, 292, 166), (30000, 528, 80), (32000, 466, 152), (36200, 75), (38000, 80)],
        {
            35500: "d2b0c11080e122c52d4e21220fc16356432d9bc831af465c515c856027cc6435",
            40000: "194cb4544bb6399f9e4f5b32ce014e567a2566cf0054493682e5ccabb8a6824d",
            46000: "7075c03bed2a2a24f2730f8c5a62920c3260781f4ed51ae02b1300c85d679115",
        },
        46500,
    )
    print("Verified exploration, battle movement, damage and casualty dialogue")
    slot = run / "FQ4GD.3"
    slot.write_bytes(bytes(len(source)))
    trace = smoke.play(
        exe,
        run,
        [(27000, 292, 166), (30000, 560, 111), (32100, 480, 72), (33900, 461, 167)],
        {29500: "68118fc254cb9ef242e6f51b3927a272ffb56f2ef71f8e303bf0c7b5e1f5c322"},
        36000,
    )
    saved = slot.read_bytes()
    assert "rb+ FQ4GD.3" in trace and len(saved) == 32274
    assert saved[:4] == b"FQ-4" and saved[8:32] == source[8:32]
    assert saved[256:] == source[256:]
    trace = smoke.play(
        exe,
        run,
        [(27000, 300, 213), (30000, 560, 111), (32100, 480, 104), (34500, 416, 210)],
        {
            29500: "f62e79813a2a8c6867e3bb50244287cd11035a2578d952f512bead02b48d4fb8",
            36000: "7ea5d244991f2ab487c945b64d794a90aa6f65e49e158f33669e058368d8a6c6",
        },
        41500,
    )
    assert trace.count("rb FQ4GD.3") >= 2 and "exit 2 4c00" in trace
    assert "rb HWAEI.PIC" in trace and trace.count("exit 0 ") == 3
    assert slot.read_bytes() == saved and (run / "FQ4GD.0").read_bytes() == source
    print("Verified map, save to slot 4, restart, reload and exit through SPIC")
    checkpoints.check(exe, game, work, source)


def check(exe, game, work):
    compare(exe, game, work)
    smoke.check(exe, game, work)
    campaign(exe, game, work)
