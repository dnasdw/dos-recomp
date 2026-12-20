"""Normal title, office and city inputs for the extended save survey."""

import struct
from dataclasses import dataclass
from datetime import date, timedelta


@dataclass(frozen=True)
class Case:
    name: str
    actions: list
    slot: int = 3
    week: int = 0
    cash: int | None = None
    schedule: tuple = ()
    fatigue: int | None = None


def prepare(run, case):
    """Edit only the copied slot and its ten-byte directory entry."""
    path = run / f"STARSA0{case.slot}.SSS"
    data = bytearray(path.read_bytes())
    assert len(data) == 10780
    if case.week:
        monday = date(1995, 1, 2) + timedelta(weeks=case.week - 1)
        stamp = struct.pack("<3H", monday.year - 1990, monday.month, monday.day)
        # Office calendar and weekly event calendar have separate records.
        data[0x184:0x18A] = data[0x24C:0x252] = stamp
        struct.pack_into("<H", data, 0x24A, case.week)
        directory = run / "STARSA00.SSS"
        index = bytearray(directory.read_bytes())
        offset = 7 + (case.slot - 1) * 10
        index[offset:offset + 6] = stamp
        directory.write_bytes(index)
    if case.cash is not None:
        high, low = divmod(case.cash, 30000)
        struct.pack_into("<h", data, 0x192, high)
        struct.pack_into("<h", data, 0x1BA, low)
    if case.fatigue is not None:
        # January has artist 2 in the first position. Records have 30 words.
        assert struct.unpack_from("<H", data, 0xA4) == (2,)
        struct.pack_into("<H", data, 0x430 + 28, case.fatigue)
    for day, activity in case.schedule:
        # Seven days per artist, Monday first.
        assert 0 <= day < 21
        struct.pack_into("<H", data, 0x25A + 2 * day, activity)
    path.write_bytes(data)


OFFICE = [(41800, 340, 125)]
CITY = OFFICE + [(44000, 520, 140)]
FINANCE = OFFICE + [(44000, 592, 157)]
SCHEDULE = OFFICE + [(44000, 383, 87)]
SECRETARY = OFFICE + [(45000, 200, 130)]


def advance(start, stop, x, y):
    return [(t, x, y) for t in range(start, stop, 2000)]


def rest(stop):
    return SECRETARY + [(47000, 108, 37)] + advance(51000, stop, 321, 148)


def weeks():
    # Place the save on the Monday before the weekly checks in STAROPEN.
    # The program increments the counter before comparing it to the event week.
    for slot, stop, weeks in (
        (1, 143000, (52,)),
        (1, 162000, (37, 39, 42, 44, 47)),
        (2, 204000, (23, 24, 26)),
        (3, 187000, (37, 47, 99)),
        (3, 256000, (39, 49)),
        (3, 189000, (102, 103)),
    ):
        for week in weeks:
            yield Case(f"slot{slot}-week{week}", rest(stop), slot, week)
    for slot in (1, 2):
        keys = [(t, 1) for t in range(90000, 330000, 5300)]
        yield Case(f"ending{slot}", rest(340000) + keys, slot, 104)

    # Continue slot one's week 37 through several office reports.
    dismiss = [(t, 1) for t in range(208000, 630000, 6400)]
    yield Case("extended-week37", rest(631000) + dismiss, 1, 37)

    # The January payroll costs 8,000. Check both sides of the zero balance.
    for cash in (7999, 8000, 8001):
        yield Case(f"payroll{cash}", rest(97000), 1, cash=cash)
    for value in (250, 299):
        yield Case(f"fatigue{value}", rest(103000), 1, fatigue=value)
    for job in (69, 70, 71, 72):
        yield Case(f"sunday{job}", rest(130000), 1, schedule=((6, job),))
    for slot in (2, 3):
        yield Case(f"weekend{slot}", rest(166000), slot, schedule=((6, 72), (13, 70), (20, 71)))
    for job in (41, 48):
        yield Case(f"weekday{job}", rest(114000), 1, schedule=tuple(enumerate([job] * 6)))
    for i, jobs in enumerate((
        [*range(35, 41), 63, *range(41, 47), 63, *range(47, 53), 63],
        [*range(52, 58), 63, *range(57, 63), 63, *([35] * 6), 63],
    )):
        yield Case(f"roster{i}", rest(138000), schedule=tuple(enumerate(jobs)))


def office():
    story = [(33000, 320, 289)] + advance(36000, 196000, 320, 270)
    yield Case("stage-name", story + [(198000, 562, 119), (204000, 433, 125)], 0)
    yield Case("original-name", story + [(198000, 445, 119), (205000, 325, 126)]
               + advance(212000, 308000, 325, 148), 0)
    yield Case("exit", [(33000, 315, 329)], 0)
    yield Case("charts", OFFICE + [(44000, 45, 94)])
    yield Case("rankings", OFFICE + [(44500, 88, 91), (47500, 175, 125)])
    yield Case("accounts", FINANCE + [(46000 + 2000*i, 504, 82 + 25*i) for i in range(5)])
    for row in (2, 4):
        yield Case(f"staff{row}", FINANCE + [
            (46000, 505, 182), (48000, 418, 100 + row*20), (51000, 320, 138), (54500, 315, 125),
        ])
    yield Case("research", FINANCE + [
        (46000, 505, 157), (48000, 243, 102), (51000, 433, 181),
        (53400, 269, 101), (56400, 116, 120), (59000, 532, 153),
    ])
    for row in (2, 3, 4, 5, 6, 7, 8):
        yield Case(f"secretary{row}", SECRETARY + [
            (47000, 106, 17 + row*20), (49300, 315, 137), (52200, 300, 123),
        ])
    yield Case("artist", OFFICE + [
        (44000, 253, 131), (46200, 285, 117), (49200, 253, 131, 2), (52100, 253, 131, 2),
    ])
    yield Case("escape", OFFICE + [(44000, 1), (44100, 129)] + advance(48000, 76000, 320, 132))
    yield Case("revise", SCHEDULE + [
        (46000, 540, 72), (48000, 587, 109), (50000, 146, 178), (52000, 181, 178),
        (55000, 588, 327), (59000, 200, 130), (61000, 105, 36),
    ] + advance(65000, 129000, 310, 162))
    yield Case("training", SCHEDULE + [
        (46000, 540, 72), (49000, 480, 103), (51500, 146, 178), (54000, 600, 328),
    ])
    yield Case("work", SCHEDULE + [
        (46000, 501, 72), (49000, 480, 103), (51500, 146, 178), (54000, 600, 328),
    ])


def city():
    yield Case("return", CITY + [(47500, 598, 168), (50700, 315, 134), (54000, 320, 148)])
    visit = [(51000, 164, 153), (53600, 304, 133), (56000, 164, 153)]
    for i, (x, y) in enumerate(((50, 145), (217, 108), (334, 105), (464, 162))):
        yield Case(f"visit{i}", CITY + [(47500, x, y)] + visit)
    for row in (0, 2):
        yield Case(f"conversation{row}", CITY + [(47500, 159, 98)] + visit + [
            (58100, 478, 235 + row*20), (61500, 310, 188), (65000, 310, 190),
        ])
    for row in range(4):
        yield Case(f"bank{row}", CITY + [(47500, 98, 126)] + visit + [
            (58500, 427, 110 + row*20), (60100, 505, 192), (61400, 505, 215),
            (64000, 502, 235), (67200, 320, 147), (69900, 425, 133),
        ])
    for name, x, y in (("record", 277, 147), ("tv", 481, 131), ("film", 554, 148)):
        yield Case(name, CITY + [
            (47500, x, y), (50700, 315, 134), (54000, 320, 148), (56700, 59, 140),
            (58400, 480, 288), (61000, 315, 133), (64000, 324, 145), (67000, 310, 117),
            (70000, 300, 120),
        ])
    yield Case("shares", CITY + [
        (47500, 100, 153), (50700, 315, 134), (54000, 320, 148), (56500, 500, 192),
        (58500, 500, 237), (61000, 325, 148), (64000, 501, 216), (65300, 500, 238),
        (68300, 324, 148), (69700, 498, 218), (71000, 547, 194), (72300, 499, 238),
    ])
