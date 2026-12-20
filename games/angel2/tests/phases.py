"""Replay the first enemy phase from checkpoints written by the game."""

from .orders import press

# Stage won -> expected turn after resting, units, frame after the save attempt.
# Two defeats return to PLAY.COM. The stage 20 spell is still running at the
# checkpoint, so its frame only covers the attack up to that point.
PHASES = {
    0: (2, 12, "e62b5bd16dc15da791628b8a7a0f6f0fc788db12cdf6c059d9e02abe1630cf42"),
    1: (2, 14, "9242f7e40093083464d8ef0e9024a7a7de83fd802f424c7d06d7338a2d0e5a25"),
    2: (2, 25, "154f631c3ba84d031d142afbce33dac33de2913d706f8dc8a5048304244c0973"),
    3: (7, 6, "e9c45bf7e536edec23878cbbc4a8370885bd0e127b8e51732e1b4d19465e66ab"),
    4: (2, 15, "9921995a22e874949e407c58692ba8e7afe1ef18c01b8ddd42d34580a8c0b2ba"),
    5: (2, 10, "41318d342b27e8bc4effa8e04e26848d168f7b2510f74a7bccf7fd3a1578ae17"),
    6: (2, 13, "3554cb605458aaa6c020f1c62d6381d64db2aaf1a3ccc711f16d56b4d59ba009"),
    7: (2, 19, "19faa1674c95c2239e56bd78387170781d18c858147faa81bb86bf8f54cfad21"),
    8: (2, 16, "c5141bf2841573576a5a2253c064678f38b44710d8cf2de50893efe2b325ad3a"),
    9: (3, 11, "df5578c49a0fbaaae32638db77788e25b59f0fb582c924a82c5b7d2e73f60829"),
    10: (2, 6, "0acb8d4f73cd50bb420552f938456f8e95d35e416fc080d7c46e9775ec70b83a"),
    11: (2, 6, "aa7594e2b3ba79cbca8e8046e7de498d3b8c48c36c8c40d98b1f45b8eacf652f"),
    12: (2, 10, "8522a5be46863de5de32fe86526fab8507b4f4bfb378b07f50a45b4b9dd0b885"),
    13: (2, 8, "3c8d483d10c69703500eab744b5bf2f798cab97d97e42e453e26898bdfb3d22b"),
    14: (2, 11, "f2bec573f2465541219a0ec409d9e0a6b778db68c17fbbd62e6d792788a7a81f"),
    15: (2, 14, "eca245b1e6d3ac40e3f8eb61bcaf63adedae65e9358cb6742ce4d086236a90c4"),
    16: (2, 13, "39ce035b77e178ec187685594eff0955cf759bcbe592d7cfc14c00ad87d22100"),
    17: (None, 0, "e04cc754ad0f4e82c416eb578f314515a7d2079a76d15c020e9c5977a8dc5c59"),
    18: (2, 22, "5af06cf2b27d7aeac7a4190d0d21ad2bb9a14b4189db63d5ea24c286fa07d71f"),
    19: (None, 0, "15a5c998871ae5dd9326e1d61f43051c17e8c5ac975992035ebcf6831da4eed3"),
    20: (2, 7, "51dda0d395b2a9950c6212d6744281b49a147fde450d36f5582384efb11f65bb"),
    22: (2, 22, "0cdf0a353c923e136c0b44e7bc2d9ed270f649cfedf1c43c82555feb51ff690c"),
    23: (2, 23, "e41e13f3496877d3100bee9af46b15e54c4367147d6da797973489e588c0b7f6"),
    24: (2, 12, "82171ca9f2d5a37f1c17cadf70aea4f82e965b54755006b1763bfa4ed4c11ab1"),
    25: (2, 12, "82171ca9f2d5a37f1c17cadf70aea4f82e965b54755006b1763bfa4ed4c11ab1"),
    26: (5, 16, "3738288b18486f6334f72ef093c7539a8c7af245b848675198848d11bfb65aad"),
    27: (2, 18, "d2dcbaede5564e5434aaa1a9bace257ad0a9f47e56d29d13ff13d3f043974198"),
    28: (2, 16, "9f2e3a8f576055e8781e4134bc5d83da0b5bb9962997a2c1e73c7fa2db1bf614"),
    29: (2, 4, "d67eaed12a3ccfe825153d9c6cf02ed9d1d5622be90c02effe9412a2c3ea4b22"),
    30: (None, 0, "cba71e74ff8f5744302e3ce9760ada45632b1f47566905a1624df57cdb07a4dc"),
    31: (2, 19, "f11e415783bc6d5dc2136faa4405cf722478059e5b018205ae13953ae36f4c53"),
    32: (2, 30, "c3d1018e5129caa7e012d4f029ba16064a1495b79603057b227b84e2032f4e63"),
    33: (2, 20, "edf7e6f8f58b9afd2b4b58af05e98f5c3a276a1963df99bee2b178396bb44dff"),
    34: (2, 19, "55c083573d5bb9e837d6e53c6f7a0a2ba0f57b54485b98ff0a6c5794b57dfe5b"),
    35: (3, 31, "82b8fccc4c839c10bb0806f880095269297d344e28b0b4fbe611c89991347bab"),
}


REST = {
    ("rest-26", 214000): "510a71eae16c65466936217eeedb0180bab67d005a28399e7efebc0986844547",
    ("rest-26", 402000): "6905896e171a8461a601dcba93188663a90616529008622f2bb0584a0904965c",
    ("rest-26", 652000): "c16c51605dbe35da6ea0ffe19a62050867513405111c6854baa10130d5d6f073",
    ("rest-32", 214000): "7255dd4f22fa33da62752c039bdef71faf086d0923a602a2400b57a341f50d6b",
    ("rest-32", 402000): "1269401e73fc8092972ea3e4cc2086f10afa9ec9824f52f4f618637cd9598286",
    ("rest-32", 652000): "1269401e73fc8092972ea3e4cc2086f10afa9ec9824f52f4f618637cd9598286",
}


def rest(r):
    # Hold F1 once per round, allowing time for enemy movement and spells.
    for t in range(27400, 640000, 63000):
        press(r, t, 59, 880)
    r.play([214000, 402000, 652000], expected=REST)


def advance(r, previous, stage, checkpoint):
    # Each F1 rests the whole party. Allow the enemy to act before saving.
    turn, _, digest = PHASES[previous]
    # On stage 27 one of the five key presses falls during the enemy phase.
    rounds = 5 if previous == 26 else (turn or 2) - 1
    for i in range(rounds):
        press(r, 27400 + 63000 * i, 59, 880)
    save_at = 29000 + 63000 * rounds
    if previous == 26:
        save_at = 410000
    elif previous in (7, 34):
        save_at = 153000
    elif previous in (2, 28):
        for i in range(12):
            r.click(51000 + 13000 * i, 207, 166)
        save_at = 235000
    elif previous == 31:
        # A promotion can interrupt combat. Pick the first class, then
        # close the information panel before opening the save menu.
        for t in range(94000, 205000, 25000):
            r.click(t, 207, 158)
        for i in range(6):
            r.click(213000 + i * 1500, 200, 162, 2)
        save_at = 236000
    r.save_slot(save_at)
    frame = save_at + 6500
    modules = (21,) if previous in (17, 30) else ()
    return r.play([frame], modules, saved=(stage, turn) if turn else None, slot=checkpoint,
                  expected={(r.run.name, frame): digest})


# Stage won, starting turn, reserved spawn tile, final unit count and frame.
# These variants start on the new map with all allies marked as having acted.
BOUNDARIES = (
    (3, 19, None, 4, "c85f42b0d14fc00b79c3ea171452424d52390763f0b64924b28ffee49c457463"),
    (3, 20, None, 4, "c260b5b6d47fd045307e05a0223954fc2ca5f6e1d79d1d29a8ca4875a9ce2042"),
    (16, 5, None, 13, "e6e69512e80cf2b53d2028de38aad76c4fe9c8e66d0152a2116eff6375eabc02"),
    (26, 4, None, 16, "cbfd4728d98256aac0a0f0f9b7be3ce8138263222458eb31c0ffdfb97c798841"),
    (26, 5, None, 17, "8b20d3f2e74bd0cb683e14bb2fac4f29c8cb78a1e195afbd7925b95ae11d00fe"),
    (9, 1, 2432, 11, "ab4797d67719593f377c67cc6ab463104b8263c7444748313af9219e9796ae24"),
    (26, 5, 2083, 17, "ad97fffa7be631ee38d72ee8676637bb3462269b3e7f6916134110f8337f51cc"),
)


def mark_acted(r):
    for i in range(2500):
        if r.save.body[2508 + i] == 1:
            r.save.body[8 + i] |= 128


def end_turn(r, stage, turn, tile, digest):
    mark_acted(r)
    if tile is not None:
        r.save.unit(tile, 2, 40 if stage == 11 else 30, 170)
    r.save_slot(73000)
    return r.play([79600], saved=(stage, turn + 1), expected={(r.run.name, 79600): digest})


# Stage 20, commander alone on either side of the spell's route, then the
# original party. End the turn without resting to see the complete attack.
DRAGON = {
    828: "0900916bfb4d0a67f9fd39e72a734acfb67edd67fae85981aae0140f76f09023",
    1079: "0d6ebf4dbaebbebc00cc2d45046cf0a737f7e7f9ad7e9cbc622d0f0535b9b60b",
    930: "c060736379af9341da54fe52e960c4f2b09e81b5e57349a54edf21e7b4074a43",
}


def dragon(r, tile):
    if tile != 930:
        r.save.clear(1)
        r.save.unit(tile, 1, 0, 180)
    mark_acted(r)
    r.save_slot(89000)
    return r.play([95000], saved=(20, 2), expected={(r.run.name, 95000): DRAGON[tile]})


def opening(r, seed):
    press(r, 27500, 59, 880)
    r.dialogue(92000, 7)
    r.click(121000, 212, 175, 2)
    r.click(124000, 212, 175, 2)
    r.save_slot(130000)
    return r.play([87000, 136500], saved=(0, 2), slot=seed, expected={
        (r.run.name, 87000): "95f319c73142ab7602fdb3780600ae3f6cb5c7e431cab2914e1aa51afda3d0b7",
        (r.run.name, 136500): "7fcc04481bf3420e3204bcc72169fa67f1f2e6ece8de8a252d1aecfadebf987f",
    })


# The default party loses on these maps. Keep the named opponents, and
# replace the allies with class 11 at its initial maximum of 290 HP.
SURVIVAL = {
    18: (11, 1675, 290, "03fbd54a0c368daa0b374b517ba8ff4495dac600d6d65531b1b7f1a325fcf9df"),
    31: (6, 722, 223, "cee09b6e922e62c266333a5da15024eac1f83a7fd0aaf0126391eb8c5effe508"),
}


def reserves(r, occupied):
    # Stage 27 inserts the first free unit in 30..39. Keep the arrival
    # tile empty in both cases so that only reserve availability changes.
    positions = (2033, 2032, 2034, 1983, 1982, 1984, 1933, 1932, 1934, 1883)
    mark_acted(r)
    for uid, pos in enumerate(positions[:occupied], 30):
        r.save.unit(pos, 2, uid, 170)
    for i in range(10):
        r.click(62000 + 11500 * i, 207, 158)
    for i in range(4):
        r.click(180000 + 1500 * i, 212, 178, 2)
    r.save_slot(202000)
    frame = {
        9: "753eaadd510ced6479c270f26230d1bf91272674b22f1323ccc3f084b444caf1",
        10: "f993d464da555ab145c9fb1456e78314734c065e96bd4e9915d5b13fe3c9a98f",
    }
    return r.play([208500], saved=(27, 16), expected={(r.run.name, 208500): frame[occupied]})


def final_turn(r, slot, stage, defeat=False):
    press(r, 27400, 59, 880)
    if stage == 38:
        t = 73000
        digest = "7cda0f362305aad6c5c2c1e69883241da9f14876c6fed2eb94cbbb791e781351"
    else:
        t = 83000
        if defeat:
            digest = "cba71e74ff8f5744302e3ce9760ada45632b1f47566905a1624df57cdb07a4dc"
        else:
            digest = "37091e828c470eaf687c288e6847e4cad40b5ac6c45fb8357f5d45438744823e"
    r.save_slot(t)
    frame = t + 6500
    return r.play([frame], (21,) if defeat else (), slot=slot,
                  saved=None if defeat else (stage, 2), expected={(r.run.name, frame): digest})
