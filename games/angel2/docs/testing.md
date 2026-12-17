# Regression tests

[Game README](../README.md) · [Build instructions](../../../docs/build.md)

Run from the repository root after installing the [prerequisites](../../../README.md#build).

```powershell
$env:UV_PROJECT_ENVIRONMENT = ".work/venv-windows"
$game = Read-Host "Original game directory"
uv run --locked build.py angel2 --game "$game" --verify
```

## Replays

Use `--test` for a short replay against isolated copies of the resources and available saves. It verifies seven frames, the intro, the first battle, unit information, sound output and saving and reloading the fifth slot. It fixes the sound setting to Y13 in the copy.

The full `--verify` run includes the short replay with empty save slots. It constructs 42 scenarios from fresh saves and checks 105 additional frames, module transitions and selected save fields. The program runs from a separate directory for each scenario. The suite never writes to the source installation.

| Scenario | Checks |
| --- | --- |
| Two commanders | Both present keeps the battle active. Removing either one triggers victory and the save prompt. This matches the DOS routine despite the wording of objective 108. |
| Airship | The escort reaches the boarding boundary, misses it by one tile, wins by defeating all enemies, or is lost. The boarding route continues to the rescue story. |
| Dragon Tower | 100 HP keeps the fight active. At 99 HP the story advances through four dialogue segments to the victory prompt. |
| Melee | Attack the adjacent soldier in stage 0. At 38 HP he falls and the victory dialogue opens. At 39 HP he counters with 1 HP left. The fifth slot records 157 HP and 611 XP for the attacker. |
| Counterattack | Against a 130 HP soldier, start the commander at 3 HP or 4 HP. The fatal counter opens the defeat dialogue and colour prompt. The surviving commander has 1 HP in the fifth slot. Ten more replays vary the healthy attacker's class and check both HP and XP totals. |
| Skills | Fire and lightning deal 30 and 50 damage in the first battle fixture. Ice freezes the target. Healing restores 45 and 60 HP to two allies. Five more casts vary the class, including advanced fire, lightning and ice. The tests check experience, the action flag, the attack penalty and the frozen enemy’s new position in both map layers. |
| Final battle | Proceeding immediately and resuming a between-battle save produce the same decoded save body. The same attack leaves a 109 HP boss at 1 HP and defeats a 108 HP boss. |
| Ending | The winning route reaches the results, epilogue and cemetery. A modified cemetery save resumes with one enemy left. Defeating it leads to the credits and The End. |

## Extended coverage

Add `--coverage` to `--verify` to replay 39 saves with stage IDs 0 through
38. The tests keep the opening terrain, remove enemies and check which
overlays run and what appears at 86 seconds. Several objectives still keep
the battle active. Stage IDs 42, 43 and 49 remain isolated win/loss probes.
Four promotion cases use the same class 6 attack. Starting at 793 XP
leaves 799 XP. At 794 the attack opens a three-way choice. Select each
option separately and verify class 11, 32 or 31 with zero XP in slot five.
The attacker and defender end at 157 and 91 HP in all four runs.

Two additional runs select children 37 and 44 directly at GO's load point.
The frame digests come from native runs.

The promotion and counterattack cases add 100 gameplay blocks, 93 in
module 29 at CS 0960h. Other classes and promotion choices still need
separate combat saves.

The 82 Windows x64 gameplay replays reach 15,094 of 25,313 eligible blocks (59.63%).
The two direct entries add 1,663 blocks. With 11,179 DOS comparison paths,
total coverage is 25,313 of 25,313 (100%). The
[coverage report](../../../docs/build.md#guest-block-coverage) excludes
264 blocks. GO always finds a mouse and enough memory. It cannot find an
EMS driver, so GO and all ten overlays use file-backed resources. In
overlay 46, the loop at 0725h never returns to the jump at 0430h.

## Reading the evidence

Open `index.html` under the printed `.work/angel2/verify-*/` directory. `passed.txt` contains the executable hash and results. Each scenario has an input `WAR0.TST`, a `replay.txt` event list, a `trace.txt` log and 640 × 350 top-down BGRX frames. Cases that save a result also have `WAR4.TST`. To inspect a starting position manually, run the executable inside that scenario directory and load the first slot.

- `rules.csv` compares 348 results across 174 boards for 42 stage IDs. The driver calls the compiled loss and victory routines using the same unit and side maps as the 16-bit code at `1BB7:000C` and `1BB7:0013` in overlay 29. Values 89 and 78 represent yes and no.
- `effects.csv` compares the DOS effect loops with saves written by the native build. Tests supply the chosen targets and effect strengths. Fire uses a known hit count and skips drawing and delays. These comparisons cover four basic skills and a separate boss hit.

The frame hashes record reviewed Windows output. Only the comparisons above use the original DOS routines as references. Some scenarios reuse the first battle's terrain while changing stage IDs and unit state. Coverage excludes a complete campaign playthrough, all skill ranks and exhaustive random outcomes.

## Browser replay

After [building the web version](platforms.md#webassembly), run the following commands from the repository root in PowerShell.

```powershell
$env:UV_PROJECT_ENVIRONMENT = ".work/venv-windows"
$run = uv run --locked python -B -m games.angel2.tests.web
uv run --locked python -m http.server 8001 --bind 127.0.0.1 --directory "$run"
```

Open [the local test page](http://127.0.0.1:8001/) and look for `PASS`. The page runs the desktop input sequence against a copy of the JS, WASM and data files, forces Y13 in memory and compares the seven frame hashes and the fifth-slot save with desktop results. It also checks sound counters and the read-back trace. It never mounts persistent storage. To check persistence separately, use the normal game page with a fresh browser profile, save, reload the page and load the slot.

## Platform checks

These are the checks performed during the SDL3 port. The desktop results include the 7 smoke frames, 49 scenario frames, 348 original DOS outcome comparisons and 5 skill effect comparisons.

| Target | Checked | Limits |
| --- | --- | --- |
| Linux x86-64 | Ubuntu WSL2, Clang, full desktop suite with lowercase resource names, WSLg window and fullscreen, Xvfb keyboard and mouse through difficulty selection | No native Linux hardware test |
| Windows x64 | Clang-cl and the full desktop suite | Headless regression after replacing the Win32 host |
| WebAssembly | Emscripten 7.0.1, Edge, mouse and touch through difficulty selection, browser replay, exact fifth-slot bytes restored after a reload | No Safari or Firefox run |
| Android | ARM64 and x86-64 APK, API 35 x86-64 emulator, landscape, AAudio startup, taps, long press, battle, save and reload after app replacement | No ARM64 device run |
| macOS arm64 | Full desktop suite on Apple Silicon | No Intel Mac run |
| iOS arm64 | iPhone 16 simulator on iOS 27.2, landscape startup and title menu, 70 injected SDL touch events in a test copy through difficulty selection, battle and unit details, unsigned device build | No hardware, signing, native gestures, playback, save/load, iPad or iOS 15 runtime test |

Xcode 27.3 warned that the landscape-only device build does not declare all orientations for iPad multitasking. The simulator test covered a single iPhone scene.

Audio checks cover the mixer counters or device startup. They do not assess sound quality by ear.
