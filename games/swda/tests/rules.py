"""Run identical saved state and register inputs through DOS and generated blocks."""

import csv
import hashlib
import subprocess
from dataclasses import dataclass
from struct import pack, pack_into, unpack_from

from unicorn import UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_16, Uc
from unicorn import x86_const as x

from common.dos import checked_file, word

from ..generate import images
from .fixtures import RESOURCES


@dataclass
class Probe:
    name: str
    module: int
    entry: int
    stops: tuple = (0xFFFF, 0xFFFF)
    ax: int = 0
    cx: int = 0
    dx: int = 0
    si: int = 0
    words: tuple = ()
    buffer: bytes = b""


def probes(seed):
    # The resident service indexes a near call table, then returns via IRET.
    # Stop command 2 at the non-XMS disk read, before it calls DOS.
    yield Probe("int61-archive", 0, 0x434, (0x342, 0xFFFF), ax=2, si=7)
    for command in (6, 7):
        yield Probe(f"int61-{command}", 0, 0x434, ax=command, dx=0xABCD, si=0x4321)

    # RPG patches seven immediate operands in its own renderer. Stop on entry to
    # the VGA blit or after the near return, including the invisible-tile path.
    for dx, dy, tile in [
        (-1, 0, 1),
        (0, -1, 1),
        (0, 0, 1),
        (39, 24, 1),
        (40, 24, 1),
        (39, 25, 1),
        (12, 8, 0x2001),
    ]:
        yield Probe(
            f"clip-{dx}-{dy}-{tile}",
            2,
            0x7A2,
            (0x82D, 0xFFFF),
            words=((0x50F, 81), (0x511, 95), (0x515, 1), (0x2B47, 0x6000), (0x6E87, 0x4000)),
            buffer=pack("<3H", 81 + dx, 95 + dy, tile),
        )

    # Script flags are addressed high bit first across 16-bit words.
    for bit in (0, 7, 8, 15, 16, 31, 32):
        for value in (0, 1):
            yield Probe(
                f"flag-{bit}-{value}",
                2,
                0x5AB9,
                si=0x4CD9,
                words=(
                    (0x596 + 2 * (bit // 16), 0 if value else 0xFFFF),
                    (0x4CD9, bit),
                    (0x4CDB, value),
                ),
            )
    for amount in (49, 50, 51):
        yield Probe(
            f"price-{amount}",
            2,
            0x5C35,
            (0x5A0F, 0xFFFF),
            si=0x4CD9,
            words=((0x11B, amount), (0x4CD9, 50), (0x4CDB, 0x36)),
        )
    for hp, delta in [(82, 1), (83, 1), (1, 0xFFFF)]:
        yield Probe(
            f"heal-{hp}-{delta}",
            2,
            0x5AE2,
            si=0x4CD9,
            words=((0x14A, hp), (0x4CD9, 0x2D), (0x4CDB, delta)),
        )

    # Compare random gates before the nonlocal exit to the launcher.
    for steps, rolls, index in [(38, 3, 0x1000), (39, 2, 0x1000), (39, 3, 0x1000), (39, 3, 0x100C)]:
        yield Probe(
            f"encounter-{steps}-{rolls}-{index}",
            2,
            0x2367,
            (0x2412, 0xFFFF),
            words=((0x6F6, 1), (0x3311, steps | rolls << 8), (0x590, index)),
        )

    # RPG discards the entire call chain by restoring SS:SP before these jumps.
    for entry, stop in [(0x2461, 0x1C9), (0x4F29, 0x1C6)]:
        yield Probe(
            f"stack-{entry:04x}",
            2,
            entry,
            (stop, stop),
            words=((0x6E30, 0x7210), (0x6E32, 0x4100), (0x3311, 0x030A)),
        )

    # FIG imports the exact 681h-byte party payload after the launcher signal.
    for selector in (0, 3, 0x4003, 0x8003, 0xC003):
        payload = bytearray(b"IF" + seed)
        pack_into("<H", payload, 2 + 0x594, selector)
        yield Probe(f"fig-import-{selector}", 3, 0x365A, buffer=bytes(payload))
    for index in (0x1000, 0x1FFC, 0x1FFE, 0x1FFF):
        yield Probe(f"fig-rng-{index}", 3, 0x2CC6, cx=10, words=((0x590, index),))
    # Stop at the sound or number-drawing routine after the lethal decision.
    for mode in (1, 2):
        for hp in (mode * 10 - 1, mode * 10, mode * 10 + 1):
            yield Probe(
                f"fig-hit-{mode}-{hp}",
                3,
                0x263F,
                (0x5097, 0x2C4C),
                dx=10,
                si=0x11D,
                words=((0x2368, mode), (0x14A, hp)),
            )


def ending_probes(game, rpg):
    # Dispatch the actual command tails from CHNA16, including the unaligned
    # exit command after the coda. SI is relative to the active event buffer.
    chapter = checked_file(game, "CHNA16.EXE", RESOURCES)[512:]
    table = tuple((i, word(rpg, 0xF290 + i)) for i in range(0x6449, 0x6449 + 2 * 82, 2))
    for name, event, pos, size, stop in [
        ("final-battle", 0x06, 0x06EC, 3, 0x2412),
        ("aftermath", 0x0A, 0x0A84, 6, 0x5A0F),
        ("epilogue", 0xD0, 0x1162, 6, 0x5A0F),
        ("coda-exit", 0xDA, 0x2263, 1, 0x01C6),
    ]:
        si = 0x4CD9 + pos - word(chapter, event)
        command = tuple((si + i, word(chapter, pos + i)) for i in range(0, 2 * size, 2))
        yield Probe(
            name,
            2,
            0x59FC,
            (stop, stop),
            si=si,
            words=table + command + ((0x6E30, 0x7210), (0x6E32, 0x4100)),
        )


REGS = ["IP", "AX", "BX", "CX", "DX", "SI", "DI", "BP", "SP", "DS", "ES", "SS"]


def dos(probe, base, image, data, buffer):
    cpu = Uc(UC_ARCH_X86, UC_MODE_16)
    cpu.mem_map(0, 0x100000)
    cpu.mem_write(base * 16, image)
    cpu.mem_write(0x30000, data)
    cpu.mem_write(0x60000, buffer)
    cpu.mem_write(0x57FFA, pack("<3H", 0xFFFF, base, 0x202))
    for reg, value in {
        "CS": base,
        "DS": 0x3000,
        "ES": 0x6000,
        "SS": 0x5000,
        "SP": 0x7FFA,
        "AX": probe.ax,
        "CX": probe.cx,
        "DX": probe.dx,
        "SI": probe.si,
    }.items():
        cpu.reg_write(getattr(x, "UC_X86_REG_" + reg), value)
    stop, alternate = probe.stops
    if alternate != stop:
        at = base * 16 + alternate
        cpu.hook_add(UC_HOOK_CODE, lambda u, *_: u.emu_stop(), begin=at, end=at)
    cpu.emu_start(base * 16 + probe.entry, base * 16 + stop, count=50000)
    regs = [cpu.reg_read(getattr(x, "UC_X86_REG_" + name)) for name in REGS]
    if regs[0] not in probe.stops or cpu.reg_read(x.UC_X86_REG_CS) != base:
        raise RuntimeError(f"{probe.name}: DOS stalled at {regs[0]:04x}")
    return pack("<12H", *regs) + cpu.mem_read(0x30000, 0x8000) + cpu.mem_read(base * 16, 0x10000)


def check(driver, game, out, seed):
    modules = list(images(game))
    inputs, results = out / "rules.in", out / "rules.out"
    cases = [*probes(seed), *ending_probes(game, modules[2][2])]
    expected = []
    with inputs.open("wb") as f:
        for p in cases:
            _, base, image, _, _ = modules[p.module]
            data = bytearray(seed.ljust(0x8000, b"\0"))
            if p.entry == 0x365A:
                # Make an omitted or short REP MOVSB visible even for zero bytes.
                data[: len(seed)] = bytes(v ^ 0xFF for v in seed)
            for off, value in p.words:
                pack_into("<H", data, off, value)
            buf = p.buffer.ljust(0x683, b"\0")
            f.write(pack("<8H", p.module, p.entry, *p.stops, p.ax, p.cx, p.dx, p.si))
            f.write(data)
            f.write(buf)
            expected.append(dos(p, base, image, bytes(data), buf))
    subprocess.run([driver, inputs, results], cwd=out, timeout=30, check=True)
    with results.open("rb") as f, (out / "rules.csv").open("w", newline="") as report:
        writer = csv.writer(report)
        writer.writerow(
            ["case", "module", "entry", "stop", "AX", "DX", "SP", "DOS SHA256", "native SHA256"]
        )
        for p, want in zip(cases, expected):
            got = f.read(len(want))
            hashes = [hashlib.sha256(data).hexdigest() for data in (want, got)]
            regs = unpack_from("<12H", want)
            writer.writerow(
                [p.name, p.module, hex(p.entry), *(hex(regs[i]) for i in (0, 1, 4, 8)), *hashes]
            )
            if got != want:
                off = next((i for i, (a, b) in enumerate(zip(got, want)) if a != b), len(got))
                if off < 24:
                    where = REGS[off // 2]
                elif off < 0x8018:
                    where = f"DS:{off - 24:04x}"
                else:
                    where = f"CS:{off - 0x8018:04x}"
                raise RuntimeError(f"{p.name}: native and DOS differ at {where}")
        if f.read(1):
            raise RuntimeError("Unexpected native probe result")
    return f"{len(cases)} DOS/native comparisons matched"
