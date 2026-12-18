"""Keyboard shortcuts and menu choices from a loaded battle."""

# Set 1 make codes, as read by the DOS keyboard handler.
KEYS = {
    "tab-rest": 15,
    "tab-attack": 15,
    "k-twice": 37,
    "k-arrows": 37,
    "f4-arrows": 62,
    "f4-exit": 62,
    "move-w": 17,
    "f3": 61,
    "f2": 60,
    "e-arrows": 18,
    "m": 50,
    "escape-fourth": 1,
    "ctrl": 29,
    "caps": 58,
    "f1": 59,
    "tab": 15,
    "end": 79,
}


def press(r, t, code, duration):
    r.events.extend([(t, "k", 0, 0, code), (t + duration, "k", 0, 0, code | 128)])


def order(r, action):
    if action == "move-w":
        r.click(29500, 220, 178)
        r.click(31700, 468, 207)
    press(r, 35500, KEYS[action], 880)
    if action in ("f2", "f3"):
        r.dialogue(39500, 12)
    elif action in ("tab-rest", "tab-attack", "f4-exit", "escape-fourth"):
        y = {"tab-rest": 203, "tab-attack": 225, "f4-exit": 203, "escape-fourth": 247}
        r.click(39700, 460, y[action])
        r.click(42100, 220, 178)
    elif action.endswith("-arrows"):
        for i, code in enumerate((72, 80, 75, 77, 28, 1)):
            press(r, 39100 + i * 1050, code, 290)
    elif action == "k-twice":
        press(r, 41200, KEYS[action], 440)
    else:
        for t in range(39500, 45500, 1350):
            r.click(t, 228, 168, 2)
        r.save_slot(49500)
        return [38100]

    for t in range(61000, 69000, 1460):
        r.click(t, 228, 168, 2)
    r.save_slot(84500)
    return [44500, 73000]
