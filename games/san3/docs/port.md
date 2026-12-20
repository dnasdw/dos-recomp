# SAN3 desktop port

## Revision and loading

The supported Traditional Chinese installation has a 662,640-byte `SANGOKU3.SAV` with the header `1992.01.08`. The [generator](../generate.py) checks all five executable SHA-256 digests before using revision-specific addresses. `PLAY.BAT` runs `KOEI.COM`. The installation utility is outside that launch chain.

| Module | Program | CS:IP | Role |
| --- | --- | --- | --- |
| 0 | KOEI.COM | 0200:0100 | DOS EXEC, child exit handling and cleanup |
| 1 | FMDRV.COM | 0300:0100 | INT 66h, timer IRQ and FM synthesis commands |
| 2 | OPEN.EXE | 0900:31C6 | Intro |
| 3 | MAIN.EXE | 0900:41CC | Scenario, strategy and tactical battles |
| 4 | END.EXE | 0900:3352 | Ending |

Only generation runs MAIN's packed stub. The stub expands the program and its relocation stream in memory. At 61C5:4EFA the relocation loop starts. Recording writes below the stub gives 9,220 segment fixups. The extractor checks the final entry and stack (5FF5:1C00). Only the relocated image is dispatched at runtime. Native code handles the four writable glyph operations in each EXE, the stack-built interrupt calls and the FM driver's INT 3 alias for DOS. Unknown code addresses stop execution.

## Controls and saves

Escape skips the opening. Select the input method when prompted. In keyboard mode, enter a number and press Enter. An empty Enter finishes a list. Use Y or N at confirmations. At the city prompt, 9 → 1 → 2 saves a campaign. Main menu option 2 loads a slot. The host permits writes to `SANGOKU3.SAV` (campaigns) and `NBDATA.DAT` (original officers). In keyboard battle deployment, press 0 to place the unit.

## Coverage

### Longer Windows x64 replays

The game makes all strategic and combat decisions. The two campaigns retain their 2,300-second frames and now check 4,000 and 6,300 seconds as well. The four other scenarios already run for the same duration. Other military outcomes depend on the AI and the order in which cities change hands.

The 195 normal replays reached **25,033 of 35,128 eligible blocks (71.26%)**, up 227 from 24,806. 1 special entry reached 2,399 blocks. The DOS comparisons covered all 35,128 eligible blocks. The union was 100%. No blocks were excluded.

Save-based verification is **Complete**. Both builds passed the [long replay survey](../../../docs/build.md#long-replay-survey) checks.

### Earlier results

Run `uv run --locked build.py san3 --game "<game directory>" --verify --coverage` on the native host. The [coverage directory](../../../docs/build.md#guest-block-coverage) contains the exact block list, paths, per-module totals and remaining gameplay gaps.

The first scenario-start replay reached 2,312 blocks. The first inventory of 34,925 omitted callbacks in OPEN and END. An ending replay encountered 0900:4C76. Reusing the relocation list for immediate pointers as well as data tables added 203 blocks. The revised baseline is 2,312 / 35,128 (6.58%).

### Replay evidence

- The smoke test checks the opening logo, six-scenario menu, 189 map and audible FM output. The longer intro exercises playback without skipping.
- A one-player 189 campaign selects Gongsun Zan, saves through the city menu, then restarts through the launcher. The test checks slot one, Beiping's population, gold and grain, and the restored order screen. The two development cases differ only in the 16-bit gold at file offset 540. The game accepts both saves without a checksum change and offers limits of 99 and 100.
- Cold loads cover military, personnel, diplomacy, information, development, strategy, trade, special and system commands. The attack on city 5 reaches deployment at Yijing. Two expeditions send either Gongsun Yue or Gongsun Zan. The ruler's expedition also selects a governor and checks the February treasury after delegated combat. The quit case verifies MAIN result 64h and restoration of the BIOS timer vector. Officer creation opens the Chinese name picker.
- Zero-player campaigns use the original AI in all six scenarios. The long replays run for 105 minutes of game time in scenarios 1, 2, 3 and 6 and 38 minutes 20 seconds in scenarios 4 and 5. The final frames show July 194, May 199, October 206, December 210, September 222 and May 241 respectively. Dates in the battle HUD can differ from the strategy map.
- The normal victory replay occupies the last neutral city and finishes the turn. MAIN displays the unification message and exits with result zero. The launcher then runs END. The test checks the move, victory message, two ending frames, resource reads and the exit of both END and KOEI. A separate special replay skips MAIN to test the launcher's handling of a zero result.
- The path suite compares native blocks with the DOS instructions in the same relocated images. It supplies valid callback indices, drawing limits and arithmetic operands where generic register patterns cannot form a path. The special entry and path tests are counted separately from gameplay.

### Prepared saves and checks

The [save builders](../tests/saves.py) start with the game's own January 189 save. Each [replay](../tests/extended.py) runs on a separate writable copy. The tests select slot one through the keyboard or mouse menu. The host never loads guest registers from these checkpoints.

| Checkpoint | Preparation and expected result |
| --- | --- |
| Beiping and Xiangping | Transfer the last subordinate from Beiping to Xiangping. Update both city and officer lists. A variant assigns an advisor and raises ability, troops and training for military and personnel orders. |
| Last neutral city | Assign governors to cities 2–46, move reserves from large garrisons and check that the set of serving officers is unchanged and unique. Rebuild the first faction's city links and turn order. City 1 stays empty until a unit moves there in play. |
| Calendar | Change the one-based month in the slot directory and the zero-based month in the campaign together. Compare December with and without gold, food and popular support. Check January 190 after settlement. |
| Visitors | Each byte at 178–185 is a city index. Move one visitor at a time to Beiping. The game checks human control at 18F1:4E2D, then the capital and a random roll. The call at 18F1:4E5B dispatches the event via the table at DS:42BC. Confirm the audience and check the portrait and dialogue. |
| Wandering | Abandon Beiping with and without followers. The turn loop at 18F1:92D0 checks for a ruler without a city. The call at 18F1:933B leads to 381B:165D. Check the next month's movement, information, waiting and resettlement screens. |
| Yijing | Change defender strength and supplies while keeping the roster. Delegate combat, check the prisoner prompt and try recruitment, release and execution. Separate manual runs cover movement, attacks, tactics, inspection and withdrawal. |
| Two players | Create a separate save through the new-game menu. Check player flags at 5452–5453. Reload for requests for reinforcements, defender selection and manual deployment on both sides. |
| Original officers | Start with empty records on an isolated copy. Select characters, date of birth, age, sex, abilities and portrait. Check the entire saved `NBDATA.DAT` by SHA-256. Reopen it, run the new ruler's first turn, add a regular officer and restart with a subordinate. |

The city table starts at file offset 446 with 74-byte records. A city link is relative to byte 84. The head of its officer list is at offset 2 in the record. Officer indices refer to 49-byte records starting at 21,585. A next index of FFFFh ends the list. All offsets are specific to this revision and slot.

### Diplomacy regression

Offering an alliance or requesting surrender from an unmodified menu save used to abort with EMS status 83h. The portrait buffer can reside in conventional memory. MAIN still calls the mapping routine at 28B5:5BFF with page 3 and handle zero. The SAN3 host now returns the EMS manager's invalid-handle status to the game. In the original DOS instructions the wrapper returns 83h at 4683:6C49, the loop replaces AX and the caller uses its original buffer at 28B5:5C04. The two regular-build regressions check the envoy scene and the negotiation or return to the map.

### Windows x64 results

| Batch | Gameplay replays | Distinct blocks | Gameplay |
| --- | ---: | ---: | ---: |
| Initial campaign and battle tests | 65 | 16,526 | 47.05% |
| Campaigns, unification, officers, orders and prisoners | 158 | 23,910 | 68.07% |
| Visitors, wandering, staffing and additional menu choices | 185 | 24,638 | 70.14% |
| Two-player campaign and defense | 195 | 24,806 | 70.62% |

| Module | Gameplay | Special | DOS paths (distinct blocks) | Union / eligible |
| --- | ---: | ---: | ---: | ---: |
| KOEI | 32 | 32 | 63 | 63 / 63 |
| FMDRV | 512 | 468 | 636 | 636 / 636 |
| OPEN | 1,019 | 496 | 1,706 | 1,706 / 1,706 |
| MAIN | 21,841 | 0 | 30,688 | 30,688 / 30,688 |
| END | 1,402 | 1,403 | 2,035 | 2,035 / 2,035 |
| Total | 24,806 | 2,399 | 35,128 | 35,128 / 35,128 (100%) |

One special replay adds a single block beyond gameplay, END 0900:3BAE. The 16,490 DOS comparison paths contain 138,997 visits. Each module and CS:IP pair counts once. No blocks are excluded.

The Windows x64 release passed `--verify` with coverage disabled. Eleven additional cold starts repeated the coverage build's inputs for two-player aid and deployment, mouse orders, visitors, wandering, dismissal, prisoner decisions and a custom ruler with a subordinate. All 14 captured frames matched byte for byte. The campaign and officer files also matched after each replay.

### Remaining gameplay gaps

Save-based verification is complete for this revision. The remaining 10,322 blocks are still eligible. MAIN accounts for 8,847 of them.

| MAIN segment | First gap | Unreached blocks |
| --- | --- | ---: |
| 0900 | 0100 | 1,265 |
| 18F1 | 02C4 | 2,372 |
| 28B5 | 0017 | 2,706 |
| 381B | 03E7 | 1,589 |
| 4683 | 0058 | 915 |

The survey included over 700 trial replays, including different answers to the same menu, alternative troop selections and several lengths of AI play. Some alternative input sequences reached additional prompts without a distinct verified outcome. Only the retained cases contribute to the table. For menu-only replays the assertion covers the visible prompt. Outcomes beyond that prompt remain unverified.

Strategic saves cannot capture a cursor position, a battle already in progress, a particular opponent's reaction or an ongoing audience. For example, the branch at 381B:7B2D gates the tactical selection call at 381B:7B5F into 4683:43E0. Reproducing a specific selection requires reaching that state again through deployment and intervening orders. The visitor callbacks also test the current city, officer lists and random decisions after loading. Further save edits alone cannot select those internal branches. Outside MAIN the gaps include shell errors, FM services and unused intro and ending paths.

A continuous campaign from a historical start to unification, every ruler and succession event, every tactical and duel outcome, physical sound hardware and other platforms remain unverified.

### Generator review

MAIN uses CX for the offset of some far callbacks before loading the relocated segment into DX. The generator enables the optional `cx_dx` candidate form only for that image. A second pattern at 381B:92B6 indexes a 17-entry switch after testing the low bit and rejecting offsets greater than 32. pcrecomp recognizes that shared guard without a site-specific override. The unpacker, hashes, DOS vectors, data ranges, fixed graphics tables and writable glyph encodings depend on this revision and stay local. All five generated translation units, the image table and the block list matched byte for byte across the extraction.

The disassembly tests cover both patterns. The regular Windows builds of SAN3 and SAN4PK passed `--verify`. After integrating the concurrent pcrecomp change, all seven generated SAN3 files and all eight generated SAN4PK files matched the verified builds byte for byte. SAN3 also passed its regular replays again with coverage disabled.
