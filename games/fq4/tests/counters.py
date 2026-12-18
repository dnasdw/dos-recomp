"""Buy spells, request an elemental ward and appraise a sword in town."""

import struct
from concurrent.futures import ThreadPoolExecutor

from common import replay
from common.dos import word

from . import smoke

# Amounts in FQ4GD are in tens of gold. Each key is a row on the
# magic shop screen, followed by the spell ID and price.
SPELLS = {
    119: (1, 80),
    135: (6, 100),
    151: (12, 100),
    167: (13, 80),
    183: (32, 100),
    199: (33, 80),
    215: (34, 100),
}


def counter(location, row, actor):
    actions = [(35000, 317, actor), (37000, 274, actor), (39000, 260, row)]
    if location == 0x130:
        actions.append((40600, 260, 104))
    actions.append((42600, 320, 223))
    return actions


def visit(location, row, actor, variant):
    actions = counter(location, row, actor)
    if variant == "repeat-ward":
        # Repeat the protection order without leaving the shop.
        return [
            (35000, 317, 230), (37000, 317, 230), (39000, 260, 119),
            (43000, 317, 230), (45000, 260, 119), (47000, 260, 104), (49000, 317, 230),
        ], 59900
    if variant == "twice":
        actions += [(45000, 260, row), (47000, 260, 104), (49000, 317, 230)]
        actions += [(t, 1) for t in range(51000, 59000, 1700)]
        start = 61000
    else:
        actions += [(t, 1) for t in range(44600, 52000, 1700)]
        start = 53000

    if variant in ("keys", "short") or isinstance(variant, int):
        if variant == "keys":
            actions += [(t, 80) for t in range(53000, 66000, 450)]
        elif variant == "short":
            actions += [(t, 305, 325) for t in range(53000, 66000, 1350)]
        else:
            actions += [
                (53000, variant, 16), (55300, 306, 200), (58000, 324, 210),
                (60500, 308, 185), (64000, 305, 222),
            ]
        actions += [(69000, 560, 111), (71100, 480, 72), (72900, 461, 167)]
        return actions, 74600

    actions += [(t, 312, 345) for t in range(start, start + 13000, 1350)]
    actions += [(start + 14500, 314, 196), (start + 16000, 314, 209)]
    if variant == "camp":
        actions += [
            (71300, 608, 16), (73300, 313, 193), (75100, 313, 204), (77200, 313, 217),
            (84600, 560, 111), (86700, 480, 72), (88500, 461, 167),
        ]
        return actions, 91000
    if location == 0x130:
        actions += [(81000, 560, 111), (83100, 480, 72), (84900, 461, 167)]
    return actions, 87300


def purchase(save, saved, row, balance):
    # The school inserts a byte after the four existing spells and shifts
    # subsequent lists. A second request must not insert or charge twice.
    spell, cost = SPELLS[row]
    assert word(save, 0x47E) == balance
    assert len(saved) == len(save) and saved[:4] == b"FQ-4"
    assert saved[0x37B] == 0x51
    if balance < cost:
        assert word(saved, 0x47E) == balance
        assert saved[0x6DD:0x797] == save[0x6DD:0x797]
    else:
        assert word(saved, 0x47E) == balance - cost
        assert saved[0x6DD:0x6DF] == bytes([6, 5])
        assert saved[0x6DF:0x6E3] == save[0x6DF:0x6E3]
        assert saved[0x6E3] == spell and saved[0x6E4:0x797] == save[0x6E3:0x796]


def check_charges(case, folder, offsets):
    # The return encounters can prevent saving. Check the original shop
    # branches in the replay bitmap before relying on the counter frames.
    location, row, _, balance, variant = case
    if location == 0x121:
        branches = {0x795D, 0x796C, 0x7971}  # Charged, already protected, too little gold.
        expected = {0x795D if balance >= 300 else 0x7971}
        if variant == "repeat-ward":
            expected.add(0x796C)
    elif location == 0x12C:
        branches = {0x7B05, 0x7B0F}
        expected = {0x7B0F if balance >= 50 else 0x7B05}
    else:
        branches = {0x7E4D, 0x7E6C}
        price = SPELLS[row][1]
        expected = {0x7E4D if balance >= price else 0x7E6C}
        if variant == "twice" and balance < 2 * price:
            expected.add(0x7E6C)
    bitmap = (folder / "blocks.bin").read_bytes()
    actual = {ip for ip in branches if bitmap[offsets[ip]]}
    assert actual == expected, (case, actual, expected)


def check(exe, game, work, orders, team, explore):
    assert word(orders, 0x47E) == 100
    if replay.coverage_dir:
        blocks = (replay.coverage_dir / "blocks.txt").read_text(encoding="ascii").splitlines()
        offsets = {int(k[-4:], 16): i for i, k in enumerate(blocks) if k.startswith("2 1A58:")}

    def run(case):
        location, row, actor, balance, variant = case
        save = bytearray(orders)
        struct.pack_into("<H", save, team + 2, location)
        struct.pack_into("<H", save, 0x47E, balance)
        folder = smoke.prepare(game, work)
        first, fourth = folder / "FQ4GD.0", folder / "FQ4GD.3"
        first.write_bytes(save)
        fourth.write_bytes(bytes(len(save)))
        actions, until = visit(location, row, actor, variant)
        log = smoke.play(exe, folder, explore + actions, CASES[case], until)
        assert log.count("rb FQ4GD.0") >= 2 and first.read_bytes() == save
        assert f" scene {location:04x}" in log
        if replay.coverage_dir:
            check_charges(case, folder, offsets)
        if variant in ("walk", "twice", "camp", "keys"):
            destination = {0x121: 0x56, 0x12C: 0x34, 0x130: 0x51}[location]
            assert f" scene {destination:04x}" in log
        if location == 0x130 and variant in ("walk", "twice"):
            assert "rb+ FQ4GD.3" in log
            purchase(save, fourth.read_bytes(), row, balance)
        else:
            assert "rb+ FQ4GD.3" not in log and not any(fourth.read_bytes())
        return "rb+ FQ4GD.3" in log

    with ThreadPoolExecutor(max_workers=4) as pool:
        saved = sum(pool.map(run, CASES))
    print(f"Verified {len(CASES)} shop replays and {saved} fourth-slot spell checks")


# (location, price list row, party row, initial balance, follow-up input).
CASES = {
    (0x130, 119, 104, 79, "walk"): {
        40100: "ef7996c24d37967263e3eba77a7d105e4618e36e7d39ab2296015edff66a7cdf",
        41800: "0000ef437169a5efea6e52551b78375f52de4387df61298e5b58d69461801f9b",
        51800: "7b3322727ac9d17e2e36cdc6bed6981f2d695d703ff3a2f58603014c4ddfdfdb",
        87300: "c73500c807f2ee8f61c26547a3aa9059d059462ad1e0828f321d5140c9a67c7d",
    },
    (0x130, 119, 104, 80, "walk"): {
        40100: "6341ad9c6fcb71515ab257c7d4088d9ca02574e8ab9ddc8c84f9a3140bf10b8b",
        41800: "270406691f19a54d21489707b7cbda89764c21c8b6e97494d15c3fcb9997f3b0",
        51800: "9e33353e13710d3654de9b00c127d1bbb5e6ba3d6a31ca3ba6047fa1a6312ee9",
        87300: "c73500c807f2ee8f61c26547a3aa9059d059462ad1e0828f321d5140c9a67c7d",
    },
    (0x130, 119, 104, 81, "walk"): {
        40100: "537f407276478ccd67c3788066af37693647531d0e79e1e221218d4a5a2bee3c",
        41800: "dabeea551c4862e8891fa614b11c1fe1cc09fa1538e87b61e48f9bfb2823fa0d",
        51800: "d0465cc787b65b70b194c84f2c2bac62d0954ae0829f49d4b5f120400911c6da",
        87300: "c73500c807f2ee8f61c26547a3aa9059d059462ad1e0828f321d5140c9a67c7d",
    },
    (0x130, 135, 104, 99, "walk"): {
        40100: "4194afaf626597be687c3c666f9d4d541a9ba0970211476156db439b0d3db09d",
        41800: "61b11139206ea9ceb518adf9324739605c4e283e3d5cebe88cd1926e97e11226",
        51800: "9460d722c120c442f682e4121e50e9b3a833fbbe5a8240aa22bffd55239f7ba0",
        87300: "c73500c807f2ee8f61c26547a3aa9059d059462ad1e0828f321d5140c9a67c7d",
    },
    (0x130, 135, 104, 100, "walk"): {
        40100: "8da0b43bc75c242eb4de4e2ba6a7bd55cb5f08b7650ba98c3e2534727d2f2f4b",
        41800: "270406691f19a54d21489707b7cbda89764c21c8b6e97494d15c3fcb9997f3b0",
        51800: "9e33353e13710d3654de9b00c127d1bbb5e6ba3d6a31ca3ba6047fa1a6312ee9",
        87300: "c73500c807f2ee8f61c26547a3aa9059d059462ad1e0828f321d5140c9a67c7d",
    },
    (0x130, 135, 104, 101, "walk"): {
        40100: "cc6a63cf9bd9cc19468e5b57cd7fa355cde9ef1e9176317b5912825444b415d4",
        41800: "dabeea551c4862e8891fa614b11c1fe1cc09fa1538e87b61e48f9bfb2823fa0d",
        51800: "d0465cc787b65b70b194c84f2c2bac62d0954ae0829f49d4b5f120400911c6da",
        87300: "c73500c807f2ee8f61c26547a3aa9059d059462ad1e0828f321d5140c9a67c7d",
    },
    (0x130, 151, 104, 100, "walk"): {
        40100: "cab8f05d84dc83bbad5c093915eb7d1dd2a0766242480edf3a9c320461a7ec1c",
        41800: "270406691f19a54d21489707b7cbda89764c21c8b6e97494d15c3fcb9997f3b0",
        51800: "9e33353e13710d3654de9b00c127d1bbb5e6ba3d6a31ca3ba6047fa1a6312ee9",
        87300: "c73500c807f2ee8f61c26547a3aa9059d059462ad1e0828f321d5140c9a67c7d",
    },
    (0x130, 167, 104, 100, "walk"): {
        40100: "b0d3996dabbdab7b180cacac698f618f37d435e15ffb26d0e329de9f0decac46",
        41800: "46a211fa48f352f288ac0e9741703d57b6f06f43d64b7285b1ef4b006646a98e",
        51800: "9be1a73bbbe07da98d85f085fd1a61a9ae41c5f0120659a94f337a541a7c7744",
        87300: "4c842e3fe0793dac2ddbb3b740a3c79112cd9db77ff217b08fd8aadcfef80bbc",
    },
    (0x130, 183, 104, 100, "walk"): {
        40100: "919a053c710263c15459e3b7979ee38f571aa2721aad8818535821904bc3ca33",
        41800: "270406691f19a54d21489707b7cbda89764c21c8b6e97494d15c3fcb9997f3b0",
        51800: "9e33353e13710d3654de9b00c127d1bbb5e6ba3d6a31ca3ba6047fa1a6312ee9",
        87300: "c73500c807f2ee8f61c26547a3aa9059d059462ad1e0828f321d5140c9a67c7d",
    },
    (0x130, 199, 104, 100, "walk"): {
        40100: "deb837c3756bd379d54e7d81fffc27ffa643e38cd9c57caa343ffe3583b9a98d",
        41800: "46a211fa48f352f288ac0e9741703d57b6f06f43d64b7285b1ef4b006646a98e",
        51800: "9be1a73bbbe07da98d85f085fd1a61a9ae41c5f0120659a94f337a541a7c7744",
        87300: "4c842e3fe0793dac2ddbb3b740a3c79112cd9db77ff217b08fd8aadcfef80bbc",
    },
    (0x130, 215, 104, 100, "walk"): {
        40100: "f872685fd1b664c6009e208edb1e46b8fdce7b0d17b9b1608afb84c8750bbad7",
        41800: "270406691f19a54d21489707b7cbda89764c21c8b6e97494d15c3fcb9997f3b0",
        51800: "9e33353e13710d3654de9b00c127d1bbb5e6ba3d6a31ca3ba6047fa1a6312ee9",
        87300: "c73500c807f2ee8f61c26547a3aa9059d059462ad1e0828f321d5140c9a67c7d",
    },
    (0x121, 119, 104, 299, "walk"): {
        38800: "dd7ef04a59dd1f0cfb947895d20be571175d265b0b172f59402e80fb27d024f4",
        40100: "408d4aafa72f8d6f1cb2c2a8b71baf1b611662a1f801ecaddbfbe67a59edc8ad",
        41800: "408d4aafa72f8d6f1cb2c2a8b71baf1b611662a1f801ecaddbfbe67a59edc8ad",
        51800: "12be149f0b12cf2e39efd2917df48134fe5166b39dda36371b32bf788ac94980",
        79600: "bf3918e9a870d3fbe079bddb260c2c86295900f83f14d174af3b24e8b101cc4a",
    },
    (0x121, 119, 104, 300, "walk"): {
        38800: "217f0153815d45ff0977b5d75cff56c2ebccb0a0c9a1c3c41f53a1b519692ec3",
        40100: "45d5e94a62e6592462740ee1bad226902a7d165defa148909cb0ebb2da32b83c",
        41800: "45d5e94a62e6592462740ee1bad226902a7d165defa148909cb0ebb2da32b83c",
        51800: "e4a0e6568f0717a2254ee07f7b17daae3a2abb7fb90e8b792ff1fbe2af5b6348",
        79600: "b8226269189099382e7db8a4d24ec7117bbb7000e519a756f046e40f4b962837",
    },
    (0x121, 119, 104, 301, "walk"): {
        38800: "4af7f0f3692d8f0df832c4569ba80e91306fabc653dd5a1a8d2195947d398012",
        40100: "db9bbf0b9f4eca6370427de09c2ac2e1d6dfdf62260e29eca97b9a6da3df3f35",
        41800: "db9bbf0b9f4eca6370427de09c2ac2e1d6dfdf62260e29eca97b9a6da3df3f35",
        51800: "21d7f60ca809e86935fcd5c24707dfbeb704cf686069f1452ab50d4916efe16b",
        79600: "99bfde478e7de950572b8aa9318a14c0f8c7516ddf212fbd3129df904080615d",
    },
    (0x121, 135, 104, 300, "walk"): {
        38800: "217f0153815d45ff0977b5d75cff56c2ebccb0a0c9a1c3c41f53a1b519692ec3",
        40100: "7fe1becff7c2dfe72975a4df3691ae1985a003af6a35fb94e66570298f8f0869",
        41800: "7fe1becff7c2dfe72975a4df3691ae1985a003af6a35fb94e66570298f8f0869",
        51800: "e4a0e6568f0717a2254ee07f7b17daae3a2abb7fb90e8b792ff1fbe2af5b6348",
        79600: "b8226269189099382e7db8a4d24ec7117bbb7000e519a756f046e40f4b962837",
    },
    (0x121, 151, 104, 300, "walk"): {
        38800: "217f0153815d45ff0977b5d75cff56c2ebccb0a0c9a1c3c41f53a1b519692ec3",
        40100: "d8acfb676e8fb892ad42db907004342e3fb4e920342b7c3f6b2241b5e397f433",
        41800: "d8acfb676e8fb892ad42db907004342e3fb4e920342b7c3f6b2241b5e397f433",
        51800: "e4a0e6568f0717a2254ee07f7b17daae3a2abb7fb90e8b792ff1fbe2af5b6348",
        79600: "b8226269189099382e7db8a4d24ec7117bbb7000e519a756f046e40f4b962837",
    },
    (0x121, 167, 104, 300, "walk"): {
        38800: "217f0153815d45ff0977b5d75cff56c2ebccb0a0c9a1c3c41f53a1b519692ec3",
        40100: "a30913608537d10550ac7a81ffb90d835da2f0d911169ccd64aaa8d52b817e78",
        41800: "a30913608537d10550ac7a81ffb90d835da2f0d911169ccd64aaa8d52b817e78",
        51800: "e4a0e6568f0717a2254ee07f7b17daae3a2abb7fb90e8b792ff1fbe2af5b6348",
        79600: "b8226269189099382e7db8a4d24ec7117bbb7000e519a756f046e40f4b962837",
    },
    (0x12C, 199, 104, 49, "walk"): {
        38800: "209c096f7c872ffcdfd7c1142c91726efd826e8184c0e0dc72b8679bf0b9c764",
        40100: "83aaa52e79fe91168e6c28a24e3c11ecac040eb224c53b7a4bb4d0ead34c31ed",
        41800: "83aaa52e79fe91168e6c28a24e3c11ecac040eb224c53b7a4bb4d0ead34c31ed",
        51800: "68018a02fa4f6489fa29311be17a3eb212d12fd0679d881289d2de99e78504d5",
        79600: "90320adc305bd962a1d611eefe58d66701e2749e7514d8b77180a75a274b2bb0",
    },
    (0x12C, 199, 104, 50, "walk"): {
        38800: "c39a3b15d0e4c184fe7c5a44e5028fc50a62cfd18387acb0d9ebcf25869f2c59",
        40100: "898035e6b495c66bbee13c8850050167e623887b99b857aa42a9f7107dda6234",
        41800: "898035e6b495c66bbee13c8850050167e623887b99b857aa42a9f7107dda6234",
        51800: "c2b0a6913e40479e24d05df0e23b237c3b7bc832f6395f2bfedad88a93ebee6a",
        79600: "296f040ab7bdbd709a95251a11e855d9654a76941749ed9491bf71b306095c25",
    },
    (0x12C, 199, 104, 51, "walk"): {
        38800: "42620814bd9cf0986f963cb6c8c348ef9a29e4c81a3a3b23b88ef48072328d2d",
        40100: "92fc9645e783ad4c5c8b4bc96c6f87469910722029ba8be270edc8b3a405cfed",
        41800: "92fc9645e783ad4c5c8b4bc96c6f87469910722029ba8be270edc8b3a405cfed",
        51800: "d06b3d1dc10ca4acc476759c64ce7c8461eeeaedac0e390777c4187012e0768e",
        79600: "51682e87d420e12349daf379c2acef040bc056b02e5b429af2f8705911344d23",
    },
    (0x121, 119, 88, 300, "walk"): {
        38800: "e7790b89ce203b5fe395f5c3498ef5d4109871ba4fdab21035dd4db672588caf",
        40100: "45d5e94a62e6592462740ee1bad226902a7d165defa148909cb0ebb2da32b83c",
        41800: "45d5e94a62e6592462740ee1bad226902a7d165defa148909cb0ebb2da32b83c",
        51800: "e4a0e6568f0717a2254ee07f7b17daae3a2abb7fb90e8b792ff1fbe2af5b6348",
        79600: "b8226269189099382e7db8a4d24ec7117bbb7000e519a756f046e40f4b962837",
    },
    (0x130, 135, 104, 100, "twice"): {
        41800: "270406691f19a54d21489707b7cbda89764c21c8b6e97494d15c3fcb9997f3b0",
        46700: "fbedf9b2ca2cbbd6e7ee605304b2bdb65655d5a5ad7f3d77896c6b3ca0d3605c",
        51800: "43f4743cda06602799efd31226d17bc14afc82ecf88acb1aae2de230f8721c69",
        79600: "4676ffb22dc1756fec00633b9b566acd5113fb4828e9527ab7d87d78f0be628a",
        87300: "4c842e3fe0793dac2ddbb3b740a3c79112cd9db77ff217b08fd8aadcfef80bbc",
    },
    (0x130, 135, 104, 200, "twice"): {
        41800: "8cd6c556e7740282a6b721502e198d9ca91242e84849da29e32116684c828083",
        46700: "8da0b43bc75c242eb4de4e2ba6a7bd55cb5f08b7650ba98c3e2534727d2f2f4b",
        51800: "cd4e46891be5c61820874bb7ea30f08b02c2cb2cd7c6644a60e62ac3f802b745",
        79600: "f3c2065663a436e42065760fb288320ad13c4aef8dca30a6bd1c7fd5da4b0af7",
        87300: "c73500c807f2ee8f61c26547a3aa9059d059462ad1e0828f321d5140c9a67c7d",
    },
    (0x121, 119, 104, 300, "camp"): {
        41700: "45d5e94a62e6592462740ee1bad226902a7d165defa148909cb0ebb2da32b83c",
        73100: "7a1352f53358813aeca91a0318746924c4810db7d023ec625353764549bab1d2",
        83700: "f4ba1d868dfde29bd73ce97d947ee40e188e3ba5887a1c2f0bacfd6e5f3ce9bf",
    },
    (0x121, 119, 230, 300, "repeat-ward"): {
        40100: "45d5e94a62e6592462740ee1bad226902a7d165defa148909cb0ebb2da32b83c",
        46700: "fa7622ea0f1c5452410b1ffd9d6176d847cc0b0fe7bd4c6ad46fbb28755495cf",
        51800: "08f551c6b8ef2c50ca960c0c5e89fc4c20f5db5adcf42858b2d0981f729ae42a",
    },
    (0x130, 135, 88, 100, 380): {
        51800: "9e33353e13710d3654de9b00c127d1bbb5e6ba3d6a31ca3ba6047fa1a6312ee9",
        55600: "8ebd1d87c673faf9e7ed5df7fcbb6d1c2f9c0c68089ea97e536a427356181178",
        67300: "c7e12290050df93d9d8b0854b929a749d51b0a541606aa09feecdb5d0ad2d8a2",
        74600: "d1042acae8bc877384f855fb3fbda06f7826e8bbc3ff98584df1d045b876c4e3",
    },
    (0x130, 135, 88, 100, 412): {
        51800: "9e33353e13710d3654de9b00c127d1bbb5e6ba3d6a31ca3ba6047fa1a6312ee9",
        55600: "d69ae36aa31c491442f532f16fc8c65c73dc8c02fe967df058f6fd1fcaa43879",
        67300: "860b78442d9e2d281b7bf765bc9d68b5464815c2e07608cab4c3a607b1428694",
        74600: "0c29f61ac71f8b4756a4c10ff15419dd3b64bd14edfc8d9ae0a9866edb3b4600",
    },
    (0x130, 135, 88, 100, 446): {
        51800: "9e33353e13710d3654de9b00c127d1bbb5e6ba3d6a31ca3ba6047fa1a6312ee9",
        55600: "63ff37c3e500e659840414e9f5601af0fb112cc91201b2d4abd5cfd73846acd9",
        67300: "26b41d5fa3d2344c1c923f9f3116132d653f923d4b09612a5da126ffdb85cf48",
        74600: "eb092f23eb266a32f87aa690bbbef1437a3facda7383d2d3011aefa04df3079a",
    },
    (0x130, 135, 88, 100, 480): {
        51800: "9e33353e13710d3654de9b00c127d1bbb5e6ba3d6a31ca3ba6047fa1a6312ee9",
        55600: "34ac2bfc6ca1bb8792af06f95a4a0f89221c588f297bf1ea829c2383bceab9e0",
        67300: "07e921f6c36255feba4935e919c941f4241bce4a17926856ff2b8079988026c7",
        74600: "8a83a54a3e28ccb3c015f4032adf066baab334d16fc566fba9c8bc20665d52d2",
    },
    (0x130, 135, 88, 100, 511): {
        51800: "9e33353e13710d3654de9b00c127d1bbb5e6ba3d6a31ca3ba6047fa1a6312ee9",
        55600: "fbe7e57518ac3b7f773fa7c0063632a6ece89d9476f6a3a29ef14743a1f68820",
        67300: "9f4f74e251d593047b446c86ecf5511bd3552d238a4ec7109aed277356e1a8b7",
        74600: "84304a19ac3f9ee735bc55770769db62118aa17fc033faf77b50f71fac551d7c",
    },
    (0x130, 135, 88, 100, 541): {
        51800: "9e33353e13710d3654de9b00c127d1bbb5e6ba3d6a31ca3ba6047fa1a6312ee9",
        55600: "d8daf356315709d3d7010e8d1b8749629b32a58789b2364c994bb4454bf89675",
        67300: "954ba07bf67fc587a5378669445d8ab86a6b21c88ec0fdee171498a094ccb568",
        74600: "70702342463bedf0851949b7c587ef2c5efb36126d32acbe99a8672fb1034047",
    },
    (0x130, 135, 88, 100, 605): {
        51800: "9e33353e13710d3654de9b00c127d1bbb5e6ba3d6a31ca3ba6047fa1a6312ee9",
        55600: "8ebd1d87c673faf9e7ed5df7fcbb6d1c2f9c0c68089ea97e536a427356181178",
        67300: "c7e12290050df93d9d8b0854b929a749d51b0a541606aa09feecdb5d0ad2d8a2",
        74600: "d1042acae8bc877384f855fb3fbda06f7826e8bbc3ff98584df1d045b876c4e3",
    },
    (0x130, 135, 88, 100, "keys"): {
        51800: "9e33353e13710d3654de9b00c127d1bbb5e6ba3d6a31ca3ba6047fa1a6312ee9",
        55600: "07aa31e589e32d152856101337710bfbd32ef9c099d427954e53f828bb8c892d",
        67300: "70a1544f636fbb46cc2effc73c3e06a06d2fdea87180a8d9b4c3a6a7e57b76ca",
        74600: "abeb1f7ccd3f154ba695dada37f0119941fb228ba6bd052df96c7d96eb0b637b",
    },
    (0x130, 135, 88, 100, "short"): {
        51800: "9e33353e13710d3654de9b00c127d1bbb5e6ba3d6a31ca3ba6047fa1a6312ee9",
        55600: "6df091fa17c81984e51701647527ce810505a38f0d5d9e1acd128a7dd75f297d",
        67300: "76f6ca6bb24ceba2dcf1c59fc5065df48edce6b34ba81abb91519ec3c3771079",
        74600: "b1efb0fbf47350d04574fc648f9e842b84d203a12590efd3149b3bbb2706fe61",
    },
}
