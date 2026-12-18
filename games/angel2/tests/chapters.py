"""Save after the victory dialogue and reload that file in a new process."""

# Stage before saving -> next playable stage, occupied tiles, frame after saving turn 1.
# Stages 21, 37 and 38 skip the save menu. The finale tests already cover 36.
NEXT = {
    0: (1, 12, "9f34134f2de0661f3b4b43fe2a82a57f7b185ec787dca6ca32ac31bb6c6107f3"),
    1: (2, 14, "3287000983cacc5d151c8c7e2dd06f254ac6dbebf1cecfab12747101d1a03beb"),
    2: (3, 25, "23eb4be64d1f0416a580a485c8e3069ed15b6353922dc8764d8be83d34208505"),
    3: (4, 4, "a412ad92c3edaad11b9414bbe454996cbbcc40e4ffd1c78597df0c336d7b89c2"),
    4: (5, 15, "789d7e82ced2279baa3541417b9937762ccfdc9ae38004a42d1ad58501678e4f"),
    5: (6, 10, "9796c30666f1c3e039c9b78f90160da4e89c4fc4d93f182e140477f2e16fd9c7"),
    6: (7, 13, "379a304730a0b40463b5f16b550f408c1d9f1cebcdb63c59f3f3703d41fb1a2a"),
    7: (8, 19, "f6509a509e0811563d4cac62e3851aef6187cd22215f2304f36398c9339b1b68"),
    8: (9, 16, "ff0a842d177f9035ff594569690cf6a6334f06e6ea110834f5274d6b12053948"),
    9: (11, 9, "4a529e2e5dd539251ab917a399af6a0544dcb9ba4c26366d1f058302599ab8d6"),
    10: (12, 6, "5b4466b83a04d69349793b6f16c30a31435637f2e4fe37a677291abc878b24eb"),
    11: (10, 6, "4eb7733c277e2f5a1626d9ed685dbcc00b40d3c1add8f5bb4438b6023bc72ec2"),
    12: (13, 10, "075f9556e5d22e4f4f56c7bd5468fdafc49dec88abe816474a5393da7f03ec1a"),
    13: (14, 8, "6aec14e2ad8b755097ef7bab5c09ada7ff6ffb242aa86aedc2b3dc3fba1296d1"),
    14: (15, 11, "d3b96f35d2dca3a5feb6669de0c6ce8fa6129c52b319982f35bee12c0050ea65"),
    15: (16, 14, "4d37f8d682a2b536e2623392edab9304138479cfa958508ac4cbfc8520192050"),
    16: (17, 13, "3231f9cd1bf112e80badb61835e261c4776cdcf60fa2b8e91fafed417ccbd569"),
    17: (18, 17, "be9b44e7e12cbfc30c753beaff4be7617e42a080abeffc554be1a21c15e94977"),
    18: (19, 22, "b35e5f11460bd67bf6b7664e324d45843b53c24ea28cb366f3be51ae20f44038"),
    19: (20, 4, "579fb8499ff87129626644532fd4bebf1b576ee2a0344d5db3f1d6b779aef8c9"),
    20: (22, 7, "af18939bfb8d9e23ee9c004177a2b9637b978a15a0d0268aa2a8410462431d47"),
    22: (23, 22, "241d73b3f585c0efbeb214afde0ac7ccc09ac6c7b8b1fa4d6ee346357c68bec8"),
    23: (24, 23, "2d02ba18f6e152d24b7da5235fce07f82487dbfc0134ba866eee3519133f17df"),
    24: (26, 12, "51620a2b97877033dfb2dfd5d321cd5741cb90c6d460dcba30c2d68c29d39a81"),
    25: (26, 12, "6736061f6d2a6922cbc2b80323d559ac93eb262a015d5414c54f550e58c08cf7"),
    26: (27, 16, "e818b2ac75c4eb3b4263c802b94b75b464dbb8d729703c9664066acecbb9a0fa"),
    27: (28, 18, "fda5ce48acc329529b7d0c571946c4b9df557822187c4356f1e876aa6649664a"),
    28: (29, 16, "de0e05320d1bac7fbbdfd0016f7fe9c980d7d9a951a6202580573af59885d9e7"),
    29: (30, 4, "5864e55355e77918825205f4108ddf578ca352607a26a75c5c60ac0fd200dc56"),
    30: (31, 20, "f561bc57bcf514d58ea24058e863497e9a10566921a6fdfcce71a3e4b3a5b08c"),
    31: (32, 19, "b6d59f1e269a5c9695b3ea4338e10ad52dfc3ed5e9acbbb7cab0e3b777dcdcb5"),
    32: (33, 30, "c4133b2841f57b07bdbf092a01f8badebacae4739d450dc96f7ca03fcfaede72"),
    33: (34, 20, "5ff215ab6c3a61079e82ba80b50e595204ec499d585a94aea8fd8c4a197fba89"),
    34: (35, 19, "5cd7fa81661685d9005f5e32978e0b7adbee8fa87e763ce31ad82c7b65978d46"),
    35: (36, 31, "486d1a4cb99a756823f5c2008fce3fd06414383710b8b7189d6351303d06a91a"),
}


def victory(r, stage):
    r.save.scenario(stage)
    # Keep the escorts required by the loss predicates. The three tile
    # objectives below keep an opponent alive when the goal is reached.
    for i, uid in enumerate({3: (1, 3), 4: (24,), 8: (8,), 9: (9,), 11: (8,)}.get(stage, ())):
        tile = {4: 174, 9: 934, 11: 279}.get(stage, 1275 + i)
        r.save.unit(tile, 1, uid, 160)
    if stage in (23, 24, 27):
        r.save.clear()
        r.save.unit({23: 524, 24: 1030, 27: 616}[stage], 1, 0, 160)
        r.save.unit(1520, 2, 41, 130)
    if stage == 20:
        r.save.unit(1229, 2, 28, 99)
    if stage == 6:
        r.save.unit(1229, 2, 19, 1)

    if stage in (6, 26, 33):
        r.dialogue(18100, 100)
        t = 74800
    else:
        count = 112 if stage == 20 else 49
        r.dialogue(18500, count)
        t = 18500 + count * 550 + 1300
    return t


def finish(r, stage):
    t = victory(r, stage)
    r.click(t, 475, 208)
    r.click(t + 2500, 270, 230)
    # Keep running past the file close until PLAY.COM shows the colour prompt.
    frame = t + (6000 if stage in (6, 26, 33) else 5900)
    if stage in (1, 2, 6, 10, 12, 13, 24, 31):
        digest = "cba71e74ff8f5744302e3ce9760ada45632b1f47566905a1624df57cdb07a4dc"
    elif stage in (9, 11, 22, 26, 32):
        digest = "78a7d626ca3f0436f164ec5d6704724e109652f6c70b15ac1c9d0484a7975c71"
    else:
        digest = "e5c623a4909d083c3f93d5e572c8081194a24cd35f9b9741f68429dbd1e3f93e"
    return r.play([frame], (21,), saved=(stage, 1000), expected={(r.run.name, frame): digest})


def skip_save(r):
    t = victory(r, 0)
    r.click(t, 475, 230)
    r.intermission(t + 4300)
    r.dialogue(t + 16500, 65)
    r.click(t + 53900, 580, 45)
    r.dialogue(t + 57000, 40)
    r.save_slot(t + 81000)
    return r.play([t + 17000, t + 87000], (21, 25, 27, 29), saved=(1, 1))


def dialog(r, action):
    t = victory(r, 0)
    if action in ("color", "cancel"):
        r.click(t, 533, 184)
        r.click(49000, 417, 222, 1 if action == "color" else 2)
        r.click(55000, 475, 208)
        r.click(57500, 270, 230)
        return r.play([48000, 54000, 61000], (21,), saved=(0, 1000))

    # Drag from the blue handle, then test the edges of the moved dialog.
    x, y = (408, 278) if action == "left" else (532, 300)
    r.click(t, 403, 184)
    r.events.extend([(48800, "m", 403, 184, 0), (49000, "m", 403, 184, 1),
                     (49400, "m", x, y, 1), (50100, "m", x, y, 0)])
    r.click(53000, x + 72, y + 24)
    r.click(55500, 270, 230)
    points = [(410, 196), (533, 196), (410, 174)]
    if action == "left":
        points += [(533, 174), (405, 345), (530, 345), (540, 80), (573, 45),
                   (360, 230), (480, 210), (272, 230)]
    for i, (x, y) in enumerate(points):
        r.click(58000 + 1700 * i, x, y)
    if action == "right":
        r.events.append((62920, "m", 533, 174, 0))
    r.click(81200, 480, 225)
    r.click(83700, 270, 230)
    return r.play([51500, 79700, 89000], (21,), saved=(0, 1000))


# Mouse button and clicks before leaving the deployment screen.
ROSTER = {
    "pages": (1, ((480, 110), (60, 60), (480, 76), (213, 110))),
    "inspect": (2, ((60, 60), (215, 110))),
    "select": (1, ((60, 60), (65, 165), (212, 110), (212, 45))),
    "empty": (1, ((60, 60), (354, 50), (213, 110), (60, 60), (480, 110), (480, 76))),
}


def deploy(r, checkpoint, action):
    r.intermission(19000)
    r.dialogue(30500, 32)
    if action == "early":
        # On stage 6 the story is still running at the usual departure time.
        r.click(51500, 580, 45)
        r.dialogue(55000, 34)
        r.save_slot(78700)
        r.click(86700, 580, 45)
        r.dialogue(90700, 80)
        r.save_slot(144000)
        return r.play([84500, 150000], (21, 25, 27, 29), saved=(7, 1), slot=checkpoint)

    button, clicks = ROSTER[action]
    for i, (x, y) in enumerate(clicks):
        r.click(51000 + 2050 * i, x, y, button)
    r.click(66400, 580, 45)
    r.dialogue(70000, 34)
    r.save_slot(94900)
    return r.play([52600, 64600], (21, 25, 27, 29), saved=(1, 1), slot=checkpoint)


def resume(r, stage, checkpoint):
    if stage == 5:
        modules = (21, 27, 29, 27, 25, 29)
    elif stage == 20:
        modules = (21, 25, 27, 29, 27, 29)
    elif stage in (0, 3, 6, 7, 10, 11, 12, 19, 22, 25, 27, 28, 29, 30):
        modules = (21, 25, 27, 29)
    else:
        modules = (21, 27, 29)

    r.intermission(19000)
    if stage in (5, 6, 19, 20):
        r.dialogue(30500, 80)
        r.click(76600, 580, 45)
        r.dialogue(80100, 80)
        if stage == 20:
            # The scripted stage 21 continues straight into the next battle.
            r.click(127000, 580, 45)
            r.intermission(132000)
            r.dialogue(143000, 67)
            r.click(183500, 580, 45)
            r.dialogue(186000, 44)
            t = 214000
        elif stage == 19:
            r.dialogue(126000, 85)
            t = 179000
        else:
            t = 135000
        frame = t + 6000
    elif stage in (3, 7, 24, 25, 29):
        r.dialogue(30500, 68)
        r.click(68900, 580, 45)
        r.dialogue(72000, 58)
        t, frame = 106000, 112000
    else:
        r.dialogue(30500, 32)
        r.click(51500, 580, 45)
        r.dialogue(55000, 34)
        t, frame = 78700, 84500
    r.save_slot(t)
    target, _, digest = NEXT[stage]
    return r.play([frame], modules, saved=(target, 1), slot=checkpoint,
                  expected={(r.run.name, frame): digest})
