# Playing and testing SAN4PK

## Starting a game

Launch `San4pkNative.exe` beside the game resources. Press Enter during the opening to skip it. When the keyboard prompt appears in the upper left, press Enter again. This is the behaviour of the supplied MAIN revision. The port leaves its input and decision code intact.

Click **開始新遊戲** to choose a scenario. Select a ruler, click **決定**, then confirm the settings. Use **功能 → 儲存** on the campaign map to save and **載入進度檔案** on the main menu to resume. F11 or Alt+Enter toggles fullscreen.

Keep the directory writable. The port permits writes to campaign slots in `SAVEDAT.S4`, officer records in `NBDATA.S4` and scratch space in `SWAPFILE.S4`. Back up these files before using an existing installation. The desktop program uses its own directory regardless of the working directory.

## Supported release

`PLAY.BAT` runs `SAN486.COM`. The [generator](../generate.py) checks SHA-256 hashes for that launcher and its five children before translating them. The alternate `SAN4.COM` and `GRPDRV.EXE` path is outside this port.

| Program | Load segment | Purpose |
| --- | --- | --- |
| SAN486.COM | 0200h | Shell and INT 65h services |
| FMDRV.COM | 0300h | Resident OPL driver and IRQ0 |
| GRP600C.EXE | 0480h | INT 18h graphics and INT 33h mouse hook |
| OPEN.EXE, MAIN.EXE, END.EXE | 0B00h | Shared child arena |

MAIN enters the C runtime at 0B00:377C after the DOS overlay manager. The generator uses pcrecomp's `link_overlay_stubs` to resolve 507 INT 3Fh stubs using the original offset and overlay number tables. The port assigns a distinct code segment to each overlay and replaces the stubs in the analysis image with far jumps. Only the resident image occupies guest memory. The port omits the overlay manager's termination callback because its installer never ran.

The shell uses VGA mode 12h for the keyboard prompt. GRP600C switches to 800×600 with 100 bytes per scanline in each of four planes. Its brush selector at 0480:387B divides the row by the brush height using an eight-bit quotient. For a two-row brush the original instruction faults from row 512 onward, including row 528 on the ruler screen. The next instructions discard the quotient. The port computes the remainder directly and preserves the subsequent brush and address calculations.

## Coverage

`--test` replays the opening, the keyboard prompt, the menu and the start of Liu Bei's December 189 turn. It checks frames, mouse registration, EMS allocation and FM output.

`--verify` also runs the shared audio checks and compares compiled code with DOS routines in Unicorn. It checks all overlay entries, twelve month transitions and brush positioning around the overflow boundary. Fresh saves exercise slot one, adjacent November and December dates, the transition to January 190, driver shutdown and a single duel through the return to its menu. Test directories under `.work/san4pk/` have their own officer file, blank save slots and scratch file.

## Constructed campaigns

[Scenario tests](../tests/scenarios.py) start with the game's own December 189 save. They edit a copy of slot one and leave the other nine slots blank. Each case has its own executable, resources, `SAVEDAT.S4`, `replay.txt`, `trace.txt` and captured frames in the printed `.work/san4pk/scenarios-<seed>-<suffix>/` directory. Launch the executable there and load slot one to inspect a case manually. The files are disposable test fixtures. The ownership changes do not simulate an entire campaign or reconcile every officer's allegiance.

By default, `--verify` samples three of six strategy menus, two of three battlefield orders and three of four event setups. The default seed is `0x53414E34`. Run the [build command](../README.md#build) again with `$env:SAN4PK_SEED = "21"` to cover the remaining choices. Use `Remove-Item Env:SAN4PK_SEED` to restore the default. The seed controls test selection only.

| Area | Checks across both seeds |
| --- | --- |
| Strategy | Send Jian Yong to search, inspect domestic allocations, request advice, and open the diplomacy, merchant and stratagem menus. |
| Campaign turns | Load Liu Bei's December 189 save and the expedition variant separately. End orders each month and advance the intervening computer turns. Check the January settlement, the April prompt on the first route and the May map on the second. Additional inputs advance the coalition and locust events. |
| Field battle | Dispatch Guan Yu from Pingyuan to Nanpi, deploy, inspect a unit, end orders, move and attack. On the second day, target the same enemy and either charge or send Guan Yu to duel Zhang He. Only the duel loads HIGRP.S4. A separate delegated battle runs until the force loses and the strategic map returns. |
| February 190 | Compare Cao Cao with one and two cities. The two-city case accepts Dian Wei and follows the proclamation against Dong Zhuo. |
| 192 | Observe locusts in January and the court scenes in March and April. Moving one required officer out of the city suppresses the March scene. |
| Endings | Give all 43 cities to Liu Bei or Dong Zhuo. The player victory loads END, plays the credits through the final logo and exits. The opponent's unification returns to MAIN's menu. |

The DOS comparison runs MAIN at 1BDE:C65E and the corresponding compiled blocks on the same seven city tables. It covers the original divided map, two unified maps and four changes to the last city. A different owner, no owner or either status bit in mask 0300h prevents unification. UI comparisons use [SHA-256 hashes](../tests/frames.py) of reviewed native frames for this Traditional Chinese data set. They do not establish DOS pixel parity.

Seven additional replays open Pingyuan with the expedition funds and troops.
They compare military, personnel, diplomacy, domestic, trade, plot and advice
commands. Each checks the response and a second frame after the same four
follow-up clicks. The source slot must stay unchanged.

Ten more Pingyuan routes vary the second menu column, including conscription,
training, manufacturing, diplomacy and rice sales. They check the selection
and response screens. Five January 190 saves give factions 13, 0, 11, 16
and 5 the last turn. Identical clicks advance the date, then check February
reports, computer turns and the resulting map or prompt.

The additional menu and February cases add 554 gameplay blocks,
164 in module 4 at CS 2BD2h. These menu checks stop at the prompts.

## Saving and resuming orders

The [Pingyuan tests](../tests/orders.py) use ten pairs of replays. Each
pair saves in December, reloads that result in a fresh process and saves
again in January. The tests check population, gold, grain, troop counts
and officer assignments in both saves. They also check the other nine
slots for changes.

| Order | Observed result |
| --- | --- |
| No order, conscription, grain relief or sale | The control keeps 50,000 grain. Conscription raises the troop field from 600 to 601. Relief spends one grain. Selling 1,001 grain brings in 77 gold. |
| Train for 1, 2, 11 or 12 months | Zhang Fei's assignment clears in January for one month. Longer assignments retain the original duration in the high nibble at 7755h and decrement the low nibble. |
| Train or stay idle at 99 | After settlement the three city values read 100, 100, 99 with training and 99, 99, 99 without it. |

The [other routes](../tests/routes.py) check a six-minute opening, all
nine scenario selections, registration, seasonal reports and field and
siege decisions at Nanpi. Seven starts in scenarios 1, 2, 4, 6 and 9
produce saves. Each must retain its date, scenario and ruler selection
on disk before the next process loads it. In the other starts the same
clicks encounter different prompts and must leave the slot unchanged.

The supplied `NBDATA.S4` already has one registered officer. The tests
allocate 70 or 90 bonus points through the menus and check the second
record, its name and all untouched records. An installation with a
different officer roster may produce different frames.

## Extended coverage

### Longer Windows x64 replays

Additional end-order commands exercise the intervening AI turns through 615 seconds. The ordinary campaign reaches a later strategic map while the expedition reaches an audience. The suite checks both results and the unchanged input slots. Further progress needs separate replies to the two events.

The 139 normal replays reached **32,182 of 60,565 eligible blocks (53.14%)**, up 72 from 32,110. There were no special entries. The DOS comparisons covered all 60,565 eligible blocks. The union was 100%. Exclusions remained at 22.

Save-based verification is **Complete**. Both builds passed the [long replay survey](../../../docs/build.md#long-replay-survey) checks.

### Earlier results

Use `--verify --coverage` to exercise all six strategy menus, the
battlefield orders and four event setups in one run. The 137 Windows x64 gameplay
replays reach 32,110 of 60,565 eligible blocks (53.02%) on the Traditional
Chinese SAN486 release checked by the [generator](../generate.py).
The 86 new replays add 4,317 blocks, including 3,141 in MAIN and 1,154
in OPEN. A regular build reproduced 41 frames from 12 of the new replays
and matched the resulting saves and officer records byte for byte.
There are no special entries. The 29,988 DOS comparison paths
cover every eligible block, giving a union of 60,565 of 60,565 (100%). The paths
include the linked overlays, virtual method tables and driver loops. The
[coverage report](../../../docs/build.md#guest-block-coverage) excludes
22 launcher blocks for failed memory resize, driver EXEC failure and
DOS critical errors that cannot occur with this host.

Save-based verification is complete for this revision. The retained cases
cover the union of the earlier suite and 288 trial replays. The largest
remaining gameplay gaps in MAIN start at 7951:002B (3,004 blocks in the
segment), 6C54:0114 (2,569) and 6200:0000 (2,257). Strategic saves cannot
resume a specific deployment, duel or siege prompt. Reaching further
branches depends on intervening AI orders and battle choices. All 28,455
gameplay gaps remain in the inventory. An uninterrupted campaign, loss
of the player's last city, every ruler and battle outcome, and other
platforms remain untested.
