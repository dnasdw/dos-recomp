"""Keyboard and mouse replays for menus, formation and targeting."""

from dataclasses import dataclass, replace

from .saves import intermission, slot_directory
from .scenarios import Scene, controls, enter_formation, frames, items, spells
from .verify import click, load


@dataclass(frozen=True)
class Slot(Scene):
    number: int = 0
    label: bytes = b""

    def check(self, run):
        expected = bytearray(slot_directory(self.save))
        files = {"uj01.sav"}
        if self.number:
            offset = 15 * (self.number - 1)
            expected[offset : offset + len(self.label)] = self.label
            files.add(f"uj{self.number:02}.sav")
        if (run / "FILE.IND").read_bytes() != expected:
            raise AssertionError(f"{self.name}: wrong slot directory")
        saves = [path for path in run.iterdir() if path.name.lower().endswith(".sav")]
        if {p.name.lower() for p in saves} != files or any(p.read_bytes() != self.save for p in saves):
            raise AssertionError(f"{self.name}: unexpected save contents")


def actions(prefix, t, sequence):
    events = prefix
    for key in sequence:
        if isinstance(key, int):
            events += f"{t} k {key} 1\n{t + 33} k {key} 0\n"
        else:
            events += click(t, *key)
        events += frames(t + 120)
        t += 145
    return events, t - 3


def slots(base):
    # The pointer enters the third row. Each entry is 15 bytes but only
    # nine name characters fit. A tenth character replaces the ninth.
    menu, _ = controls(
        2270, (159, 102, 168), "esc", (158, 57, 188), (157, 73, 208), (157, 76, 218)
    )
    prefix = load(1) + menu
    for name, keys, number, label in (
        ("eight", (30,) * 8 + (28,), 3, b"aaaaaaaa"),
        ("nine", (30,) * 9 + (28,), 3, b"aaaaaaaaa"),
        ("ten", (30,) * 9 + (48, 28), 3, b"aaaaaaaab"),
        ("erase", (30,) * 9 + (14, 48, 28), 3, b"aaaaaaab"),
        ("cursor", (30, 48, 46, 75, 75, 32, 77, 14, 28), 3, b"ad"),
        ("extended", (30, 48, 46, 83, 71, 79, 81, 73, 28), 3, b"abc"),
        ("tab", (15, 28), 3, b"\t"),
        ("space", (30, 48, 46, 57), 3, b"abc"),
        ("cancel", (30, 48, 46, 1), 0, b""),
        ("previous", (72, 28, 1), 2, b"C01T01"),
        ("overwrite", (72, 72, 28, 75, 28), 0, b""),
        ("boundary", (80,) * 6 + (28,), 0, b""),
        ("top", (72,) * 4 + (1,), 0, b""),
        ("arrows", (72, 80, 75, 77, 71, 79, 73, 81, 1), 0, b""),
    ):
        events, end = actions(prefix, 3250, keys)
        yield Slot(f"slot-{name}", base, events, end, number=number, label=label)


def roster(base):
    prefix = load(1) + click(2270, 155, 59) + click(2358, 156, 73) + frames(2446)
    for name, keys in (
        ("arrows", (72, 80, 75, 77, 71, 79, 73, 81, 1)),
        ("scroll", (80,) * 5 + (72,) * 5 + (1,)),
        ("right", ((185, 30, 2), (185, 80, 2), 1)),
        ("bottom", ((18, 185), 1)),
    ):
        events, end = actions(prefix, 2550, keys)
        yield Scene(f"roster-{name}", base, events, end)
    for row, y in enumerate((65, 105, 154), 2):
        events, end = actions(prefix, 2550, ((18, y), (112, 82), 1))
        yield Scene(f"roster-row-{row}", base, events, end)


def targets(base):
    potion = next(s for s in items(base) if s.name == "item-203")
    magic = {s.name: s for s in spells(base) if s.name in ("spell-01", "spell-44")}
    return potion, magic["spell-01"], magic["spell-44"]


def shortcuts(base):
    for name, keys in (
        ("arrows", (72, 80, 75, 77, 28, 1)),
        ("space", (57, 28, 1)),
        ("page", (71, 79, 73, 81, 1)),
    ):
        events = enter_formation()
        t = 3890
        for key in keys:
            events += f"{t} k {key} 1\n{t + 48} k {key} 0\n" + frames(t + 118)
            t += 145
        yield Scene(f"formation-{name}", intermission(base), events, t, 2)

    # Hold the key from selection until just before the last frame.
    potion, spell, summon = targets(base)
    for scene, key in ((potion, 29), (potion, 57), (spell, 56), (summon, 57)):
        events = scene.events + f"2260 k {key} 1\n{scene.end - 68} k {key} 0\n"
        ordered = sorted(events.splitlines(keepends=True), key=lambda s: int(s.split()[0]))
        yield replace(scene, name=f"hold-{scene.name}-{key}", events="".join(ordered))


def directions(base):
    # Switch from mouse to keyboard just after selecting the item or spell.
    # Compare cardinal and diagonal movement, including the cursor limits.
    potion, spell, summon = targets(base)
    keys = (72, 80, 75, 77, 71, 81, 73, 79)
    for scene, modifier, reverse, duration in (
        (spell, 29, False, 295),
        (summon, 56, False, 295),
        (potion, 0, False, 295),
        (summon, 29, False, 295),
        (summon, 0, False, 295),
        (potion, 0, True, 295),
        (potion, 0, True, 520),
        (summon, 56, True, 295),
    ):
        events = "".join(
            line for line in scene.events.splitlines(keepends=True) if int(line.split()[0]) < 2260
        )
        if modifier:
            events += f"2260 k {modifier} 1\n"
        t = 2275
        for key in reversed(keys) if reverse else keys:
            events += f"{t} k {key} 1\n{t + duration} k {key} 0\n" + frames(t + duration + 20)
            t += duration + 52
        if modifier:
            events += f"{t} k {modifier} 0\n"
        events += f"{t + 50} k 1 1\n{t + 96} k 1 0\n" + frames(t + 180)
        prefix = "reverse" if reverse else "pan"
        name = f"{prefix}-{scene.name}-{modifier}-{duration}"
        yield replace(scene, name=name, events=events, end=t + 230)
