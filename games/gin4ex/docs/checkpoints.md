# Checkpoint replays

Run the [desktop verification command](../README.md#build). The last test prints the paths of a new `checkpoints-*` folder and a separate evidence folder under `.work/gin4ex/`. Launch the executable inside the checkpoint folder, select FM, skip the opening and pick an HDD slot. Scroll down for slots 11 through 14. The labels below match the Traditional Chinese strings in the game.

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

The full suite exercises five opening encounters, thirteen strategy menu paths and eleven tactical paths. Tactical actions include requesting withdrawal, inspecting the route, formation and fleet data, and submitting a move with a destination and facing. The move replay checks the transition into movement and combat. Three more replays open the flagship details, cancel a withdrawal request and give the first fleet a combat destination. The combat replay checks the second turn's progress report and the map after acknowledgement. A completed withdrawal remains untested.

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

The 87 Windows x64 gameplay replays reached 40,540 of 87,664 blocks (46.24%).
With 37,016 DOS comparison paths, total coverage reached 87,664 of 87,664
(100%). The [coverage report](../../../docs/build.md#guest-block-coverage)
excludes 60 x87 hardware traps because all four MSEM87 copies select software
arithmetic at startup.

The [short paths](../tests/path_cases.py) run the DOS coprocessor probe
with no x87 writes. They check the cleared probe word, saved CX, AX and
comparison flags before the final XOR. They also check overlay operands
staged for the resident emulator, the rewritten WAIT instruction and
indirect calls through constructed objects. The SYNUPS reference models
a 386 with no MPU-401 and runs the original OPL delay loops.
