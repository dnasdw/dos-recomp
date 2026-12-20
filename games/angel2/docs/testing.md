# Regression tests

[Game README](../README.md) · [Build instructions](../../../docs/build.md)

Run the [Windows launcher](../../../README.md#build) from the repository root.

```powershell
$game = Read-Host "Original game directory"
.\build.cmd angel2 --game "$game" --verify
```

## Replays

Use `--test` for a short replay against isolated copies of the resources and available saves. It verifies seven frames, the intro, the first battle, unit information, sound output and saving and reloading the fifth slot. It fixes the sound setting to Y13 in the copy.

The full `--verify` run includes the short replay with empty save slots.
It checks 371 frames across 187 save scenarios, plus the chapter tests
below. Each replay runs in a separate directory. The suite never writes to
the source installation.

The `angel2_mouse` check runs the battle cursor routine at `0960:FB38` with
SDL's dummy video driver. It checks queued motion, clicks, the first move
after repositioning, fractional window scaling and loss of mouse focus.
This exercises the SDL event path that scripted DOS input bypasses.

| Scenario | Checks |
| --- | --- |
| Two commanders | Both present keeps the battle active. Removing either one triggers victory and the save prompt. This matches the DOS routine despite the wording of objective 108. |
| Airship | The escort reaches the boarding boundary, misses it by one tile, wins by defeating all enemies, or is lost. The boarding route continues to the rescue story. |
| Dragon Tower | 100 HP keeps the fight active. At 99 HP the story advances through four dialogue segments to the victory prompt. |
| Map objectives | Stages 23, 24 and 27 advance at tiles 524, 1030 and 616. The adjacent tiles 525, 1031 and 615 keep the battle active. An enemy remains alive in each case. The winning cases write a turn-1000 save. |
| Rest and movement | Rest at 160 HP restores 39 HP. Starting at 220, 221 and 222 HP gives 259, 260 and 260 HP. After resting or moving west, the last allied unit ends the turn. Check the enemy's move, both occupancy maps and the new turn number in slot five. |
| Battle options | Read the victory and defeat conditions, toggle all five options and check the five bytes in the saved game. |
| Movement and attack order | Move west before attacking north. Class 15 can also attack first, then stay or move two tiles west. Both choices leave the enemy at 46 HP and the attacker at 611 XP. |
| Archery | From two tiles away, classes 12, 20 and 21 leave a 170 HP target at 118, 138 and 98 HP. Move first, then attack at close range, end the action or cancel. Check positions, action flags, HP and XP. |
| Cancel and quit | Cancel six targeting attempts, a move and a quit prompt. Also undo a move after stepping west and cancel an attack beyond the unit's range. Verify the saved board, unit records, options and status tables remain unchanged. Confirming quit returns to the launcher without saving. |
| Keyboard orders | Exercise 17 shortcuts and menu sequences. Check the enemy's route, both allies' HP and XP, unchanged boards after cancellation and the return to PLAY.COM on F4 confirmation. |
| Enemy turns | In 30 saves, vary the enemy's class, starting tile and status. Check both units' positions, HP and XP when control returns. Against classes 6 and 31, the frozen commander regains control on turn 4 or 5 instead of turn 3. Three more saves vary the commander's class against enemy class 20. A separate battle checks all eight units on a crowded board. |
| Timed effects | A one-turn effect at offset 14 consumes an attack without changing either unit's HP. Offset 22 allows a counterattack. Check offsets 20 and 22 again after the turn changes, when the duration reaches zero. |
| Melee | Attack the adjacent soldier in stage 0. At 38 HP he falls and the victory dialogue opens. At 39 HP he counters with 1 HP left. The fifth slot records 157 HP and 611 XP for the attacker. |
| Counterattack | Against a 130 HP soldier, start the commander at 3 HP or 4 HP. The fatal counter opens the defeat dialogue and colour prompt. The surviving commander has 1 HP in the fifth slot. Ten more replays vary the healthy attacker's class and check both HP and XP totals. |
| Skills | Fire and lightning deal 30 and 50 damage in the first battle fixture. Ice freezes the target. Healing restores 45 and 60 HP to two allies. Further cases cover advanced spells, single-target healing, poison, attack bonuses and penalties, and long-range movement. Check XP, status, action flags and both map layers. |
| Skill ranks | Check classes 11, 31 and 32 at 1,199 and 1,200 XP and class 19 at 1,059 and 1,060 XP. Class 32 deals 90 and 110 damage across the threshold. Class 31 displaces and freezes the target on both sides. Also test classes 19, 31 and 32 at 101 XP. |
| Prayer | Start class 4 at 1,180 XP. Select each promotion in turn. The ally changes to class 22, 28, 20 or 24 with zero XP. Starting the ally at 50 XP leaves the class unchanged at 62 XP. Check a click outside the choices and a group with five allies. |
| Group effects | Put five enemies in a cross. Lightning deals 50 damage at the centre and 35 to the four neighbours. Check 50 and 51 HP at the centre and 34, 35 and 36 HP outside, including removal of defeated units and XP per kill. A sixth enemy keeps the battle open. Greater ice moves and freezes all five targets. Group healing checks seven allies, including five that start at 1 or 170 HP and cap at 180. |
| Spell range | Place eleven enemies up to four tiles from the centre, counting horizontal and vertical steps. Four lightning ranks deal 50, 60, 90 and 110 damage at the centre. Only the fourth deals damage four tiles away (30 HP). For ice, a class 36 unit at the centre resists the spell and only the two adjacent enemies freeze. |
| Terrain | Use both class 34 commands on an occupied tile and an empty tile. Confirm the action, save and check movement, both occupancy maps and the four neighbouring terrain cells. The two commands write through separate branches at `0960:77F1` and `0960:77F8`. |
| Final battle | Proceeding immediately and resuming a between-battle save produce the same decoded save body. The same attack leaves a 109 HP boss at 1 HP and defeats a 108 HP boss. |
| Ending | The winning route reaches the results, epilogue and cemetery. A modified cemetery save resumes with one enemy left. Defeating it leads to the credits and The End. |

## Victory saves

The regular suite completes stages 0, 5, 6, 19, 20, 24 and 25 from prepared
positions. Each victory writes a turn-1000 save in the fifth slot. A new
process loads those exact bytes through the first slot, including the
18-byte trailer. It plays through the intermission, checks the next map,
then saves turn 1 and checks the stage and unit count. The two routes to
stage 26 also reload that turn-1 save, rest the party with F1 and check
the 12 units on turn 2.

Three more tests load the first turn of stage 20 with the allies marked
as having acted. The dragon hits the lone commander for 90 HP on tile
828 or 1079. With the original party, the commander and one ally drop
from 180 to 90 HP, the other ally keeps 320 HP and the dragon keeps
2,400 HP. All three cases check the turn-2 save.

On stage 0, skipping the victory save and four deployment menu sequences
produce the same decoded turn-1 save as the default route. The window
tests check the stored coordinates after dragging the dialog and the
colour after selecting or cancelling a palette entry.

## Extended coverage

### Longer Windows x64 replays

Each run loads the game-written checkpoint and issues F1 ten times at 63-second intervals. The suite checks the board at 214, 402 and 652 seconds. The other four starts tested after stages 4, 9, 15 and 20 produced no additional blocks. Which formations survive still depends on the earlier deployments.

The 352 normal replays reached **18,074 of 25,347 eligible blocks (71.31%)**, up 4 from 18,070. 2 special entries reached 1,744 blocks. The DOS comparisons covered all 25,347 eligible blocks. The union was 100%. Exclusions remained at 264.

Save-based verification is **Complete**. Both builds passed the [long replay survey](../../../docs/build.md#long-replay-survey) checks.

### Earlier results

The coverage run expands the chapter tests to 35 victories. Stages 21,
37 and 38 skip the prompt at `0960:4A81` in overlay 29. The finale already
covers stage 36. The route from 20 passes through 21 to 22, and stage 9
leads to 11 before 10. All 35 turn-1 saves are then loaded in fresh
processes for the enemy phase. Of those runs, 32 write a later turn.
Stages 18 and 31 return to PLAY.COM. Two alternate positions with class
11 allies at 290 HP survive to turn 2. The stage 20 checkpoint records
an attack in progress. Its completion after resting remains unverified.
The regular suite covers its completion with action flags set before
loading. A separate opening replay checks the turn-2 dialogue on stage 0.

Seven further variants mark the party as having acted on the new map.
They check turns 19 and 20 on stage 4, a blocked arrival tile on stage 11,
turn 5 on stage 17 and the reinforcement on stage 27, including a blocked
tile and the preceding turn. Overlay 29 calls `1D8A:0F67` at `0960:4E08`
to check reinforcements on stages 4, 11 and 27.

On turn 15 of stage 27 the routine scans enemy IDs 30 through 39.
With nine slots taken, unit 39 arrives and has 400 HP on turn 16. With
all ten in use, the original unit 39 keeps 170 HP. Both boards have 24
units, so the test checks the unit's tile and XP as well. Three endgame
replays rest the original party of stage 37, reload the one-HP boss save
and rest before attacking the last cemetery enemy. The latter two saves
show the enemies recovering to 111 and 70 HP respectively.

The same run replays 39 saves with stage IDs 0 through 38. The tests
keep the opening terrain, remove enemies and check which
overlays run and what appears at 86 seconds. Several objectives still keep
the battle active. Stage IDs 42, 43 and 49 remain isolated win/loss probes.
Four promotion cases use the same class 6 attack. Starting at 793 XP
leaves 799 XP. At 794 the attack opens a three-way choice. Select each
option separately and verify class 11, 32 or 31 with zero XP in slot five.
The attacker and defender end at 157 and 91 HP in all four runs.

Two additional runs select children 37 and 44 directly at GO's load point.
The frame digests come from native runs.

On Windows x64 with the [verified DOS revision](recompilation.md#input-and-loader),
350 gameplay replays reach 18,070 of 25,347 eligible blocks (71.29%).
The two direct entries reach 1,744 blocks, adding 1,644 distinct blocks.
With 11,202 DOS comparison paths (97,333 visits), total coverage is
25,347 of 25,347 (100%). The regular build wrote 189 fifth-slot saves.
Each matched the corresponding coverage build save byte for byte. The
[coverage report](../../../docs/build.md#guest-block-coverage) excludes
264 blocks. GO always finds a mouse and enough memory. It cannot find an
EMS driver, so GO and all ten overlays use file-backed resources. In
overlay 46, the loop at 0725h never returns to the jump at 0430h.

The first 14 additional saves and the audio fix increased gameplay coverage
by 380 blocks. The next 27 enemy turns and five skill and movement cases
added 833 blocks in battle overlay 29, including 240 at `1AA7` and 184 at
`0960`. Twelve more saves for movement, targeting and quitting added 147
blocks, including all 19 remaining launcher blocks. Twelve group and terrain
cases add 38 blocks in overlay 29. Of these, 15 cover lightning at `2076`,
healing at `204E` and ice at `1FD4`. The other 23 cover terrain commands.

The 35 victory and reload pairs added 234 blocks. Keyboard orders,
timed effects, the crowded board, three low-XP casts, deployment and
dialog controls added another 474. Higher skill ranks, Prayer and three
boss classes added 313. The enemy phases exposed a missing stage 26
attack on both routes. At `1AA7:1074` the DOS code passes CC3Bh in AX to
`0960:CADE`. The battle overlay enables pcrecomp's `register_thunks` so
discovery follows the decoded load and far call to `CALL AX / RETF`.
The skill tables still supply the other actions. All 34 newly discovered
blocks are reached through the game menus and independently compared
with DOS.

Enemy phases, reinforcements, endgame turns, archery, cancellations and
spell range added 538 blocks, including those 34. Changing the target
of the class 20 enemy added another 19. At `1AA7:0B0B` the AI reads the
timer. With the same timer sequence, the class check at `1AA7:0B1D`
selects `2015:0008` for class 18. That commander keeps 160 HP. Classes
17 and 19 each finish at 115 HP. In all three cases the enemy moves
from tile 1227 to 1275 and the player regains control on turn 3.

### Remaining gameplay gaps

Of the 7,277 blocks outside the gameplay replays, 1,797 are in battle
overlay 29. Another 2,732 are spread across overlays 21, 23, 25, 27,
33, 35 and 46, including shared startup, sound and display routines.
Overlays 37 and 44 account for 2,748 gameplay gaps. The launcher's
low-memory branch to 44 at
`0200:00BF` requires BX below 8A73h. The host provides 98C3h before the
player can load a save.

Stage 37 and overlay 37 use different selectors. Overlay 29 writes 27
to the next overlay field at `1D8A:0EAF` and 37 to the stage field at
`1D8A:0EB5`. The code at `0960:00AE` reads those fields separately.
The direct writes to the overlay field in this image select 0, 21, 25,
27, 33 or 46. None selects 37. The direct test of overlay 37 remains
separate from the campaign replays.

Six gaps remain in the stage logic at `29 1D8A`. Offset `02F7` needs
stage 42, outside the campaign. Offsets `08EC`, `08F4` and `08F7` test
alternate turns on stage 21, which proceeds directly to stage 22 without
a save prompt. Offset `1024` tests for an occupied tile immediately after
the search for a free tile. Offset `103A` needs the stage 11 reserve
scan to exhaust IDs 40 through 79. The save has only 75 enemy class
entries at bytes 5008 through 5157. No valid save was found for these
conditions.

The survey also tried the 85 terrain values on the first map with two
classes, 90 status combinations, four formations for 25 enemy classes
and 96 archery sequences at different ranges. A final sweep changed the
target of the class 20 enemy across class IDs 0 through 38.
Only retained replays contribute to the coverage totals.

Of the 1,312 gaps in `29 0960`, 827 lie between `0A09` and `3888`.
This range includes the editor. Its dispatcher at `30CE` checks the
developer flag at `DS:132F` before calling `3102`. The editor call at
`3145` leads through `1294` to the loops at `1429` and `1C5D`. The
same dispatcher calls the music selector at `1C75:0004`. Developer
commands do not count as gameplay. No additional exclusions were made.

The save-based pass is complete for this Windows build. Comparing
2,640 trial replays by module and CS:IP found no further hits on the
original block list beyond the retained cases. Both routes into stage
26 also reached all 34 new blocks. After checking each chapter, its
enemy phase where available and the conditions above, we found no
further practical setup using a save and normal controls. Other AI
choices, timing and target combinations may still reach some gaps.

One discarded stage 4 fixture combined the opening map with an enemy
whose state belonged to stage 0. The route search starting at tile 125
wrote beyond its list at `213E:005B`. Replaying the DOS instructions with
the same initial memory and timer reads matched all 10,793 writes up to
the overwritten music handler at `264D:05EB`. The retained test loads
the game's own stage 4 map and reaches turn 7 with two reinforcements.

Rest exposed a hang at `0960:028D` in overlay 29. The DOS driver starts
a 679-byte Creative 4-bit ADPCM transfer on the action menu click. The
host uses pcrecomp's `sb_adpcm4` decoder and delivers the completion
interrupt after the last low nibble so the driver can clear
`DS:FB0E` and the player can save after healing.

The `rest-160-solo` replay also checks the return to player control.
In overlay 29 the DOS driver starts a 6,305-byte effect at `73BA0h`.
After 77 ms, `27A7:0605` writes `05h` to port `0Ah` to mask DMA channel 1.
The game reuses the buffer before the full sample would have finished.
Ignoring the mask played those bytes as noise. At 49,716 Hz,
the effect contributes 3,828 frames on top of the 29,826 frames from the
startup probes and four menu clicks. The replay checks the combined count
of 33,654 frames, down from 92,518.

The `turn-two` replay checks that all ten starts of this effect use
`73BA0h`. The driver programs a new address and unmasks the channel at
`27A7:034C`. Once during this replay the next DSP play command arrives
one tick later. Reprogramming the address must discard the paused transfer
so it cannot advance the new address during that tick.

## Reading the evidence

Open `index.html` under the printed `.work/angel2/verify-*/` directory. `passed.txt` contains the executable hash and results. Each scenario has an input `WAR0.TST`, a `replay.txt` event list, a `trace.txt` log and 640 × 350 top-down BGRX frames. Cases that save a result also have `WAR4.TST`. To inspect a starting position manually, run the executable inside that scenario directory and load the first slot.

- `rules.csv` compares 348 results across 174 boards for 42 stage IDs. The driver calls the compiled loss and victory routines using the same unit and side maps as the 16-bit code at `1BB7:000C` and `1BB7:0013` in overlay 29. Values 89 and 78 represent yes and no.
- `effects.csv` compares the DOS effect loops with saves written by the native build. Tests supply the chosen targets and effect strengths. Fire uses a known hit count and skips drawing and delays. The 21 comparisons cover four basic skills, a separate boss hit, five rest cases at `1F31:005D`, five lightning formations, four lightning ranks against eleven enemies and two group heals. The formation checks include the unaffected sixth enemy. The healing checks cover all seven allies.

The frame hashes record Windows output. Only the comparisons above use
the original DOS routines as references. Some scenarios reuse the first
battle's terrain while changing stage IDs and unit state. The new chapter
and enemy phase tests load maps created by the game. A continuous
campaign, every skill and target combination and every random outcome
remain untested. This coverage pass ran on Windows x64 only.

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
