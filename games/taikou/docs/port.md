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

The [scene tests](../tests/scenes.py) compare 70 frame hashes across 28 scenarios and three restarts. Four replays load the same Okehazama council and check the first field menu before choosing unit information, a challenge, a rally or retreat. Thirteen routes use the same Owari slot without the council summons. They cover the information panels, officer details, visits, system settings, travel to Kyoto and movement across the field map. Each checks that the five-slot file stays unchanged.

The dice reference test enters MAIN at 4006:4E56 after the roll animation. It compares the sorted faces, result code and stack pointer for all 216 ordered rolls with the DOS routine. A separate DOSBox-X run of the Azuchi save matched the messenger dialogue, castle and portrait frames pixel for pixel after palette mapping and matching the blinking dialogue marker.

Additional Windows checks covered the uninterrupted opening and a copy of an existing DOS save. A DOSBox-X reference run launched the COM-format body of `KOEI.EXE` with EMS enabled. The main menu matched the native frame pixel for pixel after mapping VGA indices to native colours. Full campaigns, complete battles, natural progression into the ending and other ending variants remain unverified.

## Playable scene saves

Run `--verify` with the original game directory. The second replay path printed by the build points to a fresh `.work/taikou/scenes-*/` directory. Open the executable inside **Story**, **Sunomata** or **Actions** and choose 繼續進度. Count slots from the top. The tests write to separate copies in the test and reload directories.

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

The calendar cases add 964 gameplay blocks, 748 in MAIN at CS 12FEh.
They stop after the save. Following the summons to the next council
remains open.

## Ending coverage

With `--verify --coverage`, the launcher sees the result of a successful
campaign in place of MAIN. END validates a five-byte `END.STA` for variant
0 or 8. Each run checks a distinct frame, removal of the record and the
return through the launcher to DOS.

The 39 Windows x64 gameplay replays reach 10,679 of 31,933 eligible blocks (33.44%).
Two special entries add 1,393 blocks, including 1,390 in END. With 15,230
DOS comparison paths, total coverage is 31,933 of 31,933 (100%). The paths
include initialized blitter slots and the CRT's stack-generated interrupt
stubs. The [coverage report](../../../docs/build.md#guest-block-coverage)
excludes 20 launcher blocks for EXEC failures and DOS critical errors
that this host cannot deliver.
