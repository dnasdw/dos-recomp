# Stardom desktop port

## Supported installation

`PLAY.BAT` starts `STAROPEN.EXE`. QuickBASIC RUN loads `STARDOM.EXE` for the title and office, then returns to STAROPEN to process the week's events. The Traditional Chinese DOS release used for testing has these SHA-256 digests.

| Program | SHA-256 | Relocated entry |
| --- | --- | --- |
| STAROPEN.EXE | `6cd9b75eeaae47c3c467aae6047fcfec48229c284ba2260d102e9c7bb6185b5c` | `34D3:042C` |
| STARDOM.EXE | `67aa62fc6320b9516b6c904e2b4aee7ded121d69ca1a744fddb91efdbde0b570` | `3635:042C` |

Keep both DOS programs alongside the native executable. RUN reads the next program's MZ header before issuing DOS function 4B03h. The host recognizes the loader copied above the game and switches to the translated image. The original installation and sound setup tools are outside the port.

The generator unpacks EXEPACK and relocates each program at segment 0500h. It passes the three BASIC code segments per program and verified runtime entry points to `blocks16.quickbasic_calls`. The four STARDOM calls to `2FC2:1B91` store a count byte and near offsets after the far call. Discovery skips this data and includes each case and the default continuation. It follows the BASIC modules, the runtime's screen and file tables, the timer and audio interrupts and the linked MSEM87 software routines. SCREEN 9 uses the 640 × 350 planar display. The host reports colour EGA with 256 KiB and identifies standard input and output as DOS console handles.

## Controls and files

- Press Esc or right-click during the opening performance to skip to the game. Use the original manual for the colour prompt. Click the title to show the menu.
- Choose 重新開始 for a new game or 讀取進度 to load a slot. Click the schedule board in the office to view the week. The HD icon opens the disk menu.
- Keep the directory writable. `STARSA00.SSS` lists the five slots, `STARSA01.SSS` through `STARSA05.SSS` hold the saves and `STARSAVE.SSS` carries state between programs. Copy these files together when transferring a game.
- F11 or Alt+Enter toggles fullscreen. See [desktop settings](../../../docs/build.md#desktop-settings) for scaling and volume.

## Coverage

### Longer Windows x64 replays

The route loads the edited Monday through the menu and continues resting with intermittent Escape presses through 635 seconds. The four checkpoints include the office schedule. The other week, work and weekend variations added no further distinct hits. More schedule outcomes require separate choices in the live weekly menu.

The 79 normal replays reached **14,095 of 25,490 eligible blocks (55.30%)**, up 1 from 14,094. There were no special entries. The DOS comparisons covered all 25,490 eligible blocks. The union was 100%. Exclusions remained at 30.

Save-based verification is **Complete**. Both builds passed the [long replay survey](../../../docs/build.md#long-replay-survey) checks.

### Earlier results

Run the [coverage suite](../../../docs/build.md#guest-block-coverage) with

```powershell
.\build.cmd stardom --game "D:\DOS\STARDOM" --verify --coverage
```

The Windows x64 suite checks the original EXEPACK stubs in Unicorn against the generator's entry points, stack registers and all 254,032 and 260,128 relocated bytes. The opening and new-game tests use fresh copies without saves. Dated tests require the original index and three matching saves identified in [verify.py](../tests/verify.py). They skip if those files have changed. All replays use the supplied release's Sound Blaster configuration at 220h, IRQ 5.

The first new-game replay reached 5,271 of 25,490 eligible blocks (20.68%). Further tests play the opening in full and load each supplied save through the title menu. The January 16 game saves into slot five and reloads after a cold start. The saved bytes match slot one. The May 29 game opens the three-artist schedule and the July 3 game visits the city. Choosing a week off in the office exercises the transition back to STAROPEN. January and July return to the office on January 23 and July 10. May reaches the bowling event.

The nine original replays reached 9,307 eligible blocks (36.51%). A second pass with 62 additional cases reached 14,013 (54.97%). Seven follow-ups for the calendar boundary, three-artist Sundays, schedule edits, dialogue, keyboard input and city navigation raised the total to **14,094 (55.29%)**. All 78 replays use the original entry and menu inputs. The standalone DOS tests followed 11,684 short paths. Their hits overlap the replays and count only once in the union.

| Program | Gameplay | Special entries | DOS comparisons | Union | Eligible | Gameplay gaps |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| STAROPEN | 7,079 | 0 | 12,305 | 12,305 | 12,305 | 5,226 |
| STARDOM | 7,015 | 0 | 13,185 | 13,185 | 13,185 | 6,170 |
| Total | 14,094 | 0 | 25,490 | 25,490 | 25,490 | 11,396 |

The inventory contains 25,520 generated blocks. The two MSEM87 copies test INT 11h bit 1 at `35DA:00B1` and `373C:00B1`. The host reports no hardware coprocessor. Only the 15 hardware instruction blocks in each copy listed in [DEAD_BLOCKS](../generate.py) are excluded. Unknown paths remain eligible.

### Save-based verification

**Complete on Windows x64 for this revision.** [The scenarios](../tests/scenarios.py) preserve the 10,780-byte slot and the directory. Each calendar fixture starts from a supplied career, updates the week at 024Ah, both date records at 0184h and 024Ch and the matching directory entry. The game loads the result through the title menu. It writes its own STARSAVE.SSS during transitions. No fixture selects an alternate entry, substitutes scripts or edits live CPU state.

- The January payroll costs 8,000. With 7,999, 8,000 and 8,001 in cash, the saved signed high and low words at 0192h and 01BAh give balances of −1, 0 and 1 using the game's multiplier of 30,000. Changing only artist 2's fatigue at 044Ch exercises the event branch at STAROPEN `0500:65AE`.
- The schedule at 025Ah has seven words per artist. The survey varies weekday activities and Sunday codes 69 through 72. The test at `0500:6066` leads to `207E:878C` for 70 and 71 or `1118:4984` for 72. With the May roster, the week modulo four selects the quiz at `1118:C403` or bowling at `0500:7A67`.
- STAROPEN tests the advanced week at `0500:6442` through `0500:6558`. Saves prepared one week before 38, 40, 43, 45 and 48 exercise the nomination and award calls. Other cases cover the televised ceremony, year change and second season. The week 104 cases begin on December 23, 1996. The January roster reaches `0500:B57E`, the career summary at `207E:6D13`, the credits and the title. The May roster takes the quiz route before its summaries. These tests start in the final week.
- Other replays follow the new-game dialogue through the name choices, review the charts, staff and financial reports, change schedules, visit agencies, use the bank and trade shares. [Frame checks](../tests/frames.txt) record the case, elapsed milliseconds and full frame SHA-256. The regular release also reproduced the stock, bank, payroll, ceremony and ending checkpoints. On a clean start the first attempt to read STARSAVE.SSS fails as expected. STAROPEN creates the file before transferring control.

The before-and-after checks used the same two EXEs and the same game assets. Both the generated C and the block inventories matched byte for byte after moving the QuickBASIC analysis into pcrecomp. All 78 gameplay bitmaps matched, including repeated results. The suite checks 96 frames in the 69 new scenarios in addition to the original checkpoints.

### Remaining gaps

Of the 11,396 eligible blocks outside the replays, 5,437 belong to the QuickBASIC runtime, startup and MSEM87 in segments 2E69, 34D3, 35DA and 2FC2, 3635, 373C. Exceptional file, arithmetic, console and device states have no normal slot controls. Another 553 belong to supporting routines and drivers. None of these gaps was removed.

The six BASIC segments account for the remaining 5,406. The largest gaps are in STARDOM 0FDD (1,447) and STAROPEN 207E (1,028). The survey tried adjacent calendar weeks, different rosters, fatigue and cash boundaries, combinations of weekday and Sunday work, multiple city destinations and dialogue choices. In a separate survey, 218 launch and menu experiments added just 34 distinct blocks beyond the regression suite. This includes mouse positions, menu order and adjacent calendar values. Fourteen further week settings added one block and the additional fatigue and skill variations added none. The table reports only the reproducible suite. The survey also tried six direct handoff files for diagnosis. These are excluded from gameplay and from the reported union. For example, the finance code at `0FDD:0CBE` depends on the open report and pointer position, and career selection at `0500:BD94` through `0500:BEEB` compares twelve attributes and four achievement counters for each candidate. Reaching all combinations would require transient menu states, coordinated career histories or extended timing-dependent play. The remaining gaps include untested alternate careers, contract and award combinations, quiz answers and a full bowling match. The survey does not claim exhaustive gameplay or test other platforms and sound configurations.
