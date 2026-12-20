# Checkpoint replays

Run the [desktop verification command](../README.md#build). The suite prints the paths of a new `checkpoints-*` folder and separate evidence folders under `.work/gin4ex/`. Launch the executable inside the checkpoint folder, select FM, skip the opening and pick an HDD slot. Scroll down for slots 11 through 14. The labels below match the Traditional Chinese strings in the game.

| Slot | Label | What to try |
| --- | --- | --- |
| 1 | 戰略選單 | Open the fleet staff editor, inspect systems and officers, change the map overlay or propose a tax change. |
| 2 | 皇帝駕崩 | Advance the turn in scenario 3 to see the emperor's death. |
| 3 | 救國軍事會議 | Advance the turn in scenario 6 and acknowledge the reports until the Alliance coup. |
| 4 | 要塞作戰 | Advance the turn in scenario 4 to start the fortress sequence. Allow time for the animation. |
| 5 | 迪亞馬特指揮 | Acknowledge the warning, issue the fleet order, then select the flagship on the tactical map. |
| 6–7 | 帝國勝利 / 帝國敗北 | Advance the turn and acknowledge reports to reach the Empire victory or defeat. |
| 8–9 | 同盟勝利 / 同盟敗北 | Acknowledge reports to reach the Alliance victory or defeat. |
| 10–12 | 劇本10會戰 / 劇本07會戰 / 劇本09會戰 | Acknowledge the encounter to enter tactical resolution or manual command. |
| 13–14 | 劇本02會戰 / 劇本05會戰 | Enter the remaining two opening encounters. |

## How the saves are built

The [test](../tests/checkpoints.py) starts scenarios through the original menus. It reorders tables from `$TRANSIT.TMP` into 102,964-byte DOS slots and verifies the conversion byte for byte against a normal save and reload. The menu name field holds the checkpoint label. Keep these artificial states separate from ordinary campaigns.

The emperor and fortress dates use the turn at offset 0032h. The test sets the date at 0042h or 0044h to that turn. It leaves the original date intact in a control replay for the emperor. The Alliance coup uses a one-turn countdown at 0040h. Officer selection at 003Ah determines whether the player commands a fleet in the encounter.

Each outcome changes only four ownership bytes in the underlying game state. One is in the 68-byte system record for the captured capital and the others belong to the three associated 128-byte planet records. The game evaluates the outcome itself. Both result programs compare the DOS program name exactly before reading the transit file. The tests check that read, the result screen and the subsequent program transitions. Defeats return to sound selection. Victories play the faction-specific animation and return through the launcher to DOS exit.

## Replaying the checkpoints

The checkpoint suite exercises five opening encounters, thirteen strategy menu paths and eleven tactical paths. Tactical actions include requesting withdrawal, inspecting the route, formation and fleet data, and submitting a move with a destination and facing. The move replay checks the transition into movement and combat. Three more replays open the flagship details, cancel a withdrawal request and give the first fleet a combat destination. The combat replay checks the second turn's progress report and the map after acknowledgement.

Twelve more routes load the strategy save and select submenus for fleet
planning, formation, appointments, system security, finances and settings.
The load-list check expects only the first slot in the isolated copy. The
fourteen-slot roster test runs separately.

Three strategic replays advance the ordinary, imperial succession and fortress checkpoints through messages and reports. All three check the strategic map. The two event cases must also read EVENT.MRG.

Six longer replays follow the opening encounters in scenarios 2, 5, 7 and
9. They reuse the combat inputs and check the loaded modules and frames.
Scenario 7 returns to strategy for officers 81 and 1. In scenario 2,
officer 81 remains on the tactical map while officer 82 returns to strategy.
The shorter checks stop at the command menu or the fleet details.

Each probe reloads its checkpoint in slot 1 of a separate test copy. The evidence folder stores the input script, trace and 640 × 400 BGRX frames for each probe. The [SHA-256 baselines](../tests/checkpoints.sha256) describe inspected native frames. They catch changes in the recompiled game and do not constitute independent DOS captures.

The additional orders add 664 gameplay blocks, including 127 in module
6 at CS 4F39h. The fleet details check in scenario 9 ends before issuing
a destination or resolving combat.

## Continuing from a checkpoint

The [campaign tests](../tests/campaigns.py) run each case in a fresh
directory. The `campaigns-*` folder holds the scripts, traces, saved
results and [445 checked frames](../tests/campaigns.sha256). Each test
loads one checkpoint or starts through the original menus.

| Case | Observations |
| --- | --- |
| Event timing | With the same inputs, the coup reads `EVENT.MRG` at countdown 1 and skips it at 0 and 2. The emperor's event reads the archive at the current turn and one turn ahead. The fortress sequence reads it four times at the current turn and skips it one and two turns ahead. |
| Strategic saves | The ordinary, succession, coup and fortress routes save at turns 196, 154, 272 and 195. The coup counter changes to FFh. The fortress date advances from 195 to 205. Each save loads again and advances one more turn. |
| Battles | The withdrawal request and command sequence returns to strategy in scenarios 1, 2, 5 and 7. Scenario 9 requires more turns. The tests check the tactical exit, the returning strategy program and a new save. These observations alone do not establish why the battle ended. |
| Scenario 10 | The game enters tactics three times. The third encounter needs a fleet order. Two routes change or acknowledge the progress report and follow combat for over 25 minutes of game time. Both end in tactics. |
| Officers and menus | Officers 90 and 129 try the same map and panel inputs after strategic commands. Other cases vary the active officer, fleet order, roster sort, system settings and the timing of the opening skip. |

For each of the four strategic saves and five battle saves, a new process
reconstructs all 102,964 bytes from `$TRANSIT.TMP` before continuing.
Additional slots written from the same screen must preserve the campaign
data outside the timestamp, slot number and menu label.

## Extended coverage

### Longer Windows x64 replays

The two orders at 429 seconds lead to three and five completed tactical encounters respectively. The extended cases continue through 2,285 seconds, check the return to the strategic map and verify the original slot is unchanged. The tests preserve the shorter save-panel cases. Further orders depend on the report dialog and available fleet.

The 208 normal replays reached **47,078 of 89,029 eligible blocks (52.88%)**, up 128 from 46,950. There were no special entries. The DOS comparisons covered all 89,029 eligible blocks. The union was 100%. Exclusions remained at 60.

Save-based verification is **Complete**. Both builds passed the [long replay survey](../../../docs/build.md#long-replay-survey) checks.

### Windows x64 follow-up

The disc contains the same LOGO.EXE as Dark Seraphim, so both ports use the [same discovery rules](../../darkag/micro.py). Module 12 starts on D:, reads MICRO.LOG and MICRO.MTV and returns to C: for SYNUPS. Normal drive changes during later EXEC calls remain in effect. The suite checks the wordmark and nonzero PCM before the original sound and campaign checks. This adds 754 hits from 1,365 blocks. Like [Dark Seraphim](../../darkag/docs/port.md#extended-coverage), this run misses 0200:006D and 0200:16B3 in the player. The remaining logo paths include unused DOS device options and error handling.

The 206 normal replays reached **46,950 of 89,029 eligible blocks (52.74%)**. There were no special entries. The suite compared all 89,029 eligible blocks using 37,540 DOS paths. The union was 100%. The inventory excludes 60 hardware-only blocks.

Save-based verification is **Complete** for this revision. The [verification runs](../../../docs/build.md#startup-and-save-survey) used fresh copies with and without counters.

### Previous results

The 206 Windows x64 gameplay replays on the Traditional Chinese CD release
checked by the [generator](../generate.py) reach 46,196 of 87,664 eligible
blocks (52.70%). The 119 new cases add 5,656 blocks, including 2,642 in
strategy and 2,296 in tactics. A regular build reproduced 80 frames and
seven save files byte for byte across 18 of the new replays. There are
no special entries. The 37,016
DOS comparison paths cover all eligible blocks, giving a union of
87,664 of 87,664 (100%). The [coverage report](../../../docs/build.md#guest-block-coverage)
excludes 60 x87 hardware traps because all four MSEM87 copies select software
arithmetic at startup.

The [short paths](../tests/path_cases.py) run the DOS coprocessor probe
with no x87 writes. They compare all four copies with pcrecomp's
`msem87_probe`, checking the cleared probe word, saved CX, AX and
comparison flags before the final XOR. They also check overlay operands
staged for the resident emulator, the rewritten WAIT instruction and
indirect calls through constructed objects. The SYNUPS reference models
a 386 with no MPU-401 and runs the original OPL delay loops.

Save-based verification is complete for this revision. The suite keeps
the gameplay hits from the previous run and 410 trial replays. Six other
trials selected inactive officers. Their 41 additional blocks remain
in the 41,468 gameplay gaps. The largest groups start at 0600:000F in
module 4 (2,025 blocks in that segment), 067A:001E in module 6 (1,590)
and 1543:00E0 in module 4 (1,410). Strategic saves cannot resume a
particular combat exchange or a startup routine. Resolving every command,
officer assignment and fleet position would require replaying the
intervening decisions. The end of the third encounter in scenario 10,
uninterrupted campaigns and other platforms remain untested.
