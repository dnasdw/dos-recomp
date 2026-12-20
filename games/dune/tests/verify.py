"""Menu loads from isolated installations. Never expose the source saves to the game."""

from hashlib import sha256
from shutil import copyfile

from common.dos import dos_file, word
from common.replay import replay

from . import saves, smoke
from .smoke import events, frame, stage

GLOBE = ((2000, 1), (4900, 154, 162), (6400, 44, 176))
SAVES = {
    0: "851397f705b95de9ea4917591394a73673a66aa376527d4c4aa2e91bff078f84",
    3: "989f5696abe1178c8ea145a0527645ddcc5deac10644ab366193177409d1a861",
    4: "c1be0141291045525a644005a48844bc3578c7d295ec033fef23eb3bc414d846",
}


def load(slot):
    return (*GLOBE, (8200, 150, 187), (9250, 140, 162 + 8 * (slot - 1)),
            (11000, 150, 162), (12500, 150, 162))


def save_and_resume(exe, game, work):
    run = stage(game, work)
    # Save slot 1, then select sound/exit, exit game and confirm.
    trace = replay(exe, run, events(*GLOBE, (8200, 150, 179), (9250, 140, 162),
                                    (12200, 140, 195), (13300, 150, 187), (14200, 140, 163), 18000))
    assert "wb+ dune23s1.sav" in trace and "pit 65536" in trace and "frame 18000" not in trace
    save = run / "dune23s1.sav"
    data = save.read_bytes()
    assert len(data) > 9000
    trace = replay(exe, run, events(*load(1), 14300))
    assert trace.count("rb dune23s1.sav ") == 2 and save.read_bytes() == data
    frame(run, 14300, "9818a9d7a4477fc8d3c103865b97b662f661b941fa89441fa529b0ba112fbb7b")


def check(exe, game, work):
    smoke.check(exe, game, work)
    save_and_resume(exe, game, work)
    controls(exe, game, work)
    introduction(exe, game, work)
    for slot, expected in SAVES.items():
        path = dos_file(game, f"DUNE23S{slot}.SAV")
        if not path.is_file() or sha256(path.read_bytes()).hexdigest() != expected:
            print(f"Original fixture {slot} unavailable")
            continue
        run = stage(game, work)
        # Slot 0 is recreated at startup. Preserve its contents as a manual save.
        n = slot or 1
        copyfile(path, run / f"DUNE23S{n}.SAV")
        trace = replay(exe, run, events(*load(n), 14000, (15000, 274, 165), 16500))
        assert trace.count(f"rb dune23s{n}.sav ") == 2
        if slot:
            assert "rb siet0.hsq" in trace and "rb siet1.hsq" in trace
        if slot == 0:
            ending(exe, game, work, path.read_bytes())
        if slot == 4:
            campaign(exe, game, work, path.read_bytes())
            production(exe, game, work, path.read_bytes())
            aftermath(exe, game, work, path.read_bytes())
            visions(exe, game, work, path.read_bytes())
            flight(exe, run)
            orders(exe, run)
            desert(exe, run)


def introduction(exe, game, work):
    run = stage(game, work)
    # Space switches to the narrated introduction. Advance each card with Enter.
    advance = [(7100 + 2900 * i, 28) for i in range(9)]
    trace = replay(exe, run, events((2000, 57), *advance, 9000, 19000, 33700))
    assert "rb stars.hsq" in trace and "rb baro.hsq" in trace and "rb palace.sal" in trace
    frame(run, 9000, "88d0e7c76bfcddb7f91464d82459fc8e5768819eec7069b6a20c14e84e1c8c65")
    frame(run, 19000, "f1f7eee81177384411e435b1af86a4fb4e55f35e406f0655aa93229b906d5971")
    run = stage(game, work)
    trace = replay(exe, run, events(70000, 130000, 180000, (192000, 1), 196000), timeout=180)
    assert "rb credits.hsq" in trace and "wb+ dune23s0.sav" in trace
    frame(run, 70000, "f6b976784003d2d499dea0630ca29e291eb401e857186c9ff83950409acaa55d")
    frame(run, 130000, "43b19b10969681a957ecaaaaf44d5f20d6a8a05957e780bb99d82f6660c94289")
    frame(run, 180000, "9476a4bae11bf4497d7c98664d8c88938c7d6a3eae8223dd74fe5c49f7edb371")


def flight(exe, run):
    # Talk to Leto, use the mirror in the bedroom, load slot 4, fly back to the palace.
    trace = replay(exe, run, events(
        (2000, 1), (4900, 274, 189), (6500, 274, 172), (7500, 154, 171),
        (8750, 144, 171), (9800, 144, 187), (12200, 215, 94), (14100, 147, 103),
        17300, 21300, (23100, 150, 162), 25100, (34000, 274, 166), 35500))
    assert "rb mirror.hsq" in trace and "rb ornytk.hsq" in trace and "rb equi.hsq" in trace
    frame(run, 17300, "9b463b318786bfa2241b513a88843072fba00f94a1f2b12716762e3ced891e45")
    frame(run, 21300, "87c331e7795d02cb9715e0adff1a86618837a3636b3ce90447cc0bc24f545cc9")
    frame(run, 25100, "1baab46d13f27db0b808e70e8422a3d8faa530919a58ba36d9787f44c58d6fb5")
    frame(run, 35500, "6ecffa83a7294e786cb718313d61d1d5cd9d262a62bfcb1d3202a5031164f35c")


def orders(exe, run):
    # Recruit the Fremen and try training and spice. Exercise the original
    # manual prompt's digit and backspace handling without submitting an answer.
    trace = replay(exe, run, events(
        *load(4), (15000, 274, 165), (17300, 150, 171), (19200, 150, 171), 20200,
        (21000, 150, 171), (23100, 150, 171), (25500, 150, 171), 26500,
        (27000, 150, 171), (28900, 150, 162), 30100, (31000, 150, 171),
        (33000, 150, 179), 35000, (36000, 2), 37000, (38000, 14), 39000))
    assert "rb frm3.hsq" in trace
    frame(run, 20200, "dcc1426795e0f6c8962b503f1041ecf595a7b30af0be86172fead79d32c14ad4")
    frame(run, 26500, "b15be57e7cf6d48ca636188cb11823447dcd010355e76e64f0dc5048e9c305fc")
    frame(run, 30100, "c77664c73874e63a06d0c5976735f5ce7f4ef2a2635342537d247dbdb0efa8a8")
    for t in (35000, 39000):
        frame(run, t, "1ce18d09fd4639a2741c3ccc8d58a25a17cf25e7eb21895df2f9b7c9c0ec5f08")
    frame(run, 37000, "855d3cf7baa088e88d48bbdb8f0efa8c053caacf2b6447598855e19739c5b7d3")

def prepared_run(game, work, raw, edit, *args):
    run = stage(game, work)
    (run / "DUNE23S1.SAV").write_bytes(saves.prepare(raw, edit, *args))
    return run


def ending(exe, game, work, raw):
    run = prepared_run(game, work, raw, saves.palace)
    # Walk from 3001 to 3002, then advance the dialogue.
    advance = [(17500 + 1300 * i, 150, 162) for i in range(80)]
    trace = replay(exe, run, events(*load(1), 14500, (15000, 274, 165), *advance,
                                    31500, 48500, 98000, 165000), timeout=180)
    assert "rb final.hsq" in trace and "rb credits.hsq" in trace
    frame(run, 14500, "1578ded072305bc8e4ebc0a602efc048d77ec14d165098402a3297d7e4dade16")
    frame(run, 48500, "98097994db90922df6b4602f3628f5913d0e64bfb9476a51714c1d1ae49b6601")
    frame(run, 98000, "af28cb1c7654b6d49d6a2fc2bfb1de8f887c3c70f2163a6a69e6d8ac8172e21f")
    frame(run, 165000, "d61a78060441646845d65fe3ae099b2361d78191bba86a0be7ac91a81d58cbfd")


def campaign(exe, game, work, raw):
    for tick in (14, 15):
        run = prepared_run(game, work, raw, saves.clock, tick)
        trace = replay(exe, run, events(
            *load(1), 14900, 72000, (74400, 154, 162), (75800, 44, 176), (78000, 155, 171),
            (84200, 150, 179), (85500, 150, 171), 89500))
        assert "wb+ dune23s2.sav" in trace
        state = saves.decode((run / "dune23s2.sav").read_bytes())[saves.STATE:]
        assert word(state, 2) == word(state, 0x1174) == tick + 1
        frame(run, 72000 if tick == 14 else 14900,
              "eb30b280f3d6730d0a975e7b21a893a1afb002ef53de1ad8fc51d734fa800781")

    # Hold the attacking troop fixed and vary defender strength.
    for site, defenders in ((3, 1), (3, 45), (3, 190), (2, 45)):
        run = prepared_run(game, work, raw, saves.battle, defenders, site)
        trace = replay(exe, run, events(
            *load(1), 15000, 70500, (75700, 150, 162), (77100, 44, 176),
            (79000, 155, 179), (80600, 140, 171), 83900))
        assert "rb attack.hsq" in trace and "rb sd3.hsq" in trace
        if defenders == 190:
            assert all(f"rb death{i}.hsq" in trace for i in range(1, 4))
            frame(run, 70500, "69c33dbbb571e0a5a2888a7aaa1cdadbb9c839933f0e49f70032a0b1f276c6f6")
            continue
        assert "wb+ dune23s2.sav" in trace
        ds = saves.decode((run / "dune23s2.sav").read_bytes())[saves.STATE:]
        assert word(ds, 2) == 5
        troop = saves.FREMEN
        if site == 2:
            assert ds[0xC2] == 1 and ds[troop + 3] == 4
        elif defenders == 1:
            assert ds[saves.FORT + 10] & 8 and ds[troop + 3] == 4
        else:
            assert ds[troop + 3] == 6 and ds[troop + 26] == 27
            assert word(ds, troop + 14) == 53


def controls(exe, game, work):
    run = stage(game, work)
    # The arrow keys move between hotspots. P pauses and Enter selects.
    trace = replay(exe, run, events(
        (2000, 1), (4500, 75), (5100, 72), (5700, 77), (6300, 80), 6700,
        (7000, 25), 7400, (7900, 25), 8500, (8800, 28), 10000))
    assert "rb palplan.hsq" in trace
    frame(run, 7400, "c8351f8de2d715186b67dc56874f125e7215c58fd0ecca08cf4621ee9a250882")
    for t in (6700, 8500):
        frame(run, t, "5c387fcbb816ec83b84a7d3d515c37f81a8f7b1f386b0632c12053b3066aca6f")

    talk = ((2000, 1), (4900, 150, 171), (6200, 150, 162), (8300, 150, 162), (10000, 150, 162))
    trace = replay(exe, run, events(*talk, (11800, 274, 189), (14400, 155, 171), 15700,
                                    (16300, 155, 162), 17500))
    assert "rb leto.hsq" in trace and "rb jess.hsq" in trace
    frame(run, 15700, "8513c0f52352a3d6c09d7b64da4d96704e795603cd1290796e3ee4314a04fd72")
    trace = replay(exe, run, events(*talk, (11800, 290, 175), 13400,
                                    (15800, 150, 162), (17600, 150, 171),
                                    (19500, 274, 189), (21500, 287, 175), 22800))
    assert "rb balcon.hsq" in trace
    frame(run, 13400, "0426d9127eefc68c9e5661999d000e8dd67660fd2de37e6a002f24bfdf1feb82")
    # Sound off and the continuous music mode use different SDB commands.
    for y, digest in (
        (162, "086d82dfaff4d99b9085765f4c9a4141b42cbb7efbd97e7887d3a40e4ee0fc2c"),
        (179, "792d4d214345e00a8a7c334792c9ba3c7bf6a69301df374b9f59c84ca53e33fa"),
    ):
        replay(exe, run, events(*GLOBE, (8200, 150, 195), (9400, 144, y), 10600))
        frame(run, 10600, digest)
    # Rotate the globe, inspect a region, and close the map.
    replay(exe, run, events(*GLOBE, (8100, 163, 70), (9200, 225, 79), 10700,
                            (11000, 150, 195), (11900, 150, 162), 12800))
    frame(run, 10700, "a178eb4a602a83794dbf68448f38284ac82f77d7536a10a145095a7b06807c5f")


def desert(exe, run):
    trace = replay(exe, run, events(*load(4), (14800, 274, 189), (17300, 150, 179),
                                    21200, (23400, 150, 179), 25200, (30500, 150, 179), 32700))
    assert "rb dunes2.hsq" in trace
    frame(run, 21200, "b74aff2da6f368861b546743244c62789a4983e698695f67791fe86db711abf8")
    frame(run, 25200, "4b7f0bd9742cd444f36c7131f56c751bcc95918ec66f9a6826ee202d343db4cd")
    frame(run, 32700, "a18f1b07dbeabd022707c21d753d57d8002ed0b0dff097b30aaf868885d114c1")


def production(exe, game, work, raw):
    # With the same clock, vary the date of the emperor's demand.
    for due in (16, 15, 14):
        if due == 16:
            run = prepared_run(game, work, raw, saves.economy)
        else:
            run = prepared_run(game, work, raw, saves.message, due)
        trace = replay(exe, run, events(
            *load(1), 15000, 70500, (75700, 150, 162), (77100, 44, 176),
            (79000, 155, 179), (80600, 140, 171), 83900))
        if due == 14:
            assert "rb death3.hsq" in trace and "rb empr.hsq" in trace
            frame(run, 70500, "5480a6992f518d381b55d5b10a51ebcf492895a40d1e73f7fdea67c86dc40526")
            continue
        ds = saves.decode((run / "dune23s2.sav").read_bytes())[saves.STATE:]
        assert word(ds, 2) == 0x103 and word(ds, 0xBC) == 87
        assert word(ds, 0x1179) == 0x020B and ds[0xC9] == 17 - due
        if due == 15:
            assert word(ds, 0x117B) == 0x060B
        assert word(ds, 0xA0) == 5 and ds[saves.FREMEN + 23] == 61

    run = prepared_run(game, work, raw, saves.communications)
    trace = replay(exe, run, events(
        *load(1), (15600, 155, 171), (17800, 150, 162), 21500, (24000, 150, 162),
        26100, (26800, 150, 187), 28000, (29200, 150, 162), 31000))
    assert "rb comm.hsq" in trace and "rb empr.hsq" in trace and "rb hawa.hsq" in trace
    frame(run, 21500, "53616b821a0764086988ccc95ff026d1b0022a490e3ff74f1c4e022e33ba0a37")
    frame(run, 31000, "098744c7c232ae4aaa24e3f2e353a37ecee3a91421a65e712c7ba89abeb2c972")

    # Assign the sietch's spare ornithopter to the training troop.
    run = prepared_run(game, work, raw, saves.economy)
    prompt = (*load(1), (14500, 274, 165), (16800, 150, 171), (19200, 150, 171))
    replay(exe, run, events(*prompt, (21200, 150, 179), 22400, (23200, 142, 97), 24100,
                            (25000, 180, 110), (27000, 140, 162), 28100))
    frame(run, 24100, "a1f15a4432a7f2e3526237673658c03c1a21a1c88fca9bf7df8a4c637068c32f")
    frame(run, 28100, "2c4fd1b04411200c558c4b82d0dd095e8c79f0c00c786e6068d79ac6d2193cb1")

    # Move the training troop to a neighbouring sietch via the small map.
    run = prepared_run(game, work, raw, saves.economy)
    trace = replay(exe, run, events(
        *prompt, (21300, 150, 187), 22800, (23400, 187, 97), (25100, 155, 163), 26300,
        (31500, 155, 162), (33600, 44, 176), (35400, 155, 179), (36500, 150, 171), 39200))
    assert "wb+ dune23s2.sav" in trace
    frame(run, 22800, "5ae8b27b4bcaa9a3a82961ebb296a8597766233339c6f4706107823843047420")
    frame(run, 26300, "ae613afa3b1fdd932828f8366a53963ff76e2206a873aa3d18ab4bf059bf23f8")
    ds = saves.decode((run / "dune23s2.sav").read_bytes())[saves.STATE:]
    assert ds[0x26C + 9] == 0 and word(ds, saves.FREMEN + 4) == 0x234
    assert ds[saves.FREMEN + 3] == 0x44


def visions(exe, game, work, raw):
    for edit, actor, when, digest in (
        (saves.first_vision, "leto", 22400,
         "53fd9d201ff8bd34da8804245e61ee6eee4749649c81b92f78033f6f5a56c36c"),
        (saves.queued_vision, "hawa", 17600,
         "50d6174db8b36e5c8428efe7fd2efa9fdc28b53222c4a7c45ef90647f83696fb"),
    ):
        run = prepared_run(game, work, raw, edit)
        trace = replay(exe, run, events(*load(1), 14200, when, (when + 4000, 150, 162), when + 7000))
        assert "rb vis.hsq" in trace and f"rb {actor}.hsq" in trace
        frame(run, when, digest)
        assert (run / "frame14200.raw").read_bytes() == (run / f"frame{when + 7000}.raw").read_bytes()


def aftermath(exe, game, work, raw):
    # Stay in the campaign after the first report. The troop facing
    # 45 defenders at site 3 loses the game before the second checkpoint.
    for setup, frames in (
        ((saves.battle, 1, 3), (
            (105000, "1f28c2b992563355f5cc2005f23c83f0acdf965c9268320fb0dc061538dd5a38"),
            (177000, "76ce2ac8808a83306dd0608da6289526cefd82dd3a7b2b03802a058d2553e8ca"),
            (248000, "ab05793d05888e31c43a070bfde2d9c592f377c429c5bc815c955ece72d4a6bc"),
        )),
        ((saves.battle, 45, 3), (
            (105000, "1c6eb469a86eb60d0c94545ab75d025d563af100ae0a6b9e908a07cb54254748"),
        )),
        ((saves.battle, 45, 2), (
            (105000, "52af5ee545fb9f0442a8da4098038b5fdd1bf18198924aea96f40a840c196a77"),
            (177000, "5739448d1a8072a76e10b951ed4031b8b8f1a3f15990cb831867640698d1fabf"),
            (248000, "c98972dbce694a533158497d8f40ccd40350d48dbba3994b5fc4ebb32b5043ee"),
        )),
        ((saves.message, 14), (
            (105000, "efa780d5a87e89b377d168ac001461a973402215d38cecaf094e31ba29373a02"),
            (177000, "4b1be579cb54c633d9a79db836d747cb1ff9368545310d33f1d6851c4d6fcde9"),
            (248000, "395d9da16adc76870619e20b72288ff7b9561268f3cc9fcd873bcd8db59fccf3"),
        )),
    ):
        run = prepared_run(game, work, raw, *setup)
        orders = [(t, 150, 162 if t % 14000 == 0 else 179) for t in range(84000, 247000, 7000)]
        trace = replay(exe, run, events(*load(1), 15000, 70500, (75700, 150, 162),
                                        *orders, *(t for t, _ in frames)))
        if len(frames) == 1:
            assert "rb death3.hsq" in trace and "rb baro.hsq" in trace
            assert "video 0e0a" in trace
        for tick, digest in frames:
            frame(run, tick, digest)
