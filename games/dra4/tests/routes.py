"""Fixed paths through town maps, replayed from the first notebook."""

# Each row gives the script, map number, hold time, sequence and final frame.
# None keeps the original notebook intact. Coordinate triples hold a mouse
# button. Two direction letters hold both arrow keys for the same interval.
WALKS = (
    ("drg.mes", 9, 1200, (
        "Enter", "D", "U", "Enter", "UL",
        "UL", "LD", "RD", "R", "L",
        "Enter", "UR", "U", "L",
    ), 109000, "588e22a0432cd55e652b604db116673061969477db6a9bee8346cbac4d4cb4aa"),
    ("dwr.mes", 10, 1200, (
        (185, 127, 1), (434, 151, 2), (144, 73, 1), (75, 152, 2), (474, 245, 1),
        (178, 183, 2), (206, 249, 1), (488, 77, 2), (174, 56, 2), (474, 119, 1),
        (149, 129, 2), (386, 272, 2), (109, 266, 2), (408, 149, 1),
    ), 109000, "9ec846b5fbe296ff63a5719e0709dbb37b131f16533ce8b8a47ccef2f0d03d93"),
    ("tori_r.mes", 2, 1200, (
        "UL", "RD", "L", "R", "UL",
        "Enter", "LD", "Enter", "UL", "U",
        "L", "U", "UR", "R",
    ), 109000, "c9c82afd2ad269333e35615adc3fc7a2d9c20f3e9144c5b4798a443d19b67712"),
    ("dwr_r.mes", 10, 1200, (
        "Enter", "D", "U", "Enter", "UL",
        "UL", "LD", "RD", "R", "L",
        "Enter", "UR", "U", "L",
    ), 109000, "7c4f00c35465a9076db9990e79eeb53d4aa0ba902b8d823af2dfd2ced89627b6"),
    ("yuri.mes", None, 1450, (
        "U", "RD", "U", (174, 223, 2), (366, 237, 2),
        (47, 290, 2), "UR", (254, 47, 2), (186, 258, 2), (292, 262, 2),
        "UL", (46, 328, 2), "D", "RD",
    ), 63500, "96015cdd3a73e076831f29ba8af35d513ae1b0a3b2907070b9b195281621d356"),
    ("yuri.mes", None, 1450, (
        "D", "LD", (220, 149, 2), (162, 52, 2), "UR",
        (37, 54, 2), "U", (190, 65, 2), (615, 147, 2), (564, 112, 2),
        (42, 246, 2), "L", "R", "RD",
    ), 63500, "e01d43c25a6b0bb4f800fd23d468bb6f9ecb34c0424e88a816e4429da7cd9eec"),
    ("yuri.mes", None, 1450, (
        (620, 107, 2), "LD", "Enter", (363, 131, 2), "R",
        (239, 245, 2), (469, 47, 2), "D", "U", "Enter",
        "RD", "L", "UR", (370, 315, 2),
    ), 63500, "780feed8f3215b287488141871c78c9fade74c3321d96f572b07666cc649b975"),
    ("yuri.mes", None, 1450, (
        "U", "U", "L", "UR", "R",
        "LD", "UL", "L", (496, 34, 2), (164, 35, 2),
        "LD", "LD", (24, 135, 2), (444, 81, 2),
    ), 63500, "71344206d1338857d676d084df7fc9ee20520683712efce3bc809ec13989f9e7"),
    ("yuri.mes", None, 1200, (
        (233, 64, 1), (556, 255, 2), (513, 70, 1), (322, 210, 1), (191, 118, 2),
        (251, 193, 2), (342, 69, 2), (488, 175, 2), (241, 243, 2), (520, 112, 2),
        (150, 81, 2), (424, 245, 1), (333, 125, 1), (316, 230, 2),
    ), 62000, "904d61ad57e2b9b2795eb960f355c8917de08d2645e2b22455bc6f7b508ba33a"),
)


def walk(start, hold, steps):
    codes = {"U": 72, "D": 80, "L": 75, "R": 77}
    for i, step in enumerate(steps):
        t = start + i * (hold + 260)
        if isinstance(step, tuple):
            x, y, button = step
            yield t, "mouse", x, y, button
            yield t + hold, "mouse", x, y, 0
        else:
            keys = [28] if step == "Enter" else [codes[k] for k in step]
            for key in keys:
                yield t, "key", key
                yield t + hold, "key", key + 128
