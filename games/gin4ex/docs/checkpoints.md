# Checkpoint replays

Run the [desktop verification command](../README.md#build). The last test prints the paths of a new `checkpoints-*` folder and a separate evidence folder under `.work/gin4ex/`. Launch the executable inside the checkpoint folder, select FM, skip the opening and pick an HDD slot. Scroll down for slots 11 and 12. The labels below match the Traditional Chinese strings in the game.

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

## How the saves are built

The [test](../tests/checkpoints.py) starts scenarios through the original menus. It reorders tables from `$TRANSIT.TMP` into 102,964-byte DOS slots and verifies the conversion byte for byte against a normal save and reload. The menu name field holds the checkpoint label. Keep these artificial states separate from ordinary campaigns.

The emperor and fortress dates use the turn at offset 0032h. The test sets the date at 0042h or 0044h to that turn. It leaves the original date intact in a control replay for the emperor. The Alliance coup uses a one-turn countdown at 0040h. Officer selection at 003Ah determines whether the player commands a fleet in the encounter.

Each outcome changes only four ownership bytes in the underlying game state. One is in the 68-byte system record for the captured capital and the others belong to the three associated 128-byte planet records. The game evaluates the outcome itself. Both result programs compare the DOS program name exactly before reading the transit file. The tests check that read, the result screen and the subsequent program transitions. Defeats return to sound selection. Victories play the faction-specific animation and return through the launcher to DOS exit.

## Reproducing a sample

Seed `1379805095` fixes a draw of three opening encounters out of five, seven strategy paths out of thirteen and five tactical paths out of eight. The tactical sample includes requesting withdrawal, inspecting the route, formation and fleet data, and submitting a move with a destination and facing. The move replay checks the transition into movement and combat. Opening the withdrawal request does not establish that the withdrawal completed.

Each probe reloads its checkpoint in slot 1 of a separate test copy. The evidence folder stores the input script, trace and 640 × 400 BGRX frames for each probe. The [SHA-256 baselines](../tests/checkpoints.sha256) describe inspected native frames. They catch changes in the recompiled game and do not constitute independent DOS captures. To review a different draw, update the seed, inspect the new paths and record their expected frames.
