"""Compare the native overlays and save handling with the unpacked DOS code."""

import hashlib
import shutil

from unicorn.x86_const import (
    UC_X86_REG_DS,
    UC_X86_REG_ES,
)

from common.dos import checked_file, dos_file

from ..generate import DATA, HASHES, TABLES, unpack
from . import checkpoints, encounters, reference, smoke
from .smoke import NEW, play, prepare

CAMPAIGN = "762d20e5ea0356a82a96eea2c4f0403919af1f57d6c96b388b3c0afbed30b4ae"


def dos_header(image, slot):
    """Execute the load and save header transfers, excluding the DOS file calls."""
    uc = reference.machine(image)
    header = TABLES * 16 + 0x357C
    uc.mem_write(header, slot[:0x100])
    for start, end, ds, es in (
        (0x6743, 0x67DC, TABLES, DATA),
        (0x662C, 0x66A7, DATA, TABLES),
    ):
        uc.reg_write(UC_X86_REG_DS, ds)
        uc.reg_write(UC_X86_REG_ES, es)
        reference.execute(uc, start, end, count=256)
    return bytes(uc.mem_read(header, 0x3C))


def campaign(exe, game, work, image):
    first = dos_file(game, "DKGD.0")
    source = first.read_bytes() if first.is_file() else b""
    if hashlib.sha256(source).hexdigest() != CAMPAIGN:
        print("Skipping campaign and checkpoint checks: different or missing DKGD.0")
        return
    save = [
        (800, 211, 214),
        (2250, 16, 176),
        (3100, 81, 231),
        (4000, 128, 248),
        (4900, 266, 232),
    ]
    for count in (0, 0xFFFF):
        run = prepare(game, work)
        # MAIN increments a 32-bit load count as two 16-bit words.
        slot = bytearray(source)
        slot[0x32:0x36] = count.to_bytes(4, "little")
        (run / "DKGD.0").write_bytes(slot)
        play(
            exe,
            run,
            save,
            {
                1800: "ca56f7dfcec75f9ca85ec115fffe606229440f078e0b6ded6a90dc03b87bb61e",
                4300: "719b0225e5b527cd5ef9e52ba38ae88c3b2d937facdcd94eed52e5d9132e61ab",
                5600: "8cf1ebbe30a557be481adc720539702225eb9e28012c94972e2403085d22afbe",
            },
        )
        saved = (run / "DKGD.1").read_bytes()
        expected = dos_header(image, bytes(slot))
        assert expected[0x32:0x36] == (count + 1).to_bytes(4, "little")
        assert saved[:4] == expected[:4] and saved[8:0x3C] == expected[8:]
        assert saved[0x100:] == slot[0x100:]
        assert (run / "DKGD.0").read_bytes() == slot

    travel = [
        (800, 212, 231),
        (2350, 12, 16),
        (4000, 180, 394, 1),
        (5600, 180, 394, 0),
        (6400, 28),
        (8150, 450, 112, 1),
        (8920, 450, 112, 0),
        (9300, 320, 330, 1),
        (11200, 320, 330, 0),
    ]
    trace = play(
        exe,
        run,
        travel,
        {
            3600: "1f588ebcb54c29095df9eb32acadef17b0ced7568ffd517e7a21186dc2b3e2af",
            6100: "38b0652677b60f55846a32e36a7c49cb3d432accb31490810d42a1b5325cd526",
            7400: "b7c056b1bd41d53b17bf72f1c3a8617b4934f002578bbadb70f0cf9cab3982bb",
            10600: "93eb64326faf255fd662880e558d8c4cdafa882c5bf5021e1d9fe741dc7f85d2",
        },
        11400,
    )
    assert trace.count("rb MAPBANK1") == 2, trace
    leave = [(800, 212, 231), (2250, 16, 176), (3100, 82, 262), (4400, 309, 249)]
    trace = play(
        exe,
        run,
        leave,
        {
            3900: "92693814976973b757737cc1e0c93fa976a35f6c60720b747916974f776141a6",
        },
        5400,
    )
    assert "pit 65536" in trace and "exit 1 4c" in trace, trace
    print("Verified DOS save headers, load count carry, restart, travel and exit")
    checkpoints.check(exe, game, work, image, source)
    encounters.check(exe, game, work, image, source)


def check(exe, game, work):
    raw = checked_file(game, "MAIN.EXE", HASHES)
    unpacked = unpack(raw)
    reference.check_exepack(raw, unpacked)
    smoke.check(exe, game, work)
    campaign(exe, game, work, unpacked[0])
    run = prepare(game, work)
    # Advance the opening dialogue, then hold Right on the first field.
    actions = [NEW] + [(2500 + 250 * i, 28) for i in range(474)]
    trace = play(
        exe,
        run,
        actions,
        {
            97000: "a54d0278853c4350a4ff78fc3813fb1143c71a951661af45d9e70486c4ccc94d",
            124000: "e3c4d85dc3cd77fcdfa9dea151e73f30f874aa2a56e6a93f01130c2fb40138b6",
            125800: "cb6308041c9d078fbacb05bf77c721be831461bfc50515331e9a6b3e60268e23",
        },
        keys=[(124300, 77), (124900, 205)],
    )
    assert "rb MAPBANK1" in trace and "rb NEW_1.CHR" in trace, trace

    watch = [(800, 211, 296)]
    trace = play(
        exe,
        run,
        watch,
        {
            5000: "4491b8bcf3c40d4653ee26d60ad0195b6748e307f342c21f27541a8fe92297d2",
            20000: "bb95e546952feb78367940eea8f4c18defec0e203a68de84def1ada0987110d8",
            225000: "128c8c94a3b4b2d39c88f36f92c580eceb6450d4e47940eec7e865c6436d2816",
            260000: "0d361298b41bc9366376262e747ea717d4eb13d585b268cd3c20b6aa5acc0568",
        },
    )
    assert "overlay 2" in trace and "rb CH08_R2.G" in trace, trace
    # The two ASVs share the same decoder and entry. Exercise END without
    # requiring a completed campaign. Only the private copy changes.
    run = prepare(game, work)
    shutil.copyfile(run / "END.ASV", run / "OPEN.ASV")
    trace = play(
        exe,
        run,
        watch,
        {
            6300: "b13c7c48049016dafa2d30ac76d0485bdb51461c2c3a88bdb2b019216993e7c5",
            124000: "d4ace8ad9cc579715d6bb48e7c3e0000b7a7d41c3697dd716d51b30c5d144c33",
        },
        special=True,
    )
    assert "overlay 3" in trace and "rb SARA2.G" in trace, trace
    print("Verified prologue, map entry, opening and isolated ending")
