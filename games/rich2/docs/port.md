# Richman 2 port

## Playing

Keep the native executable, SDL3, Nuked-OPL3, `dosports.ini` and the original data together in a writable directory. The game locates files beside the executable. See the [desktop settings](../../../docs/build.md#desktop-settings).

- Press Enter during the Softstar introduction. Click through the instructions and choose the first option on the title screen for a Taiwan game. The second option opens map and character selection. Use the left and right choices to rotate the characters, select players and finish selection. The third option opens help.
- Left-click the top bar to roll, inspect players and markets, use cards or open the progress and options menus. The progress menu has save and load submenus, each with six slots. The options menu controls effects, music, restart, speed, computer play and exit. Confirm exit with Yes.
- F11 or Alt+Enter toggles fullscreen. The original mouse driver reports twice the pixel X coordinate. Y is already in screen pixels.

## Input and translation

`RICH.BAT` runs the JGAME and JS3 joystick utilities before `SS.EXE`. The port uses SDL mouse and keyboard input. It starts SS, which plays `SS.YJA` with `SS.MUS`, then invokes `RUN.EXE`. Keep the original RUN file because the QuickBASIC loader opens it before DOS EXEC. Artwork, text, board data, music and speech remain in the original files.

| Program | SHA-256 | Entry at load segment 0500h | Relocated bytes |
| --- | --- | --- | ---: |
| SS.EXE | `61c0b4985b006cf1f3d610a85162538fa806f24783a904619adc9c40bb178055` | `059A:0826` | 72,608 |
| RUN.EXE | `ac2bf9c5432a70d781164bd069108aac6eaf806a90fdea35f2c9538446a14f48` | `286A:09D2` | 215,456 |

[Generation](../generate.py) checks both hashes before using offsets. The outer LZ loaders need the end of the last sector beyond the MZ byte count. Neither outer image has relocations. Unicorn expands each to the entry of an inner EXEPACK image. The pinned unpacker and loader recover the relocated program, stack and relocation sites. The [reference test](../tests/reference.py) independently runs both full DOS loader chains to the BASIC entries and compares every byte, the entry, stack and PSP registers.

Both programs occupy the same arena. The host recognizes QuickBASIC's copied overlay stub and switches to the statically compiled RUN image. The compiled dispatcher includes the BASIC ON GOTO and GOSUB tables, heap visitors, screen descriptors, software floating-point runtime, YJA drawing routines, music and DSP handlers. The Sound Blaster probe writes the final function 6 offset through DMA. The port uses the shared DSP E2h implementation. Normal play requires neither Unicorn nor a DOS installation.

## Saves

The six writable files are `SAVE_1.DSK` through `SAVE_6.DSK`. The original `SAVE_7.DSK`, `SAVE_8.DSK` and `SAVE_9.DSK` supply the Taiwan, Hong Kong and Taipei maps. The suite stages those templates and seeds all personal slots from Taiwan. It never copies a player's own saves into a test.

[Save fixtures](../tests/saves.py) preserve the seven-byte BSAVE header and the directory beginning at byte 7. Its first eight words locate word-aligned RLE streams relative to the payload. Each stream starts with a packet count. The low seven bits of a control byte encode length minus one. Bit 7 selects a literal run. Otherwise the next byte repeats. The encoder updates the payload size and offsets and decodes each result again. The game supplies the remaining header fields. The suite uses the ordinary load menu in a new process for each prepared position.

## Coverage

### Longer Windows x64 replays

The suite retains the earlier checkpoints and checks the boards again at 850, 1,120 and 1,500 seconds. These games start at the title, select automatic play and keep their original player settings. Later purchases and character interactions still depend on the rolls and player decisions.

The 68 normal replays reached **13,864 of 20,384 eligible blocks (68.01%)**, up 150 from 13,714. There were no special entries. The DOS comparisons covered all 20,384 eligible blocks. The union was 100%. Exclusions remained at 30.

Save-based verification is **Complete**. Both builds passed the [long replay survey](../../../docs/build.md#long-replay-survey) checks.

### Earlier results

Save-based verification is **Complete** on Windows x64. The project revision is `aab2e23dacad1e955a00335ba02755ae9b2e5252`. The pcrecomp pin is `49c23867de677a25996ab5f921de4f1bc70ea10e`.

The initial save, exit and cold load reached 6,914 of 20,384 eligible blocks (33.92%). The three-board pass reached 11,868 (58.22%). Prepared endings, cards and road destinations reached 13,277 (65.13%). Settings, character selection and alternate dates brought the retained suite to 13,714 (67.28%).

### What the replays check

- [Smoke](../tests/smoke.py) follows the introduction through the title to the Taiwan board, saves, exits through the menu and loads the result in another process. It checks the save and reload frames separately. The longer suite also buys a 2,200 lot and checks 22,800 cash and day two in the resulting save.
- [Board replays](../tests/verify.py) cover all three maps, computer play, player selection in both directions, sound and speed controls, title help, restart, accepting and refusing a purchase, and the 2,199 and 2,200 cash cases. A 2,201 case with a different roll exercises the bank. The tests check rendered frames, resource reads, OPL activity, PCM and peak output.
- [Prepared positions](../tests/scenarios.py) move the player with the matching road index, heading and occupancy entry. They cover buying and reselling a card, bidding, withdrawing money, buying and selling shares, catching coins, and winning and losing casino bets. First- and second-day hands cover card selection, player targeting, obstacles, financial effects and property actions.
- Prepared endings begin with two active players on the selected map, one with a single dollar and no deposit. January 30 starts cross from Taiwan to Hong Kong and from Hong Kong to Taipei. In Taipei the winning routes start on January 30 and December 31. They check the victory sequence, `R4.YJA` and credits. The losing route starts on December 31, plays the speech and animations and tries both retry and exit. These are separate games. A continuous campaign from day one through all three boards was not tested.

### Block results

The Windows x64 suite ran 68 ordinary launches and menu loads. There are no special entries. Coverage uses the ordered inventory emitted by the generator. The DOS comparison checks registers, defined flags, memory, I/O and control flow in the compiled dispatcher. The 9,513 paths made 91,292 block visits.

| Program | Gameplay | Special | DOS comparison | Union | Eligible |
| --- | ---: | ---: | ---: | ---: | ---: |
| SS | 2,161 | 0 | 4,479 | 4,479 | 4,479 |
| RUN | 11,553 | 0 | 15,905 | 15,905 | 15,905 |
| Total | 13,714 (67.28%) | 0 | 20,384 | 20,384 (100%) | 20,384 |

The only exclusions are 15 hardware coprocessor blocks per program, listed in [DEAD_BLOCKS](../generate.py). INT 11h always reports no x87. Both copies of the linked math library use the software route, including the interrupt handlers at `0CB9:0BA0` and `2932:0BA0`. The unused hardware alternatives still trap on entry. No other gaps are excluded.

### Reproduction and baseline

From the repository root, set `$game` to the original installation and run these commands in order.

```powershell
.\build.cmd rich2 --game "$game" --test
.\build.cmd rich2 --game "$game" --verify --coverage
.\build.cmd rich2 --game "$game" --verify
```

The instrumented and regular Release builds reproduced all 119 frame checks. The two runs also matched on the retained raw frames, final traces, replay inputs and slot-one files in all 67 pairs of isolated directories. The first directory in each suite spans the save and its cold reload.

The local baseline is `.work/rich2/coverage-yh9vew6t/`. It contains the ordered inventory, 68 gameplay bitmaps, per-block visits, DOS paths, replay comparison digests, summary and uncovered addresses. The inventory SHA-256 starts with `a0a4e008695a5a42`. Each new coverage run prints its own directory. Generated artifacts and original game files stay outside Git.

### Remaining gameplay gaps

The 6,670 blocks below are represented by DOS comparisons. Reaching all of them in ordinary gameplay would require different hardware, exceptional inputs or transient combinations of game state. The pairs below are guest CS:IP values, with SS as module 0 and RUN as module 1.

| Group and examples | Observation and limit |
| --- | --- |
| SS sequence and files, `0500:0352`, `0500:0570`, `0500:0821`, `13DD:0043` | Replayed the entire introduction and interrupted it with Enter. Its remaining branches include frame timing, a sequence flag at DS:0162 and file failure. A board save takes effect after this program has exited. |
| RUN start and drive handling, `0500:05BC`, `0500:066B`, `33EB:0091` | The game tests for a drive below C: and a missing mouse vector. Both EXEs run with a C: directory and the host mouse. Reading other original media or substituting BIOS hardware is outside a menu replay. |
| RUN interaction, `0500:2849`, `0500:5C9A`, `0500:605B`, `0500:8CAA`, `0500:9693`, `0500:A11A` | Tried both mouse buttons, human and computer turns, alternate bids, card hands on empty and occupied streets, stock orders and both casino outcomes. Some branches require human control at the instant a particular event is chosen. Other branches need a particular eligible owner, effect and target at once. The save menu is unavailable inside these prompts. Editing the active choice or event stack would bypass the menu route. |
| RUN player and event calculations, `11ED:4CF0`, `11ED:4F82`, `11ED:E56D`, `11ED:ECF0`, `11ED:EF39` | Tried one-dollar and wealthy players, both sides of the purchase threshold, multiple maps, adjacent January starts, year-end and computer play for up to 790 game seconds. The remaining calculations depend on the active player's position, a pending effect, random choices or intermediate arithmetic. No stable saved trigger was identified for the remaining combinations. |
| Graphics and resource routines, SS `0FED:35A2`, `13D2:0072`, RUN `2C9E:00B5`, `2DFD:0040`, `2E3B:003A`, `33CF:00A4` | Full intro and ending movies, both portrait directions, map changes, sprites, card and board screens exercise the supplied assets. Other packet lengths, clipping over the screen edges and decoder commands depend on asset bytes or exact drawing coordinates. The save tests already vary compressed lengths. Altering the artwork or stream commands would change the source material. |
| QuickBASIC, SS `059A:009B`, `0628:3DA2`, `0628:655D`, RUN `21BE:2387`, `21BE:68B3`, `286A:0073` | Normal load, save, restart, credits and exit exercise the successful file, heap and display paths. Remaining runtime routines include DOS errors, device handling, heap layouts and other screen operations. Disk failures and different DOS memory layouts cannot be selected with a valid save. |
| Floating point and numeric support, SS `0CB9:003E`, `0F11:004F`, RUN `2932:003E`, `2B8A:004F` | Market, balance, tax, dice and monthly calculations use only some operand types and ranges. Other arithmetic modes, exceptional values and operand encodings depend on instructions or invalid numeric inputs. |
| Keyboard, timer and audio, SS `0FE6:003D`, `1407:0705`, RUN `2E72:0041`, `3404:06FF`, `359E:014B`, `359E:0B1A` | The desktop keyboard supplies the BIOS ring directly. Music, speech, end scenes and setting changes exercise normal driver commands. Remaining paths include raw IRQ1 processing, other RIX and CT-VOICE commands, XMS and hardware failures. The host exposes conventional memory for samples. A save cannot change the hardware probe results. |

Other platforms, joystick configuration utilities and all possible player, property and random event combinations are untested. Only the executable revisions above were verified.
