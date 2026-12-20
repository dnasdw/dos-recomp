"""Replay constructed saves through the game's own slot picker and commands."""

import hashlib
import os
import re
import shutil
import struct
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from common import replay as runs

from . import discoveries, navigation, scenarios
from .saves import HERO, ITEMS, armies, slot_directory
from .smoke import MENU, frame, prepare

# SHA-256 of the ordered scene names and per-scene frame digests. Keep
# small groups so a failure can be traced back using campaign.tsv.
EXPECTED = {
    "extended": "c745784c2c2717405aee422099b9be0d5216bd045b2bf2208e7dc2ac57a90936",
    "story": "0f42426c7f0dc9f7ab890e324cb2f058de28345e500038993e0abfe5c32aadde",
    "menus": "a5c14805e69d5ca6f6f6573f549e1595c3e55593fbd41afbfe74abe5fba24fa2",
    "deploy": "ec34c36fde4e9d35c7ee41914eb48407027e8a4cdb87497723e071a0e3515e12",
    "battle": "ffb69881581e34cef0593ac11c8176194aa48857ddf1e7c4a548758064666f8d",
    "spells": "0dc4ec889f1c8eb2ca30f865f775919b2d2a6b0186a02387c2aa3d12bfa03f9e",
    "routes": "18ea9db4b086bfada8667090b65041b8b470695758c490399946571a1511617f",
    "side": "208d624a43aa8c831e9d8a22903ea22053d480282cad7ede3670cd8440592b55",
    "items": "2527490609b42b5594091f4331102487b00f6db15b65cb347e677dd8410917d4",
    "advanced": "6f6f9d8e1b165676eed93db45ffb1698355f22d22fec7faffc75d646eaaf5f0b",
    "panels": "0f2ffa7a2b9237a1f0f50eb123d1a739e880adef2d0d97c06aa39019d226f40c",
    "round-2": "ddc24598ac78c46c347a4238143c054a5272a8d010ff25bc272332137d3c0985",
    "round-3": "cbadab38a33b48641979218d2ecd1ef062f10bb1c27d08412b7b16126d2c0004",
    "round-4": "3edb517e4dcebb1c05d7e50ccd0bf9da177d6df650ffb0d9899c9cfa96c06af3",
    "round-5": "f7940cfc7aaf4d45b32d4d0a5a4d43ba57b3328173da599685b569a198ae5d12",
    "round-6": "366d86419bcff287eb66752e2b1efc51ea0df1429d30a4d0bb110aa1098ccf44",
    "discoveries": "56dd097bab06edb05c52bd9a9f921cf85bb45c4515d9021e9b677e05a83a10d9",
    "alternatives": "41c5b467c1b042c59fae26027ce2df6bd8723a06ef8e64f6c2241310e64a5b2c",
    "outcomes": "cf4fa509527247398f4f5886c8c0f8b57c562bc74212fa5d28c9fa4a695aa755",
    "keyboard": "b0bb1c73684cb51e1da05a8503952c1cd02fdc291317917eaf0053e9a3557a9b",
    "second-turn": "737af5f17d627537aad3a878500bd8d6a7e0006bbe1f67357e65d7313f77fe49",
    "third-turn": "859a90dfee18e2768f0ab8c432d7216a8fc5901acaa03b83eec88481687781ad",
    "blessings": "7429aaf6d9554ca571ef5edee164b7e8cbc7c15e61ef5a1434afaa9780d15b49",
    "awards": "e741aad51b0d856c8c1790768550fb22cdf183646fb00729c6b73fb1b1473c71",
    "slots": "94593c464bd6a98d2f46bab9132153283c47205dd933c6914bda851886183cd3",
    "roster": "e87edea8890e12ed365aaa551590cf36b1d45fe2c88e64e2970ba7b62ad5993e",
    "shortcuts": "9a861248a57173d80b2f30f1025f605521a3eca23fb4f2248b060253bd546469",
    "directions": "a8ad8ba64c6b3dc8283b2ffb1b3915018a89103f98090560f231d1fd6272ed65",
    "revisit": "f83ccc8bdfe7d7ff526314b522022e4fb5f82128a02f9e68896a272beb2f6ceb",
}


def share_assets(src, dest):
    # Link immutable files only from an already isolated package. Never link
    # the player's files, writable configuration, scratch files or saves.
    if (
        Path(src).suffix.upper()
        in {".BIN", ".CEL", ".VMC", ".PAL", ".OGG", ".FLAC", ".DLL", ".EXE", ".SO"}
        or Path(src).parent.name == "CD"
    ):
        try:
            os.link(src, dest)
            return dest
        except OSError:
            pass
    return shutil.copyfile(src, dest)


def play(exe, assets, root, scene):
    run = root / scene.name
    shutil.copytree(assets, run, copy_function=share_assets)
    (run / "FILE.IND").write_bytes(slot_directory(scene.save))
    (run / "UJ01.SAV").write_bytes(scene.save)
    trace = runs.replay(exe, run, scene.events + f"{scene.end} q\n", timeout=540)
    match = re.search(
        rf"^{scene.end} q .* volume={scene.volume} stage=(\d+) turn=(\d+)$",
        trace,
        re.MULTILINE,
    )
    if not match or f"exit 0 tick {scene.end}" not in trace:
        raise AssertionError(f"{run}: replay did not finish\n{trace[-300:]}")
    stage, turn = map(int, match.groups())
    if stage != scene.stage or turn != scene.turn:
        raise AssertionError(f"{run}: unexpected stage/turn {stage}/{turn}")
    if isinstance(
        scene, (discoveries.Discovery, discoveries.Blessing, discoveries.Award, navigation.Slot)
    ):
        scene.check(run)
    if scene.name in ("outcome-15-0", "outcome-15-1"):
        # Both choices advance to turn two.
        # Check both the story flag and the enemy's status in slot ten.
        current = (run / "uj10.sav").read_bytes()
        allies, enemies = armies(current)
        spared = scene.name == "outcome-15-0"
        if (
            struct.unpack_from("<III", current, 20) != (0, 15, 2)
            or current[allies.stop + 4 + ITEMS + 23] != int(spared)
            or current[enemies[0] + 45] != (0x20 if spared else 0xA0)
        ):
            raise AssertionError(f"{run}: chapter 15 choice did not survive autosave")
    if scene.name.startswith("promotion-"):
        before = int(scene.name.split("-")[1])
        current = (run / "uj10.sav").read_bytes()
        if (
            struct.unpack_from("<H", current, HERO + 4)[0] != before + 1
            or current[HERO + 74] != 1
        ):
            raise AssertionError(f"{run}: promotion did not survive autosave")
    frame(run, 1090, MENU)
    digest = hashlib.sha256()
    ticks = re.findall(r"^(\d+) f$", scene.events, re.MULTILINE)
    for tick in ticks:
        digest.update((run / f"frame{tick}.bmp").read_bytes())
    return scene.name, stage, turn, len(ticks), digest.hexdigest()


def check(exe, game, work, base):
    assets = prepare(game, work)
    runs.stage_binary(exe, assets)
    root = runs.directory(work, "campaign-")
    stages = (assets / "STAGE.BIN").read_bytes()
    report = runs.coverage_dir
    reached = 0
    if report:
        for path in report.glob("play-*.bin"):
            reached |= int.from_bytes(path.read_bytes(), "little")

    def replay(scene):
        return play(exe, assets, root, scene)

    def deployed(chapter):
        # Use the actual autosave from the deployment, unchanged, with a
        # fresh index and process. A second synthetic save could mask bugs.
        save = (root / f"deploy-{chapter:02}" / "uj09.sav").read_bytes()
        if struct.unpack_from("<III", save, 20) != (0, chapter, 1):
            raise AssertionError(f"Invalid chapter {chapter} autosave")
        return save

    def reload(chapter):
        return scenarios.fight(deployed(chapter), chapter)

    def resume(chapter, turn):
        source = f"fight-{chapter:02}" if turn == 2 else f"round-{chapter}-{turn - 1}"
        save = (root / source / "uj10.sav").read_bytes()
        if struct.unpack_from("<III", save, 20) != (0, chapter, turn):
            raise AssertionError(f"Invalid turn save from {source}")
        return scenarios.follow_turn(save, chapter, turn)

    def rounds(turn):
        # Materialize this group after the preceding turns have written slot ten.
        yield resume(13, turn)
        if turn == 2:
            yield resume(24, turn)

    groups = {
        "story": scenarios.battles(base, stages),
        "menus": scenarios.menus(base),
        "deploy": (scenarios.deploy(base, c) for c in (2, *scenarios.CHAPTERS)),
        "battle": map(reload, scenarios.CHAPTERS),
        "spells": scenarios.spells(base),
        "routes": scenarios.routes(base, stages),
        "side": map(reload, scenarios.EXTRA_CHAPTERS),
        "items": scenarios.items(base),
        "advanced": scenarios.advanced(base),
        "panels": scenarios.panels(base),
        **{f"round-{t}": rounds(t) for t in range(2, 7)},
        "discoveries": discoveries.cases(base, deployed),
        "alternatives": discoveries.alternatives(base, deployed),
        "outcomes": scenarios.chapter_outcomes(deployed),
        "keyboard": scenarios.keyboard(base),
        "second-turn": (resume(c, 2) for c in (5, 8, 21, 22, 37, 41, 44, 46)),
        "third-turn": (resume(c, 3) for c in (5, 24, 37, 41, 44, 46)),
        "blessings": discoveries.blessings(base),
        "awards": discoveries.awards(deployed),
        "slots": navigation.slots(base),
        "roster": navigation.roster(base),
        "shortcuts": navigation.shortcuts(base),
        "directions": navigation.directions(base),
        "revisit": discoveries.revisit(root),
        "extended": (scenarios.extended(deployed(c), c) for c in (13, 21, 24, 46)),
    }
    count = 0
    with (
        (root / "campaign.tsv").open("w", encoding="ascii") as out,
        ThreadPoolExecutor(max_workers=min(10, os.cpu_count() or 1)) as pool,
    ):
        print("case\tstage\tturn\tframes\tsha256\tblocks\tnew", file=out)
        for group, scenes in groups.items():
            fingerprint = hashlib.sha256()
            for row in pool.map(replay, scenes):
                name, _, _, _, digest = row
                fingerprint.update(name.encode("ascii") + bytes.fromhex(digest))
                counts = ("", "")
                if report:
                    data = int.from_bytes(
                        (root / name / "blocks.bin").read_bytes(), "little"
                    )
                    counts = (data.bit_count(), (data & ~reached).bit_count())
                    reached |= data
                print(*row, *counts, sep="\t", file=out, flush=True)
                count += 1
            if fingerprint.hexdigest() != EXPECTED[group]:
                raise AssertionError(
                    f"SUPER {group} frame digest changed to {fingerprint.hexdigest()}. See {root / 'campaign.tsv'}"
                )
            print(f"Verified SUPER {group} ({count} campaign replays)", flush=True)
    if report:
        shutil.copyfile(root / "campaign.tsv", report / "campaign.tsv")
