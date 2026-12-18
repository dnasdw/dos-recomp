"""Check map discoveries, church blessings and chapter 29 promotions through saves."""

import struct
from dataclasses import dataclass

from .saves import HERO, ITEMS, UNIT, armies, intermission, stat
from .scenarios import Scene, auto_start, controls, frames, taps
from .verify import click, command, enter, select


@dataclass(frozen=True)
class Tile:
    chapter: int
    start_x: int
    x: int
    y: int
    # Index in the chapter's treasure list and item ID. Caves have neither.
    index: int
    item: int
    move: tuple
    target: tuple
    rest: tuple
    confirm_y: int = 150


HERB = Tile(1, 14, 13, 20, 3, 207, (136, 136), (128, 112), (176, 136))
SILVER = Tile(3, 25, 26, 34, 1, 3, (169, 136), (224, 112), (240, 136))
CHEST = Tile(3, 23, 24, 21, 3, 182, (136, 136), (192, 112), (192, 136))
CAVE = Tile(7, 15, 16, 14, 0, 0, (170, 112), (224, 88), (240, 104), 118)
TRAP = Tile(10, 25, 24, 25, 1, 23, (185, 136), (176, 120), (192, 136))
SWORD = Tile(25, 15, 14, 36, 4, 15, (136, 136), (128, 96), (176, 136))


def save_second(t):
    # Let each menu highlight the row under the pointer before accepting it.
    events = command(t)
    for hover, press, result, x, y in (
        (200, 320, 460, 159, 102),
        (460, 570, 680, 158, 63),
        (680, 790, 930, 155, 46),
    ):
        events += f"{t + hover} m {x} {y} 0\n"
        events += click(t + press, x, y) + frames(t + result)
    return events


@dataclass(frozen=True)
class Discovery(Scene):
    tile: Tile = HERB

    def check(self, run):
        if self.name == "sword-victory":
            # The victory screen takes the place of the command menu.
            return
        before = self.save
        after = (run / "UJ02.SAV").read_bytes()
        allies, _ = armies(before)
        if armies(after) != armies(before) or after[20:40] != before[20:40]:
            raise AssertionError(f"{self.name}: stage or army changed")
        tile = self.tile
        if struct.unpack_from("<ii", after, HERO + 29) != (tile.x, tile.y) or after[HERO + 39] != 2:
            raise AssertionError(f"{self.name}: move and rest did not finish")
        start = allies.stop + 4
        stock = bytearray(before[start : start + ITEMS])
        header = bytearray(before[40:61])
        if tile == CAVE:
            header[0] = 1
        elif self.name != "sword-companion":
            header[6 + tile.index - 1] = 0
            stock[tile.item - 1] = min(99, stock[tile.item - 1] + 1)
        if after[40:61] != header or after[start : start + ITEMS] != stock:
            raise AssertionError(f"{self.name}: wrong event flags or inventory")
        hp = struct.unpack_from("<H", before, HERO + 306)[0]
        if tile == TRAP:
            hp = max(1, hp // 2)
        if struct.unpack_from("<H", after, HERO + 306)[0] != hp:
            raise AssertionError(f"{self.name}: expected {hp} HP")


def discover(name, source, tile, *, hp=None, count=None):
    save = bytearray(source)
    allies, enemies = armies(save)
    if tile.item and save[46 + tile.index - 1] != tile.item:
        raise ValueError(f"{name}: unexpected chapter treasure list")
    if hp is not None:
        stat(save, HERO, 306, hp)
    if count is not None:
        save[allies.stop + 4 + tile.item - 1] = count
    if name == "cave-known":
        save[40] = 1
    if name == "sword-companion":
        # The first command goes to the first unit. Keep the original slot
        # numbers while swapping the two party members and their equipment.
        a, b = allies
        save[a:b], save[b : b + UNIT] = save[b : b + UNIT], save[a:b]
        stat(save, a, 0, 1)
        stat(save, b, 0, 2)
    if name == "sword-victory":
        for unit in enemies:
            save[unit + 45] |= 0x20
            stat(save, unit, 306, 0)
    struct.pack_into("<ii", save, HERO + 29, tile.start_x, tile.y)
    x, y = tile.target
    events = (
        enter(1)
        + click(2030, *tile.move)
        + f"2120 m {x} {y} 0\n"
        + frames(2160)
        + click(2160, x, y)
        + frames(2490)
        + click(2530, *tile.rest)
        + frames(2650)
        + click(2710, 192, tile.confirm_y)
        + frames(2850, 3200, 3600)
        + click(3700, 160, 141)
        + frames(4200)
    )
    if name == "sword-victory":
        events += taps(4300, 151, 153, 110, 7) + frames(5100, 5400)
        end = 5422
    elif tile == SWORD:
        events += taps(4300, 151, 153, 110, 5 if name == "sword-hero" else 7)
        events += frames(5100, 5400) + save_second(5500)
        end = 6460
    else:
        events += save_second(4300)
        end = 5260
    return Discovery(name, save, events, end, tile.chapter, tile=tile)


def cases(base, deployed):
    for count in (3, 98, 99):
        yield discover(f"herb-{count}", base, HERB, count=count)
    yield discover("silver-sword", deployed(3), SILVER)
    yield discover("chest", deployed(3), CHEST)
    for name in ("cave-discovery", "cave-known"):
        yield discover(name, deployed(7), CAVE)
    for hp in (1, 2, 3, 4, 45):
        yield discover(f"trap-{hp}", deployed(10), TRAP, hp=hp)
    for name in ("sword-hero", "sword-companion", "sword-victory"):
        yield discover(name, deployed(25), SWORD)


def revisit(directory):
    # Load an actual mid-turn save. The unit scan at 00403798 must skip
    # the hero who just rested and select the next available ally.
    save = (directory / "cave-discovery" / "uj02.sav").read_bytes()
    hero, partner = armies(save)[0]
    if (save[40], save[hero + 39], save[partner + 39]) != (1, 2, 0):
        raise AssertionError("Expected a discovered cave and one remaining action")
    yield Scene("reload-cave-discovery", save, enter(1) + frames(2275), 2320, CAVE.chapter)


def alternatives(base, deployed):
    # Revisit an empty chest, cancel the facing prompt, or click beyond the
    # entrance on an impassable tile. Check the resulting menu and cursor.
    for name, tile, target, rest, confirmation in (
        ("empty-chest", HERB, HERB.target, HERB.rest, (192, 150)),
        ("cancel-facing", CHEST, CHEST.target, CHEST.rest, (208, 150)),
        ("blocked-cave", CAVE, (240, 88), (240, 112), (256, 126)),
    ):
        save = bytearray(base if tile == HERB else deployed(tile.chapter))
        struct.pack_into("<ii", save, HERO + 29, tile.start_x, tile.y)
        if tile == HERB:
            save[46 + tile.index - 1] = 0
        x, y = target
        events = (
            enter(1)
            + click(2030, *tile.move)
            + f"2120 m {x} {y} 0\n"
            + frames(2160)
            + click(2160, x, y)
            + frames(2490)
            + click(2530, *rest)
            + frames(2650)
            + click(2710, *confirmation)
            + frames(2850, 3200, 3600)
        )
        if tile == HERB:
            events += click(3700, 160, 141) + frames(4200) + save_second(4300)
            end = 5260
        else:
            events += taps(3700, 160, 141, 100, 3) + frames(4200) + command(4300)
            events += click(4540, 159, 102) + click(4660, 158, 63)
            events += frames(4750) + click(4800, 155, 46) + frames(4950)
            end = 5000
        yield Scene(name, save, events, end, tile.chapter)

    # From the other side of the sword, attack the adjacent guard. The
    # commander's defeat brings up Mission Failure before the item is taken.
    save = bytearray(deployed(25))
    struct.pack_into("<ii", save, HERO + 29, 13, 36)
    events = (
        enter(1)
        + click(2030, 132, 136)
        + "2120 m 192 112 0\n"
        + frames(2160)
        + click(2160, 192, 112)
        + frames(2310, 2490)
        + click(2530, 176, 136)
        + frames(2650, 2960, 3300)
        + taps(3420, 160, 140, 85, 5)
        + frames(3930)
    )
    yield Scene("sword-defeat", save, events, 3952, 25)


@dataclass(frozen=True)
class Blessing(Scene):
    def check(self, run):
        # Compare the whole inventory and both weapons after deployment.
        before = self.save
        after = (run / "uj09.sav").read_bytes()
        allies, _ = armies(before)
        start = allies.stop + 4
        if armies(after)[0] != allies or struct.unpack_from("<III", after, 20) != (0, 3, 1):
            raise AssertionError(f"{self.name}: unexpected deployment")
        stock = bytearray(before[start : start + ITEMS])
        threshold = start + ITEMS + 35
        points = struct.unpack_from("<H", before, threshold)[0]
        if points >= 25:
            stock[121], stock[22] = stock[22], 0
        if (
            after[start : start + ITEMS] != stock
            or after[threshold : threshold + 2] != before[threshold : threshold + 2]
        ):
            raise AssertionError(f"{self.name}: inventory or church condition changed")
        for unit in allies:
            weapon = struct.unpack_from("<H", before, unit + 96)[0]
            expected = 122 if points >= 25 and weapon == 23 else weapon
            if struct.unpack_from("<H", after, unit + 96)[0] != expected:
                raise AssertionError(f"{self.name}: unexpected equipped weapon")


def blessings(base):
    # 00458364 checks the signed word at army + 10h before it looks for
    # item 23 in stock or on a party member. Save via chapter 3 deployment.
    start = select(1) + click(1630, 159, 130) + click(1755, 159, 149)
    events, _ = controls(
        2205, (39, 166, 260), (145, 76, 240), (220, 125, 288), (151, 101, 220), (148, 138, 300)
    )
    events = (
        start
        + events
        + click(3650, 39, 181)
        + frames(4110)
        + click(4200, 87, 149)
        + taps(4565, 150, 147, 42, 42)
        + frames(6329)
        + click(6329, 265, 18)
        + frames(6449)
        + taps(6449, 150, 155, 35, 64)
        + frames(8689, 8939)
    )
    for kind in ("none", "stock", "many", "worn", "partner", "both"):
        for points in (24, 25):
            save = intermission(base, 3)
            allies, _ = armies(save)
            stock = allies.stop + 4
            stat(save, stock + ITEMS, 35, points)
            if kind in ("stock", "both", "many"):
                save[stock + 22] = 3 if kind == "many" else 1
            if kind in ("worn", "both", "partner"):
                stat(save, allies[1 if kind == "partner" else 0], 96, 23)
            yield Blessing(f"bless-{kind}-{points}", save, events, 8961, 3)


@dataclass(frozen=True)
class Award(Scene):
    expected: tuple = ()

    def check(self, run):
        # Check the automatic and manual saves independently.
        for filename in ("uj10.sav", "uj02.sav"):
            data = (run / filename).read_bytes()
            if struct.unpack_from("<III", data, 20) != (0, 29, self.turn):
                raise AssertionError(f"{self.name}: wrong turn in {filename}")
            stats = {
                struct.unpack_from("<H", data, u + 2)[0]: tuple(
                    struct.unpack_from("<H", data, u + offset)[0] for offset in (4, 74, 288, 306)
                )
                for u in armies(data)[0]
            }
            partner = (6, 10, 300, 302) if self.turn == 8 else None
            if stats[2] != self.expected or stats.get(16) != partner:
                raise AssertionError(f"{self.name}: wrong class, level, XP or HP in {filename}")


def awards(deployed):
    # 0044F4CF checks for chapter 29 and turn eight during the transition.
    # 0040E391 awards experience to members 2 and 16 independently.
    for turn, role, column, expected in (
        (6, 1, 0, (1, 6, 0, 45)),
        (7, 1, 0, (4, 7, 50, 176)),
        (7, 1, 1, (9, 9, 30, 167)),
        (7, 2, 0, (41, 1, 150, 267)),
        (7, 3, 0, (5, 6, 0, 163)),
        (7, 4, 0, (6, 1, 150, 133)),
        (8, 1, 0, (1, 6, 0, 45)),
    ):
        save = bytearray(deployed(29))
        struct.pack_into("<I", save, 28, turn)
        allies, enemies = armies(save)
        stat(save, allies[1], 4, role)
        for unit in enemies[4:]:
            save[unit + 45] |= 0x20
            stat(save, unit, 306, 0)
        events = auto_start() + taps(3871, 155, 162, 47, 108) + frames(8951)
        t = 9020
        if turn == 7:
            for step in range(3):
                x = 71 + (52 * column if step else 0)
                events += taps(t, x, 80, 110, 2) + frames(t + 230)
                events += click(t + 350, 274, 125) + frames(t + 480)
                if role == 2 and step == 2:
                    events += taps(t + 580, 154, 152, 95, 6)
                    t += 1150
                    break
                events += taps(t + 580, 154, 152, 95, 9) + frames(t + 1450)
                t += 1550
        events += frames(t)
        t += 100 if role == 2 else 130
        if column:
            events += taps(t, 155, 152, 100, 3) + frames(t + 310)
            t += 450
        events += save_second(t)
        name = f"award-{turn}-{role}-{column}"
        yield Award(name, save, events, t + 960, 29, turn + 1, expected=expected)
