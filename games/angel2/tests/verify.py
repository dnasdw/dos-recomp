"""Create endgame, story and skill fixtures from a fresh, isolated playthrough."""

import hashlib
import re
import shutil
import tempfile
from concurrent.futures import ThreadPoolExecutor
from itertools import groupby
from pathlib import Path
from struct import pack, pack_into, unpack_from

from common import replay as runner
from common.replay import replay

from . import rules, smoke

# Hash the displayed checkpoint, never embed frames, saves or resource data.
STAGES = {
    ("stage-0", 86000): "b4501f36acf1d4d91f019302edc14536232c0c755bbed913ce42bf66fd23c4ef",
    ("stage-1", 86000): "4f17b52475027b81a6211c6f64b32b1523f041c87c068d4e018d1b939724ccdc",
    ("stage-2", 86000): "4289cba8431bb75570533dbf71bcfa249934d0a78b0c64d2a8cb02219d011d00",
    ("stage-3", 86000): "4289cba8431bb75570533dbf71bcfa249934d0a78b0c64d2a8cb02219d011d00",
    ("stage-4", 86000): "f02a7d5c86cc6fdc4e5846cd3e521eae6277c1733cf80016277ca317cc710769",
    ("stage-5", 86000): "999d1ab9cf22359486146dfadb3a612e51e39ba60ff70179012d60cae1f4361a",
    ("stage-6", 86000): "f0b02cc87c7bef039cba0d6098c89d201cb7211106660a7264548a29f018b6b5",
    ("stage-7", 86000): "8bead370e1b818231b97edd80fd21b4a775b5fb99f186c8aba0c2bdbf0f39856",
    ("stage-8", 86000): "8bff2a3444f83e1e6c77b03091368124f9e9f1924356b835b6128170f87e1c94",
    ("stage-9", 86000): "cac690eadf9ee3ad204238bf01e0f1ef3a94cebdb9dbd49c2f661b64d142764d",
    ("stage-10", 86000): "c877c860ef5e6bef540a10bc5ebb14623ae9752b7426ea63e8ced791302d43bc",
    ("stage-11", 86000): "76818446fd72a1dc3be183f1e17118c6d0ca36b160e402bfb6bdba68820cd428",
    ("stage-12", 86000): "2eb5c9336b90650d48791899b472a29bc8ad876bef58c8c8b82b6052d1ae9825",
    ("stage-13", 86000): "9c79484d01fcc19693fe475282ee493befb6952d8037e06e931a4956dc8eafe8",
    ("stage-14", 86000): "5851ed73ce93dc6227842d0f6a1f4e452458ec4c4e64ebb1ba641bcef57c16a7",
    ("stage-15", 86000): "8bb9663730f3d5ca8fff3fb4b2f8f037a77d5fe9c9b50f6b2cfb96a0f4917349",
    ("stage-16", 86000): "947924cafde25248dcb1483b1ca16a7acda622f49b06946ff85a4e14858bd154",
    ("stage-17", 86000): "ff4226a8f5bc665ba92f35eeb91f1500510179c75e262c2b76eda9f079f673f4",
    ("stage-18", 86000): "56c3077c5bdeba1647ab573e0a925e8ce92f8809944d54cc8200dd70f50d1bd7",
    ("stage-19", 86000): "cc0c8e4d1620f5dedcca9868a9f202a41d323bfa6c022d96f045c5648db9913b",
    ("stage-20", 86000): "cc2d5411bdcac33f715ad43b853857bf628085019a234cb74aa722a70d28d634",
    ("stage-21", 86000): "ae36532d1422d0ba0ec0f611a0a521ad1a6e681e56476cf26127573d3b1384f6",
    ("stage-22", 86000): "270fc841adbdb3b958e59b2f1a5053f0483f1e7678239b3fd798f83919da3d08",
    ("stage-23", 86000): "752fbf76286b97549949fe554f727c771b874307697efa50b742963b591cf369",
    ("stage-24", 86000): "711fa4f3af6929060c344d969637518f2348c64f16eaa5dc48c603c41fb16aff",
    ("stage-25", 86000): "8cbf4a461e9a7376cf0947c49d33bdf25fb25bc75d79b8a81e58c618f5b6764e",
    ("stage-26", 86000): "71761a3cdd62e52e49392c93629a4e1e1d161a8c9580377e1946eb58d4b6a873",
    ("stage-27", 86000): "4d54ebf62c4f7aa8010a2e3eeb73a163cd3c43473d338a37522078f9fb8831f6",
    ("stage-28", 86000): "3efa69b3493f88f951228a5f06bdb65f440767f7910eb843747080b3db7b2f85",
    ("stage-29", 86000): "a57e17e24f76041382b3e1ca3b8ceeb8dbf8453f7600aa8ae3a5c99d32ba3269",
    ("stage-30", 86000): "05cfe0cd976ba07d5b8bfd57a80d661b359f5be82d838e248a4462d55b70d4f4",
    ("stage-31", 86000): "94edc518865c57a2d4d5041cd1aadbe2c034d09afb7ccf914d27a984a15c90a2",
    ("stage-32", 86000): "b061a02ac3c0d2ac9f140a8a94d940a9958c809d2cb93b8c34d5cf696ad41ffe",
    ("stage-33", 86000): "c90772ca4dc089126aacf6ce688f5044b01f254d7ea16c24ff9e6fae62eacd5a",
    ("stage-34", 86000): "04a24533b1d0722bed23e96862e0e975d70f931cffa27e2242b78bd5e3520cc3",
    ("stage-35", 86000): "34263c1633abcb3f0c32596900d0035b42ad144af75307b9d897e1fb1fd09b30",
    ("stage-36", 86000): "63299eeccb74f1ff7d02691fffdeeeb0b8cf41a783a73f9bac5803c24ccab6f5",
    ("stage-37", 86000): "c4b60c3285993d0018d099e4f9c370d94d434926ce00d782737f308305109f59",
    ("stage-38", 86000): "d8888ca852440fdf388be5b1758dd9ca09661fcf3948f145aa9ddf65cb11d701",
}
FRAMES = {
    ("counter-8-160", 42000): "71d016e84222769978032ea26e2d5e9ff99df89334042388883f57cc4a3fbce3",
    ("counter-8-160", 50300): "3b76c81171c09e3cb3200eb315480584fc9bb49d9f63b9256df8c64b6414f7ef",
    ("counter-14-160", 42000): "0ba6f9a8ebf54f2bc1cbe7dcbeaf5c57618512ad5355fe4cc505e59a049176c1",
    ("counter-14-160", 50300): "9f4f362a3d2e8637bd2a1f4f24d9a6ee2bd7f94d3ef3d623e830b7cfe177c2e6",
    ("counter-16-160", 42000): "4bca355de544e22a798ebba0ab515d21e510967bdc903f225bfeb1aee2da20f9",
    ("counter-16-160", 50300): "9155410797ec10d89210879192a8207e0754abc8ea30391679e208dcbf8f0ff4",
    ("counter-23-160", 42000): "22fa93a7fea6814a8f8c92f9efd57a97ff960a870b108437cd03c3428308a356",
    ("counter-23-160", 50300): "04dd4585f3786b1ec7b505aedacc0ed5e83b99c3bbbbc3cfdeeed1e9a787d244",
    ("counter-33-160", 42000): "1eedcca327f1c61f6bfd6c7bfb0bb66e32b680a8dec0e7e0847627bdb40d4a82",
    ("counter-33-160", 50300): "9a4142688a6d4487abdf44efc9e9a979309c7dce437cecca995a387e76948af5",
    ("promote-793-203", 42000): "6dfc220477882c821ecd44e9171b7f0983baff653ac5cfa40ec0426b551647dc",
    ("promote-793-203", 45400): "9e83fc0420332a26402a44a4f4ce0cbb2c672c175889947a29bbd8b2132f9d5e",
    ("promote-793-203", 54000): "85380a6cd8e2aa9b8ef4ef12ed45b2dddf53cd7226258f12f2dec31464e75124",
    ("promote-794-203", 42000): "1f349e03d2ad700a0131815a0d843c73be85deab09c95503369a461daaa0ffcf",
    ("promote-794-203", 45400): "fae44efd1a502fc16071d1a488ea80c8edec70dfcc51ff1637e6275327a3509d",
    ("promote-794-203", 54000): "330a17455e5d033823682ce8929f316c0e6ddf113cd20eed5e9919137f5e3f2f",
    ("promote-794-258", 42000): "1f349e03d2ad700a0131815a0d843c73be85deab09c95503369a461daaa0ffcf",
    ("promote-794-258", 45400): "343ebcd67b3083aa07f251103af11e3389bdc042a1361872ffedbcf48f70b638",
    ("promote-794-258", 54000): "4292e65ccb641010e876e0ce9be76b6b27b1e6c421c2915ac10be0db6e6580c8",
    ("promote-794-316", 42000): "1f349e03d2ad700a0131815a0d843c73be85deab09c95503369a461daaa0ffcf",
    ("promote-794-316", 45400): "516a71fefdd1339749a5dcda89698eaf00fd0e94a8d49e9526fbc65971050e0d",
    ("promote-794-316", 54000): "91ff877b0eb3ecf64626ac785f09a90a89e691d70883e0834abc0e1d623366be",
    ("class-19", 26500): "e08d3ad041c6166e7f6772b61690c969366b3bdedfa84beb6c7e5ef38b924e0f",
    ("class-19", 37000): "c8fd7c146367f0924a382302619f5205d381a6b48dcfaa081db70e6d9950af14",
    ("class-19", 42300): "98d99f3e8ec5305b7a1b8a48fad5c2ff3d4f150c3f753af0925e9bb49eca72dc",
    ("greater-fire", 26500): "064ee31e822434a01996c7ac11e2f3531592ad5621d4d0ea8edfc5c1cba56fc4",
    ("greater-fire", 37000): "4188cf4f54ee076400de0bb841cb4fd1950f7c4bae71f7dbd4821aecab04212a",
    ("greater-fire", 42300): "d96dfd642a446cc26252a7a9ad193075fa29664b4ce386016951dc4351daadf6",
    ("greater-lightning", 26500): "80e912e3355d0c47a604bef1d4ac813e3db2db9c45e6451cfb11e9d6ff4b6d86",
    ("greater-lightning", 37000): "d3cd97bff206ce19909f28d87c89ce8df2a0f37f35eec6d6b0f65ca77a5315bf",
    ("greater-lightning", 42300): "eabe7664ac8259540f69af653157fc209cacf079d79cfbb729fae5883d3ae5f9",
    ("greater-ice", 26500): "1a9c83c830dbf2fbe834261b4387337db7a9beb0f83ad9003583587f2f46151d",
    ("greater-ice", 37000): "63f7aeb300db920506f196e42d7918ace5690d74cf0e0c94249256f8763c80c5",
    ("greater-ice", 42300): "03bd6b9a32124baaf4fc689eb5c6340bc5a11e11dfa864e98ad9f2f71a9ae2e7",
    ("weaken", 26500): "bf556c0c6ee72c84a1941bc5b386dae5591beac6b2bb4fd80fa857ed6c2303d1",
    ("weaken", 37000): "e89f6a0a7df0b1057693d101b51f5589edaf561750e1cbc22f433cf369ba3f1c",
    ("weaken", 42300): "aecf1d56c602d1df948d7361a6ec257c1de07644ed461edb845cab22729125ce",
    ("counter-6-3", 42000): "b2cbd3c9ea461c287fe9496b6129d805619a2917754aba1bfb2f6022c868225b",
    ("counter-6-3", 50300): "e051d2bcb8ee11f6fd2f6430af8145a79ae285627d0bd68e039d11792bc23b19",
    ("counter-6-4", 42000): "c07c72c93951ae784b16ba8e03b7add83274766b9ff22cb52e6965dde0bee2cf",
    ("counter-6-4", 50300): "54e1f3cdc395326983088eafb2149f7731d6bf309f260eb7f539ad139c5afcf6",
    ("counter-2-160", 42000): "7ab9acef990a598c476b786831c60e3b5978e41eeb0ad5551b1b4da9068ca1c4",
    ("counter-2-160", 50300): "c6bc41afe24a5b635d868c9dd0f5dd902e1311fd030a791dfc9390d3ce3e77aa",
    ("counter-7-160", 42000): "0e3dc6adb526a1df52000badd28a106925a12fd9245daa7c5d4da9d04b061ce4",
    ("counter-7-160", 50300): "06e862d8070a51eb75f73cd5babc4fcdc5ec216de73ee0145b131939e4db48e7",
    ("counter-12-160", 42000): "bca8d8dc8084148242adb53a2258da82f03ed9d7404572ff8963d60b926cc1e6",
    ("counter-12-160", 50300): "dbbd63aba01aa7945f220a0be0eb45343d2901d011a368cc4deb6790d86b71ed",
    ("counter-1-160", 42000): "500b1c7284c8fe63e0493670bd45c2285116df00dff9ed56257dcce61209b745",
    ("counter-1-160", 50300): "86234e9146a7d043c37eb924681049eb7ca6d51a8369f54411b336863ef9f64c",
    ("counter-9-160", 42000): "26f9898b54b8bbc5319b458735f258a8d2dbaff7a099d287ef9e6415b2eb1018",
    ("counter-9-160", 50300): "c28b0c83f72d1055aa5ce1f52b024bf4b0f739465500e32900fab7a58f53079a",
    ("duel-38", 32400): "2e2d561cb9557a39a258f0858969567bda8c27e38878c9b20d36e880aba0ba21",
    ("duel-38", 41500): "67dbbb324616c7b71965e1bde81389f6b33cbd8ddb3d1dab7d10220a0be53392",
    ("duel-39", 32400): "4f571e550fd8b4fd0c9bad83a691ef4c6079b34b5cfe612999c1fe034b24389f",
    ("duel-39", 41500): "58461119ebed72b30c437a3e786eccb38d1ca1d5598267dba1d0ab0b1e5f8da5",
    ("duel-39", 48000): "608b474655ad23c5f13afef536817642bb5d82b7835be89c44b3d1edd98f1647",
    ("both", 21000): "bdc041720ea98f2e299063a5ecca910e1f5ae0924f76c91f0a2c8008b7ecfa95",
    ("only-25", 17000): "70c0ce9460dec41c3fcac1dca562d1d6260d1b1f97ba97d17c6142f6e8a556f1",
    ("only-25", 41000): "727085d5c2b7eb8cb51ace43c6647e154fd239a09033ca0402b8fab3e6cef6c3",
    ("only-26", 17000): "e3a72428cb59b536335c2c504a7d1bb51d9991ef40aae10bdd7f2a2be4d8655e",
    ("only-26", 41000): "2cc9a11e1b854045594af81293cd088ed9d4e8b1a493da2cc8fbb74dcca6ba97",
    ("annihilate", 22000): "6cb9e6cea7b3f294f11ddc0305f18728c59e8fbbbae75aa6d0b31006bb7992a4",
    ("board", 22000): "26b61fce7920f6e7a68743bf254144e9603d5bd87779c8ca4f0e59bc956550ce",
    ("board", 26500): "a3af2cbe86b8831011c3e67df0085be4cfbbd7dd60d9b34aa18d39e881253f55",
    ("board", 50500): "dd355493b1989b442513a79bf5c03787475c2285a7ea5b466e0a896f82c950e4",
    ("boss-108", 193000): "656a606e5a4c798702e6c3a6438d70f2d69cf0071fd900eaddf332fa82556486",
    ("boss-108", 238000): "c28db6d6c524ee03a9269b64d855dfcfea6ff78bf848f804faac77c7af60595e",
    ("boss-108", 28000): "eb641d03b0cb4ef8bf808abdb53e1c58699bf6b08c5821eb31f7e69a5b03be81",
    ("boss-108", 281000): "fb7dd77246fb63c07bdb5164cf32bd4af717b28fc2ee438d94113c3e6bfe528e",
    ("boss-108", 49000): "7c1b35cf662b03c5672ffe9fbe087b00a366f5389c5cfa437e6f158774aef27d",
    ("boss-108", 85000): "33822a6cbcf392512edff5ab05f9d7b3ee3f3614445896c2acd810fa0f9ce60f",
    ("boss-109", 28000): "eb641d03b0cb4ef8bf808abdb53e1c58699bf6b08c5821eb31f7e69a5b03be81",
    ("boss-109", 36000): "f8aa749dabeb587c96a159d326a09084a9934555e441d43fe6dff7aa988e3a61",
    ("boss-109", 43000): "c6c9b7aee08c3a1975d2578b53a8cd509a1b464a23812dc255c608677288f6a3",
    ("cemetery", 184000): "2b69e9c2fa08a731910b1f4f39c4a910575938b0f7a526557f18927c57c7aff8",
    ("cemetery", 29000): "5b00cc951c95fdf76fa896dbb7de42eb9bc6606ae97e7c1f966069268afff58a",
    ("cemetery", 47000): "4bc2fe3ee8573c2dfa891e127037a3007a0093dee404d3f1b1e571574db56ad8",
    ("cemetery", 71000): "52559b850232587898d56b91f3c90797a42493ed031583cd6e5d696244e6569e",
    ("checkpoint", 23200): "76c09a85d8e78c3d65b0aeafd7882d9de4e53f1dae9e9bdddd24deac925d3bfe",
    ("checkpoint", 27000): "cba71e74ff8f5744302e3ce9760ada45632b1f47566905a1624df57cdb07a4dc",
    ("direct", 21000): "e3839290f0032fd106937f0e3b683664067d70626a6007010e279e446d8f32b6",
    ("direct", 51000): "d6c12996ba765cbe33e50255cddf9396b6373a2630a3e74aa72b9756c4cb5166",
    ("direct", 80800): "e74babf62d1bf684804ad244af4f48341139bc8587a765d6cf60fe0c07ed4ca4",
    ("dragon-100", 21000): "59f19c4061f7fa42185433a55a1fe0ce3eaabb619a9cf44d6dfeabf132417ff9",
    ("dragon-99", 19600): "37971952d54da0a6259bfa971936bd8fe0743cb2404691e88cceff0d45c16a82",
    ("dragon-99", 30700): "ea9517a21f1fcd10edf73ef9fb15798ca9491b4e407be085900b9b60eb9f7395",
    ("dragon-99", 41800): "ef4909375c0f3069ec91b6b7f6fc772a55727122dd0fa92b256787d29764538a",
    ("dragon-99", 63600): "46d9195e5fc5fafc052460e3debf44ac8ada11a49b7a2747ef22fa77386657ef",
    ("dragon-99", 80100): "168e588135783713ff8dff54535b860dad556cb09d19096525627f7d4431c23d",
    ("fire", 26500): "5f328a62e07a99944c679e6e6ad7252217ea20fd24eb3079f68069b5343c0e9f",
    ("fire", 37000): "ba49fb0aef0ceb62971b7fba3033d5d69b0573535cc742f3c09117ba2b8222ff",
    ("fire", 42300): "969ce9df468489e4ca15022890fd654507c1243594d105770e9f1ee2b102e17f",
    ("heal", 26500): "8f09ca181a3488941f75d738ea789ff3bbba24059f7cdc7fbfddd3b770728ba3",
    ("heal", 37000): "6db0bf570e8630b7fc28185d50beec6a75a642cb10371e3546533a13cd4306bb",
    ("heal", 42300): "12957368647b26f4e76e40757f3d5af6da66a1c27f94ed6d2a0fa909f833c291",
    ("ice", 26500): "5f328a62e07a99944c679e6e6ad7252217ea20fd24eb3079f68069b5343c0e9f",
    ("ice", 37000): "ff963c2a937f652ccf368ec344378d38c471fe205c7bc710d44ce99094b92396",
    ("ice", 42300): "58cf3588197caad9c0cdf8bfce2f4419286e8e415f5977d8702de993770de2e7",
    ("lightning", 26500): "5f328a62e07a99944c679e6e6ad7252217ea20fd24eb3079f68069b5343c0e9f",
    ("lightning", 37000): "fac2ac8e07646baff589fc46529886734a12404913da509cd6c03938af7dc3ef",
    ("lightning", 42300): "1603983b4df6ae595c951e202f2677cec34c2a6a4e823aa6e90de9a49f5d91e5",
    ("loss", 22000): "0ef0e201a296a22392ddacfff2b1903e15c32c4bcfcd26b4907c62c8e309c936",
    ("resume", 46000): "c89e00c651681e815deb06cf0db17b27b671ede2c4d6c19084a71b8217006122",
    ("resume", 76300): "e74babf62d1bf684804ad244af4f48341139bc8587a765d6cf60fe0c07ed4ca4",
    ("short", 22000): "be17e25d09a31e2459099b4c96b5662204a9384fb0cab2d9f57f975e2d32e922",
}


def expect(got, expected, test):
    if got != expected:
        raise RuntimeError(f"{test}: got {got!r}, expected {expected!r}")


def word(data, at):
    return unpack_from("<H", data, at)[0]


def put(data, at, value):
    pack_into("<H", data, at, value)


class Save:
    """WAR slots for the version checked by extract.py, overlay 29 at 18801h."""

    def __init__(self, src):
        end = word(src, 0)
        expect(len(src), end + 18, "WAR size")
        self.header = bytearray(src[:50])
        self.body = bytearray()
        # The DOS writer leaves 18 bytes *after* the end of the coded stream.
        values = iter(v ^ src[2 + i % 16] for i, v in enumerate(src[50:end]))
        for v in values:
            if v >= 0xC0:
                self.body.extend([next(values)] * (v & 63))
            else:
                self.body.append(v)
        expect(len(self.body), 11972, "decoded WAR length")

    def encode(self):
        out = self.header.copy()
        for value, group in groupby(self.body):
            count = sum(1 for _ in group)
            while count:
                size = min(63, count)
                if size > 1 or value >= 0xC0:
                    out.append(0xC0 | size)
                out.append(value)
                count -= size
        put(out, 0, len(out))
        for i in range(50, len(out)):
            out[i] ^= out[2 + (i - 50) % 16]
        out.extend(bytes(18))
        expect(Save(out).body, self.body, "WAR round trip")
        return out

    def stage(self):
        return unpack_from("<HH", self.header, 26)

    def scenario(self, stage, side=2):
        pack_into("<HH", self.header, 26, stage, 2)
        self.clear(side)

    def clear(self, side=None):
        for i in range(2500):
            if side is None or self.body[2508 + i] == side:
                self.body[8 + i] = self.body[2508 + i] = 0

    def unit(self, pos, side, uid, hp=None):
        self.body[8 + pos] = uid
        self.body[2508 + pos] = side
        if hp is not None:
            put(self.body, 7808 + 24 * (uid + 60 * (side - 1)), hp)

    def caster(self, pos, job):
        self.unit(pos, 1, 0, 160)
        put(self.body, 5158, job)
        put(self.body, 7810, 605)


def copy_assets(assets, name):
    run = assets.parent / name
    run.mkdir()
    for path in [*assets.glob("*.SWF"), assets / "SET.TXT"]:
        shutil.copyfile(path, run / path.name)
    return run


class Replay:
    def __init__(self, base, name, seed):
        self.exe, assets = base
        self.run = copy_assets(assets, name)
        self.save = Save(seed)
        self.events = []
        self.esc(5200)
        self.click(11200, 549, 104)
        self.click(13400, 230, 110)

    def click(self, t, x, y):
        self.events.extend([(t - 180, "m", x, y, 0), (t, "m", x, y, 1), (t + 150, "m", x, y, 0)])

    def esc(self, t):
        self.events.extend([(t, "k", 0, 0, 1), (t + 100, "k", 0, 0, 129)])

    def dialogue(self, t, count):
        for i in range(count):
            self.click(t + 550 * i, 310, 286)

    def intermission(self, t):
        # The three colour choices displayed by this version of PLAY.COM.
        for i in range(3):
            self.click(t + 2400 * i, 540, 78)
        self.click(t + 7500, 322, 270)

    def cast(self, menu_y, x, y):
        self.click(22700, 220, 178)
        self.click(25200, 468, 255)
        self.click(27000, 468, menu_y)
        # Move off the scrolling margin as soon as the menu closes.
        self.events.append((27151, "m", x, y, 0))
        self.click(28900, x, y)

    def save_slot(self, t):
        self.esc(t)
        self.click(t + 1100, 483, 277)
        self.click(t + 3100, 275, 230)

    def play(self, frames, modules=(), *, saved=None, expected=FRAMES):
        name = self.run.name
        (self.run / "WAR0.TST").write_bytes(self.save.encode())
        for t in frames:
            self.events.append((t, "f", 0, 0, t))
        events = "".join(" ".join(map(str, e)) + "\n" for e in sorted(self.events))
        log = replay(self.exe, self.run, events, timeout=100)
        expect(
            [int(n) for n in re.findall(r"^\d+ load (\d+)$", log, re.MULTILINE)],
            [0, 1, 23, 29, *modules],
            name,
        )
        if log.count("rb WAR0.TST ") < 2:
            raise RuntimeError(f"{name}: slot was not loaded")
        for t in frames:
            data = (self.run / f"frame{t}.raw").read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            print(name, t, digest, flush=True)
            expect(digest, expected[name, t], f"{name} frame {t}")
        if saved:
            expect(log.count("wb+ WAR4.TST "), 1, name)
            raw = (self.run / "WAR4.TST").read_bytes()
            expect(Save(raw).stage(), saved, name)
            return raw


def skill(base, seed, name, role, y, expected):
    r = Replay(base, name, seed)
    s = r.save
    s.scenario(0, None)
    s.caster(1277, role)
    s.unit(1278, 1, 1, 30)
    s.unit(1275, 2, 44, 170)
    r.cast(y, 260 if role == 30 else 140, 178)
    r.save_slot(37300)
    after = Save(r.play([26500, 37000, 42300], saved=(0, 2))).body
    # The camera and scratch space change. Check every other byte through
    # the status tables, including non-target units and the action bit.
    own, ally, enemy, xp, ice = expected
    wanted = s.body.copy()
    for offset, value in [(7808, own), (7832, ally), (10304, enemy), (7810, xp)]:
        put(wanted, offset, value)
    wanted[1285] |= 128
    wanted[11529] = ice
    if name == "greater-ice":
        # The frozen enemy moves one row down. Check both occupancy planes.
        for plane in (8, 2508):
            wanted[plane + 1325] = wanted[plane + 1275]
            wanted[plane + 1275] = 0
    elif name == "weaken":
        put(wanted, 10320, 0x8003)
    diff = [(i, wanted[i], after[i]) for i in range(8, 11600) if wanted[i] != after[i]]
    expect(diff[:10], [], name)
    return f"{name}: caster {own}, ally {ally}, enemy {enemy}, XP {xp}, freeze {ice}"


def attack(base, seed, name, job, hp, target_hp):
    # Attack the adjacent soldier from the same square with the same RNG.
    r = Replay(base, name, seed)
    r.save.scenario(0, None)
    r.save.caster(1277, job)
    put(r.save.body, 7808, hp)
    r.save.unit(1278, 1, 1, 30)
    r.save.unit(1227, 2, 44, target_hp)
    r.click(22700, 220, 178)
    r.click(25200, 468, 232)
    r.click(27900, 220, 130)
    return r


def counterattack(base, seed, job, hp, remaining, enemy_hp, enemy_xp):
    # At 3 HP the commander falls. At 4 HP the same blow leaves 1 HP.
    # For the healthy party vary only the attacker's class.
    name = f"counter-{job}-{hp}"
    r = attack(base, seed, name, job, hp, 130)
    if remaining == 0:
        r.dialogue(43300, 10)
        r.play([42000, 50300], modules=(21,))
        return f"{name}: commander lost, colour prompt"
    r.save_slot(43000)
    after = Save(r.play([42000, 50300], saved=(0, 2))).body
    expect(unpack_from("<HH", after, 7808), (remaining, 611), name)
    expect(unpack_from("<HH", after, 10304), (enemy_hp, enemy_xp), name)
    expect((after[1285], after[1235]), (128, 44), name)
    return f"{name}: attacker {remaining} HP, defender {enemy_hp} HP"


def promotion(base, seed, xp, x, job, final_xp):
    # This attack earns six XP. The last point opens the three class choices.
    name = f"promote-{xp}-{x}"
    r = attack(base, seed, name, 6, 160, 130)
    put(r.save.body, 7810, xp)
    r.click(43500, x, 179)
    r.save_slot(47400)
    after = Save(r.play([42000, 45400, 54000], saved=(0, 2))).body
    expect(word(after, 5158), job, name)
    expect(unpack_from("<HH", after, 7808), (157, final_xp), name)
    expect(unpack_from("<HH", after, 10304), (91, 108), name)
    expect((after[1285], after[1235]), (128, 44), name)
    return f"{name}: class {job}, {final_xp} XP"


def melee(base, seed, hp):
    # At 38 HP the final enemy falls. At 39 he survives and counters.
    r = attack(base, seed, f"duel-{hp}", 6, 160, hp)
    if hp == 38:
        r.play([32400, 41500])
        return "38 HP soldier defeated, victory dialogue"
    r.save_slot(43000)
    after = Save(r.play([32400, 41500, 48000], saved=(0, 2))).body
    expect(unpack_from("<HH", after, 7808), (157, 611), "counterattack HP and XP")
    expect(unpack_from("<HH", after, 10304), (1, 108), "surviving soldier HP and XP")
    expect((after[1285], after[1235]), (128, 44), "spent attacker and defender")
    return "39 HP soldier survives and counters"


def commanders(base, seed, present):
    # SAY 108 mentions both commanders. Overlay 29 at 125f4h returns
    # victory as soon as either one is missing. Keep the DOS behaviour.
    name = "both" if len(present) == 2 else f"only-{present[0]}"
    r = Replay(base, name, seed)
    r.save.scenario(5)
    for unit in present:
        r.save.unit(1227 + 2 * (unit - 25), 2, unit)
    if name == "both":
        r.play([21000])
    else:
        r.dialogue(18600, 40)
        r.play([17000, 41000])
    return f"{name}: " + ("battle continues" if name == "both" else "victory prompt")


def airship(base, seed, name, pos, enemy):
    r = Replay(base, name, seed)
    r.save.scenario(9)
    if pos is not None:
        r.save.unit(pos, 1, 9)
    if enemy:
        r.save.unit(1481, 2, 40)
    if name == "board":
        r.dialogue(18500, 15)
        r.click(29000, 475, 230)
        r.intermission(33500)
        r.play([22000, 26500, 50500], (21, 27, 29))
    else:
        r.play([22000])
    return f"{name}: escort {pos}, enemy present {enemy}"


def dragon(base, seed, hp):
    r = Replay(base, f"dragon-{hp}", seed)
    r.save.scenario(20)
    r.save.unit(1229, 2, 28, hp)
    if hp == 99:
        r.dialogue(18400, 105)
        r.play([19600, 30700, 41800, 63600, 80100])
    else:
        r.play([21000])
    return f"dragon-{hp}: " + (
        "battle continues" if hp == 100 else "four story segments and victory prompt"
    )


def finale(base, seed):
    # Compare declining the between-battle save with accepting it and
    # restarting from the special turn-1000 slot.
    r = Replay(base, "direct", seed)
    r.save.scenario(36)
    r.click(21300, 475, 230)
    r.intermission(25300)
    r.click(42700, 580, 45)
    r.dialogue(50000, 40)
    r.save_slot(75800)
    direct = r.play([21000, 51000, 80800], (21, 27, 29), saved=(37, 1))

    r = Replay(base, "checkpoint", seed)
    r.save.scenario(36)
    r.click(21300, 475, 208)
    r.click(23900, 270, 230)
    checkpoint = r.play([23200, 27000], (21,), saved=(36, 1000))
    r = Replay(base, "resume", checkpoint)
    r.intermission(19000)
    r.click(38000, 580, 45)
    r.dialogue(45500, 40)
    r.save_slot(71300)
    resumed = r.play([46000, 76300], (21, 27, 29), saved=(37, 1))
    expect(Save(direct).body == Save(resumed).body, True, "stage 37 after resume")

    for hp in (109, 108):
        r = Replay(base, f"boss-{hp}", resumed)
        s = r.save
        expect((s.body[8 + 573], s.body[2508 + 573]), (56, 2), "boss position")
        s.clear()
        pack_into("<4H", s.body, 0, 20, 8, 24, 11)
        s.caster(574, 6)
        s.unit(575, 1, 1)
        s.unit(573, 2, 56, hp)
        r.cast(207, 180, 88)
        if hp == 109:
            r.save_slot(38000)
            after = Save(r.play([28000, 36000, 43000], saved=(37, 1)))
            expect(word(after.body, 7808 + 24 * 116), 1, "boss survives")
        else:
            r.intermission(38000)
            r.dialogue(49000, 60)
            r.esc(88000)
            r.dialogue(91000, 78)
            r.esc(140000)
            r.dialogue(204000, 29)
            r.click(224000, 580, 45)
            r.dialogue(232000, 72)
            r.save_slot(276000)
            cemetery = r.play(
                [28000, 49000, 85000, 193000, 238000, 281000],
                (21, 25, 33, 35, 27, 29),
                saved=(38, 1),
            )

    r = Replay(base, "cemetery", cemetery)
    s = r.save
    expect((word(s.body, 5158), word(s.body, 7810)), (6, 614), "class and XP across ending")
    s.clear()
    pack_into("<4H", s.body, 0, 23, 22, 27, 25)
    s.unit(1277, 1, 0)
    s.unit(1278, 1, 1)
    s.unit(1275, 2, 45, 1)
    r.cast(207, 140, 178)
    r.dialogue(35400, 34)
    r.intermission(56600)
    r.play([29000, 47000, 71000, 184000], (21, 46))
    return "direct and resumed stage 37 match, boss 109 survives at 1, 108 reaches stage 38 and The End"


def report(out):
    # A BMP header makes the unchanged BGRX capture viewable in a browser.
    groups = {
        "过关条件": [
            ("both", 21000, "两名首领都在场，战斗继续"),
            ("only-25", 41000, "仅剩 25 号首领，出现过关存档提示"),
            ("only-26", 41000, "仅剩 26 号首领，也出现过关存档提示"),
            ("short", 22000, "多莉还差一格，敌军仍在"),
            ("board", 22000, "多莉到达登船区域"),
            ("annihilate", 22000, "多莉还差一格，敌军全灭也可登船"),
            ("loss", 22000, "多莉缺席，战斗失败"),
            ("board", 50500, "登船后进入救援苏兰达的剧情"),
            ("dragon-100", 21000, "妖龙剩 100 点生命，战斗继续"),
            ("dragon-99", 41800, "妖龙剩 99 点生命，触发龙王对白"),
            ("dragon-99", 80100, "龙塔剧情结束，出现存档提示"),
        ],
        "初级技能": [
            ("fire", 37000, "炎暴使敌方生命从 170 降到 140"),
            ("lightning", 37000, "落雷使敌方生命从 170 降到 120"),
            ("ice", 37000, "冰雪使目标冻结，生命仍为 170"),
            ("heal", 37000, "回复使施法者和友军分别恢复 45、60 点生命"),
        ],
        "终战与结局": [
            ("resume", 46000, "从关间存档恢复，进入究极女神战"),
            ("boss-109", 36000, "首领起始生命 109，战后存档中剩 1 点"),
            ("boss-108", 49000, "首领起始生命 108，施放同一技能后进入结局"),
            ("boss-108", 85000, "角色战绩"),
            ("boss-108", 193000, "战后尾声"),
            ("boss-108", 238000, "玛姬的墓园"),
            ("cemetery", 47000, "墓园最后一名敌人被击败后的对白"),
            ("cemetery", 71000, "工作人员名单"),
            ("cemetery", 184000, "The End"),
        ],
    }
    page = [
        """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>天使帝国 II · 回归记录</title><style>
    body{max-width:1280px;margin:auto;padding:24px;font:16px/1.6 system-ui;color:#1c3044}
    section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,360px),1fr));gap:20px}
    img{width:100%;display:block;margin-bottom:8px}figure{margin:0}a{color:#146456}
    </style><h1>天使帝国 II · 回归通过</h1>
    <p>所有场景使用测试存档。点击截图查看原图，点击记录查看回放日志。</p>
    <a href="rules.csv">胜负对照</a> · <a href="effects.csv">技能对照</a> ·
    <a href="passed.txt">版本哈希与结果</a>"""
    ]
    for title, items in groups.items():
        page.append(f"<h2>{title}</h2><section>")
        for name, t, label in items:
            stem = f"{name}/frame{t}"
            pixels = (out / f"{stem}.raw").read_bytes()
            header = pack("<2sIII", b"BM", 54 + len(pixels), 0, 54)
            header += pack("<IiiHH", 40, 640, -350, 1, 32) + bytes(24)
            (out / f"{stem}.bmp").write_bytes(header + pixels)
            page.append(
                f'<figure><a href="{stem}.bmp"><img src="{stem}.bmp" alt="{label}"></a>'
                f'{label} · <a href="{name}/trace.txt">记录</a></figure>'
            )
        page.append("</section>")
    (out / "index.html").write_text("".join(page) + "</html>", encoding="utf-8")


def check(exe: Path, game: Path, work: Path):
    driver = exe.with_name("angel2_rules" + exe.suffix)
    out = Path(tempfile.mkdtemp(prefix="verify-", dir=work))
    print(f"Evidence: {out}", flush=True)
    run = smoke.check(exe, game, out, fresh=True)
    base = (exe, run)
    seed = (run / "WAR4.TST").read_bytes()
    expect(Save(seed).stage(), (0, 1), "fresh seed")
    results = [hashlib.sha256(exe.read_bytes()).hexdigest()]
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = [
            pool.submit(finale, base, seed),
            pool.submit(rules.check, driver, game, out),
        ]
        jobs.extend(pool.submit(melee, base, seed, hp) for hp in (38, 39))
        # Class, starting HP, remaining HP, defender HP and defender XP.
        for args in (
            (6, 3, 0, None, None), (6, 4, 1, 92, 108),
            (1, 160, 160, 41, 109), (2, 160, 160, 62, 109),
            (7, 160, 160, 33, 109), (9, 160, 160, 65, 109),
            (8, 160, 159, 69, 108), (12, 160, 159, 88, 108),
            (14, 160, 160, 49, 109), (16, 160, 160, 57, 109),
            (23, 160, 160, 67, 108), (33, 160, 160, 41, 109),
        ):
            jobs.append(pool.submit(counterattack, base, seed, *args))
        for args in ((793, 203, 6, 799), (794, 203, 11, 0), (794, 258, 32, 0), (794, 316, 31, 0)):
            jobs.append(pool.submit(promotion, base, seed, *args))
        jobs.extend(pool.submit(commanders, base, seed, ids) for ids in [(25, 26), (25,), (26,)])
        for args in [
            ("fire", 6, 207, (160, 30, 140, 614, 0)),
            ("lightning", 6, 233, (160, 30, 120, 614, 0)),
            ("ice", 6, 255, (160, 30, 170, 614, 1)),
            ("heal", 30, 230, (205, 90, 170, 616, 0)),
            ("class-19", 19, 207, (160, 30, 150, 610, 0)),
            ("greater-fire", 11, 207, (160, 30, 116, 619, 0)),
            ("greater-lightning", 32, 207, (160, 30, 80, 619, 0)),
            ("greater-ice", 31, 207, (160, 30, 170, 619, 1)),
            ("weaken", 5, 233, (160, 30, 170, 617, 0)),
        ]:
            jobs.append(pool.submit(skill, base, seed, *args))
        for args in [
            ("short", 934, True),
            ("board", 933, True),
            ("annihilate", 934, False),
            ("loss", None, True),
        ]:
            jobs.append(pool.submit(airship, base, seed, *args))
        jobs.extend(pool.submit(dragon, base, seed, hp) for hp in (99, 100))
        for job in jobs:
            results.append(job.result())
    results.append(rules.check_effects(game, out, lambda path: Save(path.read_bytes()).body))
    results.append(
        f"{len(FRAMES)} verified frames in {len({name for name, _ in FRAMES})} save scenarios"
    )
    if runner.coverage_dir is not None:
        extended(base, seed)
        results.append(f"{len(STAGES)} stage replays and two GO child selections verified")
    report(out)
    (out / "passed.txt").write_text("\n".join(results) + "\n")
    print(*results, sep="\n")
    print(f"Verified in {out}")


def extended(base, seed):
    # Give GO an explicit child selection for the two overlays outside
    # the normal campaign sample. The parent and resource path stay live.
    exe, assets = base
    for child, time, digest in (
        (37, 50000, "79def0e1543215ca32689514b9b1ef0db3981165deb80adba8a354b716e6306b"),
        (44, 2000, "ffbb435f344427b19dd2465e5b5888df1ada1d33201fcfede56e24d69410014c"),
    ):
        run = copy_assets(assets, f"child-{child}")
        events = f"0 e 0 0 {child}\n"
        for t in range(2000, 51500, 1500):
            if t == time:
                events += f"{t} f 0 0 {t}\n"
            events += f"{t} k 0 0 28\n{t + 80} k 0 0 156\n"
        trace = replay(exe, run, events)
        assert f"frame {time} module {child} " in trace
        assert hashlib.sha256((run / f"frame{time}.raw").read_bytes()).hexdigest() == digest

    # Keep the opening terrain, remove enemies and change the stage
    # predicate. Check the resulting child chain as well as the final frame.
    # 42, 43 and 49 are predicate probes in rules.py. Keep those
    # artificial IDs out of the campaign transition tests.
    transitions = {
        (21, 25, 27): (0, 10, 12, 19, 22, 28, 30),
        (21, 27, 29): (1, 2, 3, 5, 8, 11),
        (21, 27): (4, 9, 13, 14, 15, 16, 18, 21, 31, 32, 33, 35, 36),
        (): (6, 17, 20, 23, 24, 25, 26, 27, 34),
        (21, 25, 27, 29): (7, 29),
        (21, 25, 33): (37,),
        (21, 46): (38,),
    }
    chains = {stage: modules for modules, stages in transitions.items() for stage in stages}

    def play_stage(stage):
        r = Replay(base, f"stage-{stage}", seed)
        r.save.scenario(stage)
        r.dialogue(18500, 38)
        r.click(40600, 475, 230)
        r.intermission(44800)
        r.dialogue(57000, 36)
        r.esc(80500)
        r.play([86000], chains[stage], expected=STAGES)

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(play_stage, range(39)))
