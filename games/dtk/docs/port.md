# Dragon Sango port notes

## Installation and revision

The tested Traditional Chinese installation has a May 1996 campaign and ten numbered save files. [The generator](../generate.py) checks the SHA-256 of each executable image before using offsets. It accepts this revision only.

| Child | Size in bytes | Relocated base | Entry | Initial stack |
| --- | ---: | ---: | ---: | ---: |
| SANGOW.XXX | 864551 | 400000 | 4963E0 | 4E1A40 |
| SANBEGIN.XXX | 432608 | 500000 | 535220 | 5684E0 |
| SANEND.XXX | 428287 | 600000 | 634FD0 | 658490 |

`PLAY.BAT` starts UniVBE and `SANMAIN.EXE`. The native host follows the launch sequence at offset 2145h in the MZ load image. It plays the 91 frames of `TAIGEI.FLI`, runs the introduction and starts the campaign. The comparison at 219Bh starts the ending only after a campaign return value of 42h. Each child gets fresh DOS32 state and the original launch argument.

The generator assigns disjoint linear addresses to the three LE images. It discovers code from relocated pointers, stack checks, virtual methods, destructor lists, interrupt stubs and Watcom library callbacks. The leading dword 3 in the Watcom destructor lists is independent of the record count. In SANGOW, offsets 10h, 7A90h and 96954h have one, 32 and three pairs respectively. The port supplies these counts and locations. pcrecomp validates the paired LE fixups and separates relocated callback arguments from virtual table addresses. The new game path also needs the stream callback at 494BD0h. Missing dispatch targets stop execution. Only the reference suite runs Unicorn.

The native host supplies VBE graphics, mouse motion, keyboard input, file I/O and Miles driver services. The game reads its own graphics and music files. The host maps the three copies of the Miles wrappers to XMIDI playback and PCM mixing. It does not load the DOS sound drivers or configuration tools.

## Playing

Keep the packaged resources and libraries next to `DtkPort.exe`. Use a writable copy. The game updates `DATA/SANDATA0.SAV` through `DATA/SANDATA9.SAV` in place. Keep all ten files, including empty slots.

- Press a key to skip the studio logo. Press Escape during the illustrated introduction to advance to the title.
- Click a menu item and use the check mark to confirm. At the original manual prompt, pressing Enter advances in this release. The optional `SANGOW.COM` resident utility is not loaded.
- Click in the city to move. Use 系統 in the lower right to save, load or quit.
- F11 and Alt+Enter toggle fullscreen. See [display and audio settings](../../../docs/build.md#desktop-settings).

## Coverage

### Longer Windows x64 replays

The November deployment uses the game-written city save and assigns 2,000, 7,000 or 10,000 troops. Each route checks the battle at retrace 24,500 and the map after nine more sets of orders at 58,000. The tests leave the opening and ending inventories unchanged. Other events depend on the resulting ownership and army locations.

The 92 normal replays reached **20,945 of 73,906 eligible blocks (28.34%)**, up 54 from 20,891. There were no special entries. The DOS comparisons covered all 73,906 eligible blocks. The union was 100%. No blocks were excluded.

Save-based verification is **Complete**. Both builds passed the [long replay survey](../../../docs/build.md#long-replay-survey) checks.

### Windows x64 follow-up

After freeing the previous list at 0045C341h, SANGOW skips replacement when the new record count is zero. The host clears the stale pointer at 0045C346h in that case. Otherwise 0045C428h can free the live NWAR1.0MP buffer and the renderer reads music bytes as tiles. The new regression plays nine monthly rests from the game’s own city save, selects an officer, assigns 5,000 troops and checks deployment, combat and the return to the map. A second route leaves the city undefended. Replays also vary loyalty, ownership and winter dates. The palace checkpoints now show the correct floors. Later tactical orders, AI choices and events remain dependent on transient state. The campaign alone reached 18,206 of 38,571 blocks (47.20%). The opening and ending retained their previous totals.

The 89 normal replays reached **20,891 of 73,906 eligible blocks (28.27%)**. There were no special entries. The suite compared all 73,906 eligible blocks using individual x86 reference fixtures. The union was 100%. No blocks were excluded.

Save-based verification is **Complete** for this revision. The [verification runs](../../../docs/build.md#startup-and-save-survey) used fresh copies with and without counters.

### Previous results

On Windows x64, run `uv run --locked build.py dtk --game "D:\DOS\DTK" --verify --coverage`. The initial new game, cold reload and special ending suite reached 7,304 of 73,906 blocks through gameplay (9.88%). A separate ending run reached 1,147 blocks. All 73,906 compiled blocks matched an x86 reference fixture.

The second batch (seven replays) reached 11,777 blocks through gameplay (15.94%), including departure, travel, battle and treasure. A direct ending entry accounted for 1,147 special hits. The next batch replaced that special entry with a menu load followed by normal month-end processing. All 49 replays used ordinary input and reached 19,618 blocks (26.54%). The opening reached 1,343 of 17,686 blocks, the campaign 16,937 of 38,571, and the ending 1,338 of 17,649. All 73,906 blocks matched the DOS reference, with no exclusions.

The next 73-case run reached 20,359 blocks (27.55%). The last ten variations added 30 blocks through a different ending key sequence, conversations, status panels, palace rest, a gate and terrain checks. The opening replay shared by the two batches counts once.

| Windows x64, 83 normal replays | Gameplay | Special | DOS comparisons | Union | Eligible |
| --- | ---: | ---: | ---: | ---: | ---: |
| SANGOW | 17,704 (45.90%) | 0 | 38,571 | 38,571 | 38,571 |
| SANBEGIN | 1,343 (7.59%) | 0 | 17,686 | 17,686 | 17,686 |
| SANEND | 1,342 (7.60%) | 0 | 17,649 | 17,649 | 17,649 |
| Total | 20,389 (27.59%) | 0 | 73,906 | 73,906 (100%) | 73,906 |

No blocks were excluded. The 53,517 gameplay gaps include 32,650 in the opening and ending alone. Within the campaign, the Miles region from 435420h to 444470h accounts for 3,708 gaps, and the Watcom tail starting at 494AACh accounts for 2,668. All linear ranges use an exclusive upper bound. The reference tests count each block only once in the union.

### Routes and evidence

[Campaign replays](../tests/verify.py) verify the 91-frame logo, title, biography, opening city and a cold reload. The game saves the date, 88,000 grain and 15,000 troops to slot 1. It takes four officers through the gate, crosses a pass and saves again on the coast. On slot 2 replays the header position at byte 43 and five 71-byte actor records starting at 287 move together. A Beiping battle covers deployment, movement and a delegated defeat. A treasure at (208, 94) gives 5,000 grain within Manhattan distance two. The comparison at 40E34Bh rejects distance three. The tests check the PCM effect and the empty second search.

[Additional replays](../tests/orders.py) play the full introduction and change the ruler through the menu. They exercise the palace budget, recruitment, training, territorial, personnel and diplomacy dialogs, a cave, a village, inventory, unit status, attack, strategy, retreat and monthly changes. December 191 rolls into January 192. Another replay processes six months with continuous input. These checks include refusals and canceled dialogs. They do not imply success in every negotiation.

The 46 city records begin at file offset 1707 with stride 86. At 41584Fh the game compares each owner to the player's officer number. The same normal rest command with 45 or 46 cities belonging to the player leads to distinct outcomes. In the second case the test requires return 42h from SANGOW, the actual transition to SANEND, a credits frame and a clean return. Both results start from prepared saves. A continuous campaign from the opening to victory remains untested.

The constructor leaves the Miles effects switch unset. Options update it at 435922h. The host mirrors the saved flag at 435770h so effects work immediately after loading. Block comparisons use isolated registers, memory, defined flags and I/O events. They cover the generated dispatch cases, independently of host driver behavior or story progression.

### Follow-up survey

The follow-up covers conversations in the city and countryside, low food, an empty treasury, advisers, the map list, audio settings and defending forces of different sizes. In the options case the expected image comes from the music switch. A later save-list image includes the owner's other slots and depends on which replays have already run in that directory.

For bridge construction, file offsets 221 and 229 hold the bridge count and gold. Place the formation at (276, 135) facing west. The original BIGMAP.0MP contains three water tiles (51, 53, 50) followed by land. SANGOW checks 5,000 gold at 40ED03h and charges it at 40EE71h. Saving again through the menu gives the following results.

| Starting gold | Ending gold | Bridges | PCM |
| ---: | ---: | ---: | --- |
| 4,999 | 4,999 | 0 | Silent |
| 5,000 | 0 | 1 | Bridge sound |
| 5,001 | 1 | 1 | Bridge sound |

Save-based verification is **Complete** for this survey. The final union includes every unique hit observed in the exploratory replay bitmaps. A fresh copy of the regular build reproduced the full opening, both month-end outcomes, budgeting, three bridge cases, village conversation and melee. Further reliable cases would require long, state-dependent play or control over transient actions outside the save format.

The remaining large campaign gaps include multi-party dialogue and scripted events (40C460h and 432E00h), monthly AI decisions (41ED80h and 421BC0h), and battle choices (415F70h, 418530h and 42B240h). Those depend on combinations of live NPC positions, script progress, changing enemy orders, active units and random events. The save writer at 404A70h serializes the campaign and party but does not preserve a running dialog, tactical command or AI call stack. The survey varied city ownership, dates, resources, officer loyalty, formations, defenders and monthly inputs. Other cave entrances reused the tested path, as did additional village visits. A 40,000-retrace automatic battle went past turn 50 with little additional coverage.

The opening and ending both link their own copies of the sound, graphics and compiler libraries. The port supplies the Miles device services itself. A game save cannot select those internal DOS driver routines or alternate BIOS and error paths. All remain in the denominator. The survey does not establish that any unvisited instruction is dead, or that every duel, ruler, rare event and campaign outcome works. Only Windows x64 was exercised.

### Toolchain verification

After the save survey, [pcrecomp 6b0523d](https://github.com/soarqin/pcrecomp/commit/6b0523d369dee2f06ad3894612ab307b4e110f27) added the LE callback and Watcom destructor helpers. The load menu checks all slots. Five initial replay maps differed at 48FF71h, which labels overworld positions in a companion slot. Restoring both saves before every load removed that dependence on execution order.

The pre-change and post-change Windows executables then produced identical sets of 83 gameplay bitmaps, including multiplicities. The block inventory, 73,906 reference results, coverage summary and gap report were byte-identical. The regular Windows build passed all 83 replays with counters off. Magic Dynasty kept its 23,828-block inventory and passed its full verification suite.
