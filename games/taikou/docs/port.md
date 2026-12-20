# Playing and testing Taikou Risshiden

## Supported release

The [generator](../generate.py) checks the SHA-256 of `KOEI.EXE`, `FMDRV.COM`, `OPEN.EXE`, `MAIN.EXE` and `END.EXE`. The supplied `PLAY.BAT` starts an additional `KOEI.COM` wrapper. The native build uses the launcher inside `KOEI.EXE` with its reserved first 256 bytes populated as a DOS program segment prefix. The wrapper, setup program and Windows editor are unnecessary.

The executable reads the 23 resources listed in `package_assets` from its own directory. All five slots share `SAVE.DAT`. Back it up before playing. MAIN also writes a short `end.sta` record that END removes after reading. The tests run on isolated copies and never import existing saves.

## Controls

- Press Enter during the opening to advance to the main menu. A transition can take several seconds. F11 or Alt+Enter toggles fullscreen.
- Use the mouse to select an item. On the title menu, the number keys 2 and 8 move down and up. Enter or left click confirms. Escape or right click cancels in menus.
- Choose 開始新遊戲 to start. Select an archetype, confirm the initial abilities and distribute the bonus points with the arrows beside each ability. Press Escape once the balance reaches zero, then confirm.
- **製作儲存檔案 initializes all five slots and can overwrite existing saves.** Use it only to prepare a new save file in an empty directory. Choose 繼續進度 to resume.
- On the world map, click the rightmost blue button in the bottom toolbar. Choose 儲存 to save or 結束 to leave the game.

## Translation

The launcher at 0200h and the resident FM driver at 0300h run alongside one MZ child at 0500h. The [shared KOEI host](../../../common/koei.h) routes the two resident interrupts and restores the parent on child exit. The [EMS adapter](../../../common/dos_ems.h) uses pcrecomp to map 16 KiB pages into MAIN's 64 KiB frame at D000h. END releases three image buffers before allocating ten smaller ones, so this port reuses free conventional memory during a child process.

Static discovery follows relocated callbacks and near jump tables. It also includes interrupt handlers and callbacks passed as register pairs. The graphics routines change instructions in place to select how each VGA plane is written. The generator lifts the permitted variants and dispatches on the current instruction bytes. The host draws the DOS mouse pointer over the display without modifying guest video memory.

## Verification

`--test` runs the opening, checks FM output and the Chinese menu, and creates an empty five-slot save. `--verify` includes that replay and compares 85 input pairs against the original MAIN routines at 6625h (bounded random number) and 5D19h (font index) under Unicorn. It checks the return values, stack pointer and updated seed.

The campaign replay spends the starting bonus on diplomacy, follows the messenger to the castle council and issues two Wait commands in the first battle. A separate save test enables the first slot of the newly formatted file and dates it 24 May 1560 to reach the map outside the opening sequence. It saves through the game menu to slot five, verifies that the other records are unchanged, restarts from slot five and exits through the launcher. These four replays cover 21 frame hashes.

The [scene tests](../tests/scenes.py) use 86 reference frames across 32 scenarios and three restarts. Four replays load the same Okehazama council and check the first field menu before choosing unit information, a challenge, a rally or retreat. Thirteen routes use the same Owari slot without the council summons. They cover the information panels, officer details, visits, system settings, travel to Kyoto and movement across the field map. Each checks that the five-slot file stays unchanged.

The dice reference test enters MAIN at 4006:4E56 after the roll animation. It compares the sorted faces, result code and stack pointer for all 216 ordered rolls with the DOS routine. A separate DOSBox-X run of the Azuchi save matched the messenger dialogue, castle and portrait frames pixel for pixel after palette mapping and matching the blinking dialogue marker.

Two additional replays let the opening finish or press Enter at 102 seconds. They check seven frames, including the illustrated scroll and the same Chinese menu reached by the early skip. Each replay starts in a fresh directory and follows the launcher from OPEN to MAIN.

Additional Windows checks used a copy of an existing DOS save. A DOSBox-X reference run launched the COM-format body of `KOEI.EXE` with EMS enabled. The main menu matched the native frame pixel for pixel after mapping VGA indices to native colours.

## Playable scene saves

Run `--verify` with the original game directory. Look for the fresh `.work/taikou/scenes-*/` path in the build output. Open the executable inside **Story**, **Sunomata** or **Actions** and choose 繼續進度. Count slots from the top. The tests write to separate copies in the replay directories.

The sample uses seed `1103922735` to draw five story events and three menu activities and to set the two wagers. Sunomata is included as a separate control. Each fixture starts from the game's own fifth-slot save. The builder adjusts dates, event flags, council summons and money, and recalls the armies already marching in the opening scenario for later dates. These saves exercise individual scenes. They skip historical prerequisites and retain much of the starting world.

| Folder and slot | Route and checkpoint |
| --- | --- |
| Story 1 | Okehazama. Attend the council and advance to the 19 May 1560 battlefield menu. |
| Story 2 | Kanegasaki. Follow the march to Echizen and the order to cover the retreat. |
| Story 3 | Anegawa. Enter the Oda versus Azai briefing and reach the field command menu. |
| Story 4 | Mount Hiei. Follow the council debate through the burning temple sequence. |
| Story 5 | Azuchi. Advance the messenger dialogue to see the castle and Nobunaga's portrait. |
| Sunomata 1 | Follow the debate on the fort site and river crossing. Construction itself is outside this replay. |
| Actions 1 | Choose the question mark, then 勢力, 織田信長 and 清洲城 to inspect the map and castle figures. |
| Actions 2 | Toggle 忍者報告 off in the system menu. Save, restart and check that it can be switched back on. |
| Actions 3 | Enter the inn in Okazaki, choose to talk and listen to a merchant. |
| Actions 4 | Enter the tavern and play dice. The replay spends 100 mon on a drink and loses 400 mon, leaving 99,500. |
| Actions 5 | Play cards in the tavern and draw a third card. The replay spends 100 mon and wins 500 mon, leaving 120,400. |

For the councils, click the castle icon in the bottom toolbar, choose 織田信長 and confirm 清洲城. For Okazaki, use the town icon immediately to its left, select 岡崎 and confirm. At the gate, the inn is on the right and the tavern is farther up the street. Choose 賭博 after the first drink. The opponents and results can change with input timing. The replays check each balance in the written slot and again in the character panel after restart. They also check that the other four slots remain byte-identical.

Four calendar replays load Actions 3 with matching departure dates in the
directory and the Owari record. With the same travel and confirmation
inputs, May 10 advances to May 22. Departures on April 27 and 28 both
trigger the council summons and reach May 2. December 27, 1565 advances
to January 2, 1566. Save back to slot three and check both date fields,
Owari and every byte outside that slot and its directory entry.

## Continuing a saved campaign

The [campaign tests](../tests/campaigns.py) start a new process for each
route. They load the slot from the title menu and check the resulting
frames against the [reference hashes](../tests/campaigns.sha256). When the
game writes a save, the tests compare the date in both locations and
check every byte outside the selected record and its directory entry.

| Starting point | What the tests check |
| --- | --- |
| Owari after the calendar change | Answer the May and January summons. The May route clears the summons, saves on May 5 and reopens the same slot. Separate audiences vary rank and council choices. |
| Okehazama | Move to two different hexes in heavy rain or choose Wait. Early clicks on the map leave the file unchanged. The longer run saves in Owari on May 21, sets history bit 0 and clears event 0. Restart from that slot. |
| Kanegasaki and Anegawa | Follow the rear guard to the field. Compare Rally and Wait at Anegawa and follow the longer route back to the map. |
| Mount Hiei and Sunomata | Mount Hiei ends on September 19 with history bits 0–4 set. Sunomata advances from stage 1 to stage 2. Reload both results and try three departures from the latter. |
| Okazaki tavern | A drink costs 100 mon. With 500, 600 or 700 mon before a requested 500-mon card bet, the winning balances are 800, 1,000 and 1,100 mon. Also check an empty purse, the last drink and dice play. |

### Okazaki clinic

Walk east from the gate and enter the doctor's house. MAIN at
`12FE:BED6` changes the diagnosis at 20, 61 and 90 health. The test pairs
are 19/20, 60/61 and 89/90. Below 90, the fee in hundreds of mon is
`floor((100 - health) / 2)`. At 90 the doctor sends the player away.

At 60 health, paying exactly 2,000 mon leaves zero and restores health
to 100 on May 12. Declining leaves 2,000 mon and 60 health on May 11.
With only 1,900 mon, delay the visit by 180 ms to change the random draw.
At that timing, officer byte +53 set to 79 prevents a waiver and 80
allows one. The paid and free treatments both have cold restart checks.

In a separate check, the DOS routine at `12FE:BED6` produced the same
health and balances as all eleven written slots. This comparison supplied
the recorded choice and random outcome and skipped display and clock
calls. It checks the calculations independently of the native frame hashes.

### Ending through MAIN

Load the May 29, 1565 slot with no pending event. MAIN at `12FE:2659`
checks the low nibble of byte +24 in the player's faction record.
With 9, play continues in MAIN. With 10, MAIN writes the five-byte
`END.STA` and exits with code 1. The launcher starts END, which reads
and removes the file, shows the ending and returns through the launcher
to DOS. Six runs vary rank and history bits, including ranks 0 and 8 with
empty histories. They replace both direct END entries.

## Coverage

### Longer Windows x64 replays

Starting from the two calendar saves, the replay continues with 150 Escape presses and 75 Enter presses. Each checks the later dialogs and calendar. The April start returns through MAIN to the launcher before 584 seconds. The New Year start remains in MAIN at the last frame. The same inputs cannot select every appointment or negotiation.

The 132 normal replays reached **16,383 of 31,933 eligible blocks (51.30%)**, up 335 from 16,048. There were no special entries. The DOS comparisons covered all 31,933 eligible blocks. The union was 100%. Exclusions remained at 20.

Save-based verification is **Complete**. Both builds passed the [long replay survey](../../../docs/build.md#long-replay-survey) checks.

### Windows x64 follow-up

The new runs load the game-written April and New Year saves. After council they advance the calendar with Escape, then use Enter to reach the next audience. Four checkpoints per run follow each route through 293 seconds. Together they add 223 blocks. Repeating only Enter from the same council state produced no new hits.

The 130 normal replays reached **16,048 of 31,933 eligible blocks (50.26%)**. There were no special entries. The suite compared all 31,933 eligible blocks using 15,230 DOS paths. The union was 100%. The 20 existing exclusions are unchanged.

Save-based verification is **Complete** for this revision. The [verification runs](../../../docs/build.md#startup-and-save-survey) used fresh copies with and without counters.

### Previous results

Save-based verification is complete on Windows x64 for the Traditional
Chinese release identified by the [five executable hashes](../generate.py).
The 128 gameplay replays reach 15,825 of 31,933 eligible blocks (49.56%).
The 87 campaign follow-ups check 281 frames and add 4,274 blocks, including
1,451 in END. Normal starts cover all 1,393 blocks previously unique to
the two special entries. No special entries remain. A regular build
matched all 281 frame hashes and all 21 written save files byte for byte.

The [coverage report](../../../docs/build.md#guest-block-coverage) counts
15,230 DOS comparison paths with 135,758 block visits. The combined union
is 31,933 of 31,933 (100%). It includes initialized blitter slots and
stack-generated interrupt stubs. The same 20 launcher blocks for failed
EXEC calls and DOS critical errors remain excluded.

The retained replays cover every block seen in 399 exploratory runs.
These tried ranks 0–8, different story stages, council timings, town
routes, treatment and wager thresholds, field orders and delays of up
to several minutes in battle. The saved world records do not preserve
the live command menu, animation or battle turn. For example, a second
attempt to save during the January encounter still leaves the original
slot unchanged. Replaying Kanegasaki to 540 seconds gave no more blocks
than the shorter route.

Of the 16,108 blocks still outside gameplay, 14,725 are in MAIN.
The largest groups are at CS 4006h (4,197), 2170h (3,615), 3087h (2,736)
and 12FEh (2,707). Examples include the packed skill checks at
`4006:0008`, foreign castle access at `2170:0014` and branches of the
field logic calling `3087:D7D3`. Reaching further combinations would
require matching officer orders, allegiances and live battle state across
multiple turns. The other gaps are in the launcher and FM driver (151),
OPEN (571) and END (661), including font and display paths outside the
tested scenes. All remain in the inventory. Uninterrupted campaigns,
every battle outcome, every ending history and other platforms remain
untested.
