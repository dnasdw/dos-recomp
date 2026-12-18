"""Compare the original and lifted loss/win predicates on identical boards."""

import csv
import struct
import subprocess

from common.dos import dos_file

from ..extract import images


def boards():
    # Unit IDs occupy seven bits. Include the "already acted" bit, which
    # must not change the identity of an escort or an enemy commander.
    for stage in [*range(39), 42, 43, 49]:
        allies = {3: [1, 3], 4: [0, 24], 8: [8], 9: [0, 9], 11: [8]}.get(stage, [0])
        bosses = {
            1: [16],
            2: [18],
            3: [17],
            5: [25, 26],
            6: [19],
            7: [18],
            13: [24],
            14: [8],
            15: [9],
            16: [10],
            17: [11],
            18: [12],
            19: [13],
            20: [28],
            22: [28],
            26: [1],
            30: [27],
            36: [1],
        }.get(stage, [41])
        friends = {1800 + i: (1, u | 128) for i, u in enumerate(allies)}
        enemies = {1520 + i: (2, u | 128) for i, u in enumerate(bosses)}
        live = friends | enemies
        for pos in friends:
            yield (
                stage,
                f"lost-{live[pos][1] & 127}",
                {p: u for p, u in live.items() if p != pos},
            )
        yield stage, "active", live
        yield stage, "clear", friends
        if bosses != [41]:
            for pos in enemies:
                changed = {p: u for p, u in live.items() if p != pos}
                yield stage, f"defeat-{live[pos][1] & 127}", changed | {1500: (2, 41)}
        if stage in (4, 9, 11, 23, 24, 27):
            # Positions here are linear indexes into the 50x50 board.
            if stage == 27:
                edges = [p + d for p in (565, 615, 665, 715) for d in (0, 1, 10, 11)]
            else:
                limit = {4: 175, 9: 934, 11: 280, 23: 525, 24: 1031}[stage]
                edges = [limit - 1, limit]
            escort = max(friends)
            for pos in edges:
                board = live.copy()
                board[pos] = board.pop(escort)
                yield stage, f"tile-{pos}", board


def reference(image):
    from unicorn import UC_ARCH_X86, UC_MODE_16, Uc
    from unicorn import x86_const as x

    u = Uc(UC_ARCH_X86, UC_MODE_16)
    u.mem_map(0, 0x100000)
    u.mem_write(0x9600, image)
    u.mem_write(0x281A0 + 0x22, struct.pack("<HH", 0x5000, 0x50A0))
    u.mem_write(0x47FFC, struct.pack("<HH", 0, 0x6000))

    def judge(stage, board, ip):
        u.mem_write(0x281A0 + 0x2E77, struct.pack("<H", stage))
        u.mem_write(0x50000, board[:2500])
        u.mem_write(0x50A00, board[2500:])
        for reg, value in (
            ("CS", 0x1BB7),
            ("DS", 0x281A),
            ("SS", 0x4000),
            ("SP", 0x7FFC),
            ("AX", 0),
            ("BX", 0),
            ("CX", 0),
            ("DX", 0),
            ("SI", 0),
            ("ES", 0),
            ("FLAGS", 2),
        ):
            u.reg_write(getattr(x, "UC_X86_REG_" + reg), value)
        u.emu_start(0x1BB70 + ip, 0x60000, count=200000)
        if (
            u.reg_read(x.UC_X86_REG_CS),
            u.reg_read(x.UC_X86_REG_IP),
            u.reg_read(x.UC_X86_REG_SP),
        ) != (0x6000, 0, 0x8000):
            raise RuntimeError(f"Original predicate failed to return at stage {stage}")
        return u.reg_read(x.UC_X86_REG_DX)

    return judge


def check(driver, game, out):
    image = next(data for module, _, data, *_ in images(game) if module == 29)
    judge = reference(image)
    expected = []
    path = out / "boards.bin"
    with path.open("wb") as f:
        for stage, name, units in boards():
            board = bytearray(5000)
            for pos, (side, unit) in units.items():
                board[pos] = unit
                board[2500 + pos] = side
            f.write(struct.pack("<H", stage) + board)
            results = tuple(judge(stage, bytes(board), ip) for ip in (12, 19))
            expected.append((stage, name, *results))
    result = subprocess.run(
        [driver, path], cwd=out, check=True, capture_output=True, text=True, timeout=30
    )
    stages = {}
    with (out / "rules.csv").open("w", newline="") as f:
        rows = csv.writer(f)
        rows.writerow(("stage", "case", "dos_loss", "dos_win", "native_loss", "native_win"))
        for (stage, name, loss, win), line in zip(
            expected, result.stdout.splitlines(), strict=True
        ):
            actual = tuple(map(int, line.split()))
            rows.writerow((stage, name, loss, win, *actual[1:]))
            if actual != (stage, loss, win):
                raise RuntimeError(f"Stage {stage} {name}: DOS {(loss, win)} vs native {actual}")
            stages.setdefault(stage, set()).add((loss, win))
    for stage, pairs in stages.items():
        if not {(89, 78), (78, 78), (78, 89)}.issubset(pairs):
            raise RuntimeError(f"Insufficient coverage for stage {stage}: {pairs}")
    return f"{len(stages)} stage IDs, {len(expected)} boards, {len(expected) * 2} DOS/native checks"


def check_effects(game, out, read_body):
    """Run the DOS effect loops on the same units and compare with in-game saves.

    Supply the already selected targets and ranks. Fire takes the hit count
    computed before animation. Only its rendering and delays are skipped.
    """
    from unicorn import UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_16, Uc
    from unicorn import x86_const as x

    image = next(data for module, _, data, *_ in images(game) if module == 29)
    # start CS, image-relative entry and exit, strength on occupied tiles
    effects = {
        "fire": (0x1F81, 0x162B0, 0x162C8, {}),
        "lightning": (0x2076, 0x17181, 0x171C5, {1275: 3, 1277: 1}),
        "ice": (0x1FD4, 0x169CA, 0x169F9, {1275: 1, 1277: 3, 1278: 2}),
        "heal": (0x204E, 0x16FFE, 0x17042, {1277: 2, 1278: 3}),
        "boss-109": (0x1F81, 0x162B0, 0x162C8, {}),
    }
    for centre, outer in ((50, 35), (50, 36), (51, 34), (51, 35), (51, 36)):
        mask = {1275: 3, 1225: 2, 1325: 2, 1274: 2, 1276: 2, 1277: 1}
        effects[f"shock-{centre}-{outer}"] = (*effects["lightning"][:3], mask)
    for rank, strength in enumerate((3, 4, 4, 5), 1):
        mask = {}
        for tile in (1275, 1225, 1175, 1125, 1075, 1274, 1273, 1272, 1224, 1174, 1324):
            row, col = divmod(tile, 50)
            mask[tile] = max(0, strength - abs(row - 25) - abs(col - 25))
        effects[f"bolt-{rank}"] = (*effects["lightning"][:3], mask)
    for hp in (1, 170):
        mask = {1277: 2, 1278: 3, 1228: 2, 1328: 2, 1279: 2, 1227: 1, 1327: 1}
        effects[f"heal-group-{hp}"] = (*effects["heal"][:3], mask)
    # Rest at 1F31:005D computes 15% of maximum HP and caps the result.
    for name in ("rest-160-solo", "rest-160-pair", "rest-220-pair", "rest-221-pair", "rest-222-pair"):
        effects[name] = (0x1F31, 0x15D6D, 0x15D93, {})
    ds = 0x281A0
    stats = dos_file(game, "DATA.SWF").read_bytes()
    if len(stats) != 2730:
        raise ValueError("Unexpected DATA.SWF")
    with (out / "effects.csv").open("w", newline="") as f:
        rows = csv.writer(f)
        rows.writerow(("skill", "field", "before", "dos", "native"))
        for name, (cs, entry, stop, mask) in effects.items():
            before = read_body(out / name / "WAR0.TST")
            after = read_body(out / name / "WAR4.TST")
            u = Uc(UC_ARCH_X86, UC_MODE_16)
            u.mem_map(0, 0x100000)
            u.mem_write(0x9600, image)
            for src, dest, size in [
                (7808, 0x464A, 1440),
                (9248, 0x4C66, 1440),
                (5008, 0x55AE, 150),
                (5158, 0x56DA, 150),
                (11410, 0x3C93, 150),
                (11094, 0x5644, 150),
                (10944, 0x3BFD, 150),
            ]:
                u.mem_write(ds + dest, bytes(before[src : src + size]))
            u.mem_write(ds + 0x8838, stats)
            u.mem_write(0x50000, bytes(before[8:2508]))
            u.mem_write(0x50A00, bytes(before[2508:5008]))
            for pos, value in mask.items():
                u.mem_write(0x52000 + pos, bytes([value]))
            boss = name == "boss-109"
            for off, value in [
                (0x22, 0x5000),
                (0x24, 0x50A0),
                (0x1A9, 0x5200),
                (0x2E77, 37 if boss else 0),
                (0x1EF6, 1 if cs in (0x204E, 0x1FD4) else 2),
                (0x6C0E, 1),
                (0x6CB4, int(name[-1]) if name.startswith("bolt-") else 1),
                (0x5230, 108 if boss else 30),
                (0x5236, 573 if boss else 1275),
            ]:
                u.mem_write(ds + off, struct.pack("<H", value))
            u.reg_write(x.UC_X86_REG_CS, cs)
            u.reg_write(x.UC_X86_REG_SS, 0x4000)
            u.reg_write(x.UC_X86_REG_SP, 0x8000)
            u.reg_write(x.UC_X86_REG_DS, 0x281A)
            if cs == 0x1F31:
                # Class 6, second rank. The selected unit's HP is at DS:464A.
                u.mem_write(ds + 0x319F, bytes(before[7808:7810]))
                u.mem_write(ds + 0x31B9, struct.pack("<H", 0x464A))
                record = (6 * 5 + 1) * 14
                u.mem_write(ds + 0x31C3, stats[record + 6 : record + 8])
            if entry == 0x162B0:

                def skip_draw(cpu, ip, size, target):
                    cpu.reg_write(x.UC_X86_REG_IP, target)

                for a, end in [(0x64D6, 0x64DB), (0x64E7, 0x64FF)]:
                    u.hook_add(UC_HOOK_CODE, skip_draw, end, 0x9600 + a, 0x9600 + a)
            u.emu_start(0x9600 + entry, 0x9600 + stop, count=1900000)
            if u.reg_read(x.UC_X86_REG_CS) * 16 + u.reg_read(x.UC_X86_REG_IP) != 0x9600 + stop:
                raise RuntimeError(f"{name} effect failed to return")
            fields = [
                ("caster", 0x464A, 7808, 2),
                ("ally", 0x4662, 7832, 2),
                ("enemy", 0x4C66 + 44 * 24, 10304, 2),
                ("boss", 0x4C66 + 56 * 24, 10592, 2),
                ("freeze", 0x3CDE + 44, 11529, 1),
            ]
            if name.startswith("shock-"):
                fields.extend((f"enemy-{i}", 0x4C66 + 24 * i, 9248 + 24 * i, 2) for i in range(45, 50))
            if name.startswith("bolt-"):
                fields.extend((f"enemy-{i}", 0x4C66 + 24 * i, 9248 + 24 * i, 2) for i in range(45, 55))
            if name.startswith("heal-group-"):
                fields.extend((f"ally-{i}", 0x464A + 24 * i, 7808 + 24 * i, 2) for i in range(2, 7))
            for label, off, slot, width in fields:
                original = int.from_bytes(u.mem_read(ds + off, width), "little")
                saved = int.from_bytes(after[slot : slot + width], "little")
                start = int.from_bytes(before[slot : slot + width], "little")
                rows.writerow((name, label, start, original, saved))
                if original != saved:
                    raise RuntimeError(f"{name} {label}: DOS {original}, native {saved}")
    return f"{len(effects)} DOS skill effect comparisons matched native saves"
