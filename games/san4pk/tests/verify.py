"""Compare original DOS routines with native blocks, then play from isolated data."""

import os
import struct
import subprocess

from analyze import load_mz, load_mz_overlays
from unicorn import UC_ARCH_X86, UC_ERR_EXCEPTION, UC_MODE_16, Uc, UcError
from unicorn.x86_const import (
    UC_X86_REG_AX,
    UC_X86_REG_BX,
    UC_X86_REG_CS,
    UC_X86_REG_CX,
    UC_X86_REG_DI,
    UC_X86_REG_DS,
    UC_X86_REG_DX,
    UC_X86_REG_ES,
    UC_X86_REG_IP,
    UC_X86_REG_SI,
    UC_X86_REG_SP,
    UC_X86_REG_SS,
)

from common.dos import checked_file

from ..generate import BASE, HASHES, OVERLAY
from . import orders, routes, scenarios, smoke


def machine(cs, data):
    u = Uc(UC_ARCH_X86, UC_MODE_16)
    u.mem_map(0, 0x100000)
    u.mem_write(cs * 16, data)
    u.reg_write(UC_X86_REG_CS, cs)
    u.reg_write(UC_X86_REG_SS, 0x5186)
    u.reg_write(UC_X86_REG_SP, 0xF000)
    return u


def compare_main(game, results):
    raw = checked_file(game, "MAIN.EXE", HASHES)
    resident, _, _, manager, _ = load_mz(raw, BASE[4])
    parts = [part for part, _ in load_mz_overlays(raw, BASE[4])]
    assert len(parts) == 10
    segments = [OVERLAY]
    for part in parts[:-1]:
        segments.append(segments[-1] + (len(part) + 15) // 16)

    # Run the original INT 3Fh resolver from the instruction following
    # each INT. It returns the overlay number in CX and the IP in DX.
    u = machine(BASE[4], resident)
    u.reg_write(UC_X86_REG_CS, manager)
    for i in range(1, 508):
        u.reg_write(UC_X86_REG_ES, 0x1A0B)
        u.reg_write(UC_X86_REG_BX, i * 6 + 2)
        u.emu_start(manager * 16 + 0x7CA, manager * 16 + 0x7E8, count=16)
        number = u.reg_read(UC_X86_REG_CX)
        offset = u.reg_read(UC_X86_REG_DX)
        assert 1 <= number <= 10 and offset < len(parts[number - 1])
        assert next(results) == (segments[number - 1], offset), i

    # Stop just before the first far call following the calendar update.
    u = machine(0x7000, parts[1])
    u.reg_write(UC_X86_REG_DS, 0x5186)
    for month in range(1, 13):
        u.mem_write(0x51E26, struct.pack("<HBB", 189, month, 0xFF))
        u.emu_start(0x70000, 0x70025, count=32)
        assert u.reg_read(UC_X86_REG_IP) == 0x25
        assert next(results) == struct.unpack("<HBB", u.mem_read(0x51E26, 4)), month
    print("Matched 507 overlay entries and twelve month transitions against DOS MAIN")


def compare_unification(game, rules, data):
    """Compare the original 43-city scan at 1BDE:C65E with compiled MAIN."""
    resident, *_ = load_mz(checked_file(game, "MAIN.EXE", HASHES), BASE[4])
    cities = scenarios.CITIES
    liu = scenarios.unified(data, scenarios.LIU)
    cases = [(data, 0), (liu, 1), (scenarios.unified(data, scenarios.DONG), 1)]
    # Change only the last city, so the checks exercise the whole loop.
    for field, value in ((23, scenarios.DONG), (23, 0xFF), (84, 1), (84, 2)):
        mixed = liu.copy()
        mixed[cities[-1] + field] = value
        cases.append((mixed, 0))
    inputs = []
    expected = []
    for save, result in cases:
        u = machine(BASE[4], resident)
        u.reg_write(UC_X86_REG_CS, 0x1BDE)
        u.reg_write(UC_X86_REG_DS, 0x5186)
        u.mem_write(0x47200, bytes(save[cities.start : cities.stop]))
        u.mem_write(0x51860 + 0xF000, struct.pack("<HH", 0xFFFF, 0x1BDE))
        u.emu_start(0x1BDE0 + 0xC65E, 0x1BDE0 + 0xFFFF, count=20000)
        assert u.reg_read(UC_X86_REG_IP) == 0xFFFF and u.reg_read(UC_X86_REG_SP) == 0xF004
        expected.append(u.reg_read(UC_X86_REG_AX))
        assert expected[-1] == result
        for city in cities:
            flags, = struct.unpack_from("<H", save, city + 83)
            inputs.append(f"{save[city + 23]} {flags}\n")
    output = subprocess.check_output([rules, "--unification"], input="".join(inputs), text=True)
    assert list(map(int, output.split())) == expected
    print(f"Matched {len(cases)} unification checks against DOS MAIN")


def compare_brush(game, results, rows):
    data, _, _, cs, _ = load_mz(checked_file(game, "GRP600C.EXE", HASHES), BASE[2])
    for y in rows:
        u = machine(cs, data)
        u.mem_write(cs * 16 + 0xA6, b"\x02")
        u.reg_write(UC_X86_REG_AX, 8)
        u.reg_write(UC_X86_REG_BX, y)
        u.reg_write(UC_X86_REG_CX, 23)
        u.reg_write(UC_X86_REG_DX, y)
        expected = (y % 2, 0xAB + 4 * (y % 2), y * 100 + 1)
        try:
            u.emu_start(cs * 16 + 0x383F, cs * 16 + 0x379C, count=128)
        except UcError as exc:
            assert exc.errno == UC_ERR_EXCEPTION and y >= 512
            assert u.reg_read(UC_X86_REG_IP) == 0x387B
        else:
            assert y < 512 and u.reg_read(UC_X86_REG_IP) == 0x379C
            registers = (UC_X86_REG_BX, UC_X86_REG_SI, UC_X86_REG_DI)
            assert tuple(u.reg_read(r) for r in registers) == expected
        assert next(results) == expected, y
    print("Verified brush selection and the DOS divide overflow at rows 512 and above")


def check(exe, game, work):
    rows = [0, 1, 510, 511, 512, 513, 528, 599]
    rules = exe.with_name("san4pk_rules" + exe.suffix)
    output = subprocess.check_output(
        [rules],
        input="".join(f"{y}\n" for y in rows),
        text=True,
    )
    results = (tuple(map(int, line.split())) for line in output.splitlines())
    compare_main(game, results)
    compare_brush(game, results, rows)
    assert next(results, None) is None

    run = smoke.prepare(game, work)
    save = [(31000, 756, 68), (32000, 647, 123), (33000, 396, 232), (34000, 425, 318)]
    trace = smoke.play(
        exe, run, smoke.NEW + save,
        {**smoke.START, 35500: "4a41178b4999b538c117cf2ed3b9d5dde3935e12db5331d7c12bccb9248da2a5"},
    )
    assert "rb+ SAVEDAT.S4" in trace
    data = (run / "SAVEDAT.S4").read_bytes()
    assert len(data) == 456750 and data[:4] == struct.pack("<HBB", 189, 12, 1)
    assert not any(data[45675:])

    compare_unification(game, rules, data)
    load = scenarios.LOAD
    # Compare adjacent month labels from the same slot. The date appears
    # both in its menu header and in the campaign body 16 bytes later.
    november = bytearray(data)
    assert november[2] == november[18] == 12
    november[2] = november[18] = 11
    (run / "SAVEDAT.S4").write_bytes(november)
    smoke.play(
        exe, run, load,
        {20500: "23b521b09f4f9a6cc6f5d3404508a045af6b6cd784316324b729a5e31bd24773"},
    )
    (run / "SAVEDAT.S4").write_bytes(data)
    trace = smoke.play(
        exe, run, load + scenarios.END_TURN,
        {
            20500: "abaa3da67bbe5da81c91b27730d5f07d4616650aed1f79bebbee9ff3f2ea68cf",
            28000: "5f13c207e58240a195b2cd35f26f78530f0e367ad0bce92dd33d44602e0f2471",
        },
    )
    assert "rb SAVEDAT.S4" in trace and (run / "SAVEDAT.S4").read_bytes() == data
    shutdown = [
        (21000, 756, 68), (22000, 727, 126), (23000, 590, 172),
        (24800, 399, 300), (30000, 400, 300),
    ]
    trace = smoke.play(
        exe, run, load + shutdown,
        {23800: "ba8105c14948f48052edb20313eca9aa76d8f7121697cc80889ba8ff31bc9174"},
        shutdown=True,
    )
    assert "exit 0 " in trace and "vector 18=f000:0018" in trace and "vector 08=f000:0008" in trace
    print("Verified save, reload, January 190 and return to DOS")

    duel = [
        (13000, 408, 231), (15500, 405, 316), (17300, 60, 135),
        (18200, 206, 66), (20200, 410, 355),
    ]
    smoke.play(
        exe, run, duel,
        {
            34000: "d22a925920291401f41c3bb0279ba20967eeb994dc5bd8bbfa9747243b273d66",
            77000: "296b9b3eeef254aa7cf87841795c58b9ebb095bf9ea3c86d177c1d98b818054d",
        },
    )
    print("Verified a single duel and return to the duel menu")
    seed = int(os.environ.get("SAN4PK_SEED", "0x53414E34"), 0)
    root = scenarios.check(exe, game, work, data, seed=seed)
    army = scenarios.expedition(data)
    orders.check(exe, game, root, army)
    routes.check(exe, game, root, data, army)
