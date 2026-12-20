"""SHA-256 of reviewed 640x480 native frames. Frame keys are replay milliseconds."""

CHECKPOINTS = {
    "alliance-1": {
        95500: "f3f41b358c496788c016f22a1b60342ad62a08d73c74a0ec54a8193f186ddf8f",
    },
    "alliance-4800": {
        95500: "c51155ca74c32128edcd9e0098a3ed8244fea2cb89c63ba86c121c5a251443d9",
    },
    "appointment": {
        39100: "e53311a68d80f1b5254e4e197aa602f84959c16565d1aaf11e252775c99bdf59",
    },
    "audience": {
        39100: "70a595008e6addab4cf91ccff699004bfde54057effb018aa9bcc76c6343d25a",
    },
    "buy": {
        55000: "a5ef35e868e79d88cf7775e40b7f157f1bbb352b56a0b7657bfd5a1df0e352ff",
    },
    "capture": {
        484000: "e14a56293ccd6dba5fdc67b55155d4505e048a54881ad4ced00118f7188adae8",
        493000: "0d3ae5d795139c05fd084ef8b62ad524dc650642ea945ea0645a238c901ec18a",
        535000: "c34c684697c2ac0fa94a431a864e02fa49e2f7710f7f6ec905190f0e002957f3",
    },
    "castles": {
        35400: "8b5037b59f6bce7cab49f5066cf64aa277536425978be13d0a1979d8633b23c0",
    },
    "cede": {
        33200: "63b43033dbea2e953b8405e212cc40cf12f29d84cce9075e2aec56157fe5c614",
    },
    "corps": {
        35400: "b03b6f4997a3436259dc3ce59c47cc83e8e56a97c041a45abcbc75348d76f400",
    },
    "daughter": {
        543000: "9e327cfdf9d7c2001c55a12583ba365998a29e9f374a6e20f4c876f54b0f1eaf",
    },
    "detail-0": {
        42900: "e5c50b8e9f4d5c156c9e0ad07707ca0984239359891cab91576aa9ac2a177144",
    },
    "detail-1": {
        42900: "22bd71072529e76ba7e1b65c21270dd1c658feccfe181d73dd9317f95d3704f1",
    },
    "detail-2": {
        42900: "00e12fd716f93186d6b76af742144bf7eb17eb021958ed33cf7237fe10e1054b",
    },
    "detail-3": {
        42900: "560fbdc5d2c91de4888008799621e2e2aa93d6608f08c005bdfe59c8997a03ee",
    },
    "detail-4": {
        42900: "b56a14688958ab4f0db64556a34ff9063e8d2b26052710fadd4d161761af7f50",
    },
    "diplomacy": {
        33200: "3f73fbc0d3cf6b1334dce88dc0ec0a357d16d639cebb3389528efeb7bc9701dd",
    },
    "distribute": {
        39100: "f69762c76fbade06845011878ab849cade2fe9d70387312bdc43ac0b13de9c63",
    },
    "education": {
        46700: "a5481cadc6b122768728ed1e87eeb41651119969f5248e48c19184054619838e",
    },
    "enemy": {
        80000: "6dbf0d9a01f283c9a4f2f7bc6010de47703b423df3816c100a30d7fd569bb4f2",
    },
    "exile": {
        39100: "29d6d6963c13ba9e97953edcbc75f6a4ac4c73d8d49224f0a4db606854acba42",
    },
    "field-cancel": {
        73000: "1a924ed6462a204cfe4126f02a9f372465b51c53d893806f618e5152d45166f5",
    },
    "forces": {
        73000: "d7e27b2de080c6ad4ab2e84cc66c7235e8f27f36917853b6e4ebbef82b436450",
    },
    "formation": {
        33200: "fd7b5be4944057eae7e8ad00dbcf52eaf50bc79b0444e18ae3379d405f7377b4",
    },
    "gold-0": {
        46900: "56526070fdc250bd0048edc554d4ce0b9e4b7ddd5b7b61574507f9f16e72dd34",
    },
    "gold-1": {
        46900: "31fe694cd03f9f6951fca12972526f39ff2f930f32dce76d490a430c4f22b150",
    },
    "gold-199": {
        46900: "eab0552511e7479b76b3d94e7715f3f6c19679c3e9469600b08674364f5e98a7",
    },
    "gold-200": {
        46900: "eab0552511e7479b76b3d94e7715f3f6c19679c3e9469600b08674364f5e98a7",
    },
    "gold-201": {
        46900: "efb625d1701dce2efa49973823899e39d7e33b4d8770484a1b35c216a8033630",
    },
    "harvest": {
        263000: "24cd02c32ad99a78cea077d63b9de41040e04688c32167149048923d2dca5db3",
    },
    "invite": {
        33200: "eb5bb9ecccef6ace1fc7565edc0ec727719437bf6fadfa8ea75b6d45094825b7",
    },
    "levy": {
        33200: "9e2d3642a0ba7363309889212ec9d99d2092b0e82a7ee1cf68369c898f43d54d",
    },
    "loyalty": {
        66500: "df53b03ad8187e42f1178c722665bc58afd93977826b9e0a216b08843bc48b6a",
    },
    "map-110": {
        28000: "13dddf4cf0ac573b481d4f982e3014a32d96ed7dc0372c0a4d939c3caacfac07",
    },
    "map-143": {
        28000: "13dddf4cf0ac573b481d4f982e3014a32d96ed7dc0372c0a4d939c3caacfac07",
    },
    "map-175": {
        28000: "56ebcc870867d455ad13015c9f29d9885e73655993e50c34282e08563bd95b5c",
    },
    "map-239": {
        28000: "a8b2df6d64994c064320a1aebfdeb3af36b83b9c0a84a99e4085645f40058d33",
    },
    "marriage": {
        30500: "de3f1cb2752507e2ba487662e03001310d9defb47cc56fafec792352f666c75b",
    },
    "meeting": {
        46700: "2847e1086fa5eb3396916233ced264e27178f89258a1441ca7583f4092e29a52",
    },
    "merge": {
        46700: "f392a9244711fe2f98cf158bb44cf8e4c93829a9566e2dce8f4be5d2a0cd8af5",
    },
    "move": {
        88500: "b3a122926f9722cace452deaac5a53ee599197ba0f5a0a7dc8af9ccb44499088",
    },
    "nanbu-169-125": {
        30500: "8b383c51c6b0003f26955946aad89ab2461d79cb2d00bfe35d20185c425309e5",
    },
    "nanbu-39-93": {
        30500: "47d4bc6018f5a638872a42d39e2b7471a2fab84487ce70dbeaaeaa9aa8eb025c",
    },
    "nanbu-72-189": {
        30500: "de3f1cb2752507e2ba487662e03001310d9defb47cc56fafec792352f666c75b",
    },
    "nanbu-72-93": {
        30500: "89dfc5bdb72eb7b3cf2561e44ab218430abd1a7c923cddcb74e5ece44daf5010",
    },
    "nanbu-audience": {
        30500: "b17a538dfa5a013537e71a36e2b215f185e788886185ca451be2c77bdba4a579",
    },
    "nanbu-transfer": {
        30500: "eb3685c62eba361227790bca3f54c142153ef37e84854fb713cc4d94551c001d",
    },
    "officers": {
        35400: "560fbdc5d2c91de4888008799621e2e2aa93d6608f08c005bdfe59c8997a03ee",
    },
    "plot": {
        39100: "7abaf2f7d1d4e1f35bd3fa68a35a5238f4137d10d90e5d32e8dbd51928e24a5d",
    },
    "points-4": {
        46900: "d6786da5ff15781e9f651c65f97db13c8ae0da1c1589dafe782f80af893dde72",
    },
    "points-5": {
        46900: "db1aedd52038ac64c5e75823101a03d22bb4e16507b1626e7f42c5ec5cac4139",
    },
    "points-6": {
        46900: "1a09e7e75e6f6323b7cf6f32fece9713229fb262c5bf71c10c2239036a70c492",
    },
    "abdication": {
        30500: "15ac5e50cd6d79a6e2434eb6f8ce441e551ddb6a3586ede642025514a255ee89",
    },
    "rally": {
        83500: "a0c1118e4ec9dd6326c434b93891be0891ca8be072940a932d99481e0f753a2b",
    },
    "reassign": {
        39100: "0bab3def8ff272bf28db089fb207f8f9267c089da9671a66eaff3ce478e4afc7",
    },
    "recruit": {
        39100: "230a66ed4fbeddab00fa2ee0d6be4e49afaab92d578b7e010dabdf1d8fbdc3b7",
    },
    "relief": {
        46700: "df3acd64dae3bbd354debf1176f004c8b7021b6d7ee92f414f75e42707bc34dc",
    },
    "rename": {
        39100: "8f6d2c352bb30ac6506f6d6673659990e964279d359d21b01e3811e1391ae29b",
    },
    "retreat": {
        79500: "7bc713bcf687dcaa8d89bde651cf25ce30448ddf8cd749ca4e88762c0a9bcf87",
    },
    "rulers": {
        35400: "61b0c51677f4c94d557495fa7e0422613523aec579306713737df1612c638007",
    },
    "scenario-1560": {
        124000: "bdb0bccb7dc8161ecc3d2feb4deb95b900b2afbb28eead12460a5cb9fd7691f0",
    },
    "scenario-1571": {
        124000: "3bc5ec5d8d334dc0ad468f93e2e59ff870bbb082c250edc774aae97f7090ebfc",
    },
    "season-1": {
        113000: "50152f8debec54c2fece921815b6442cd15fe620bcbf9cbbc2c4bfab9721de05",
    },
    "season-2": {
        178000: "13c96beea934d29948c89a76e9054879e620a7905f3b55ca354a3b07802bb866",
    },
    "season-3": {
        178000: "21fabd3459505b4a847b9ab41333bcbb761cd5f5bd87cde2107586e2016afd25",
    },
    "sell": {
        55000: "894d019d489114c8bd3c0a7caed18917c40a548bb05c940d51afc36614956d57",
    },
    "skill-74": {
        79500: "50eb3662f5f9f0015a81d515709f042ca5f4b5f6e19e67bc0e3248fefd13d32f",
    },
    "skill-96": {
        79500: "e4b9725b14e218806c253ab7d448d7ca7255bf3c297bc3eb7ba4248ff38ff977",
    },
    "spy": {
        58000: "f653bdf1a34d928e4158b1b1c442891ec942c25df7811685ef7017459c32f878",
    },
    "start-1560": {
        150000: "3896a14df93773702f91bfb1681afd2c284c19b43b7ccc6516601297795685ca",
    },
    "start-1571": {
        150000: "d927ada8db3116556b018d083eb0de297050060f9e01dca01a639ae39e5deb50",
    },
    "titles": {
        35400: "0f84d42ccc3d0b78e0aa5d9f0e07c0c63a33596a3ca9a2c03e33d66eeff92a84",
    },
    "town-25-125": {
        30500: "0f202f0a15a5c0855f472e7880f8d1ac9e6dff4a1eece160a16abf7a4d6fd769",
    },
    "town-25-189": {
        30500: "b17a538dfa5a013537e71a36e2b215f185e788886185ca451be2c77bdba4a579",
    },
    "town-55-189": {
        30500: "eb3685c62eba361227790bca3f54c142153ef37e84854fb713cc4d94551c001d",
    },
    "trade-item": {
        33200: "f3d6eb4aed3aa0b265b3f575bb9c24e4816af0bc5966f1953d39970878d2b0df",
    },
    "trade-refusal": {
        46700: "8588ce1a17ff10bd65fb40a4a6458a6da2c6ca08574c6dae152041a775990238",
    },
    "trade-short": {
        52800: "e04d283e13306fbeabc10b4b2041190ea0d40a6055ad225ac7af2a437dacc6fb",
    },
    "train": {
        39100: "8ccca1a509fea294e0ecebba986cf8906f5b925378894b397afeb1c47b52081f",
    },
    "transport": {
        33200: "b7e81936aedc7a6e1f14511304704a792d290b92badcb89b773bdc1660eb8797",
    },
    "treasures": {
        35400: "b56a14688958ab4f0db64556a34ff9063e8d2b26052710fadd4d161761af7f50",
    },
    "unified": {
        47100: "d7cede11f6d4c59d1b7da81ac88b81b6aa297b81eecaef3c76a2d59b293df4e8",
        52000: "a3f18fb92ff2e022abbfb90b4f6b07e2ec05e432f51120b5aa12318c6494bc2e",
        82000: "24e563a651b42dbf2a009db4122bc421f6e8cb93e6ba1d3307643d2741e8f5ae",
        185000: "185231eb3a22fd0936ee5e239df740ccfbcaee1bbfc064c25a6a65cf98b68eef",
        235000: "97e9c7cafe5e470eec07998053f82629050005391676b5c878c0dd1b7ec723e3",
        300000: "aee5d2b478aaa42133483a39cfbf91144d12acb96f6b5021acb4e8c94845cf8c",
    },
    "unit": {
        79500: "816472f91a57decc5cedeeb90aff26f7ad5d227c3f9e0bdf68a35352bf7dfc0b",
    },
    "vacant": {
        39000: "c7c5a499947ac9fdf3685d04167cda3b69b89b211b3497aa011e01a6879e3662",
        47500: "e35e8e16e34fee04d7e7fd73e9cb28ca80dcdce0ce61b854d88fdeab513c8147",
        52000: "1deb31b7a829f9a84ee9b770b14815d707de737f0b574c680f747f1f2cd29bfa",
        80000: "1deb31b7a829f9a84ee9b770b14815d707de737f0b574c680f747f1f2cd29bfa",
    },
    "spring-1543-362": {
        647000: "ab81ba4b2e6882cc2aad10dbb34caf73bfcb005a01d641bc95ac172ae9d478d7",
        860000: "70ebfe83336ab9b6032245f38edc408bdbe671318afd8420fc455e148cf85add",
        1120000: "dc212db71cd55ed24855c4126d2788f854221faa7c44f7b04b162f359fc0d131",
        1315000: "dc212db71cd55ed24855c4126d2788f854221faa7c44f7b04b162f359fc0d131",
    },
    "spring-1543-280": {
        647000: "3f6704a2fe50b57b33ed81082b5e5380f9543398f498449824961b98252a72ae",
        860000: "f55f3f5899853fb7163eaf34af34e1d762633a27b929e338fab4db8812f6e49a",
        1120000: "8e34c103cc9f7ecf44199d8c06dcf79e4e842fcd8fba8ca99995188747cfd4c5",
        1315000: "0c26b6ae08ac9966a934788837ebe7d83c5e8156f215d1edab0dc241698e9a1e",
    },
    "spring-1553-362": {
        647000: "8c9e812612aa879c1244cc25cc4ca4b70a04f8bc6b8bef35bb37b1343b46b04b",
        860000: "8c9e812612aa879c1244cc25cc4ca4b70a04f8bc6b8bef35bb37b1343b46b04b",
        1120000: "8c9e812612aa879c1244cc25cc4ca4b70a04f8bc6b8bef35bb37b1343b46b04b",
        1315000: "8c9e812612aa879c1244cc25cc4ca4b70a04f8bc6b8bef35bb37b1343b46b04b",
    },
    "winter-1534": {
        245000: "e7218f4118ddbaf1394a07019465d0719bc6e0eea7b0520d9bbe7aa1578f456b",
        414000: "e7218f4118ddbaf1394a07019465d0719bc6e0eea7b0520d9bbe7aa1578f456b",
        513000: "d674f93025e9532788a491a404b364129415d2c9e8df0a02617c5eed327ce780",
    },
    "winter-1539": {
        245000: "c1178fc90cba84c2f3a7c31f1e67cb307ebba8ba11006aa0941529e35ec60869",
        414000: "aa01646511b59de631a0d832c2cc0ed6cca28167ce6b18b762b7523060ff2026",
        513000: "aa01646511b59de631a0d832c2cc0ed6cca28167ce6b18b762b7523060ff2026",
    },
    "winter-1542": {
        539000: "4974af9314f04c0440d7f48c281b591c489b4f4cbde576bddfb994823ef9b6a0",
        546000: "2aaa2882e7e7889698d4bbccbb123e289a2bc686b9296c06d4da2afbf651b019",
        583000: "17152d4ba72a622d4a50d9b56f89e6e32754291dd2324698bcb37ed12995edc0",
    },
    "winter-1552": {
        539000: "b3c339fdc0cceaa134df339d42204b08fa5a5385255daaa0b372d54a4c42107b",
        546000: "d1f0bdbe819022b82eb73bf9aabeed147e5818f3c1cd2f0d0070884be1f114ff",
        583000: "d1f0bdbe819022b82eb73bf9aabeed147e5818f3c1cd2f0d0070884be1f114ff",
    },
}
