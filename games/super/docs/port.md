# Super desktop port

## Supported release

The tested installation contains the Traditional Chinese 1996 U&J version 1.70 of `SUPER.EXE`. Use the CD configuration with `CD/SUPER.cue`, `Track01.iso` and `Track02.ogg` through `Track24.ogg`. The generator checks the executable against the SHA-256 in [generate.py](../generate.py). Full verification checks the ISO as well.

Use the mouse to select commands, and Escape to skip the opening or back out of menus. F11 or Alt+Enter toggles fullscreen. The game uses a 320 × 200 VGA screen. See [desktop window size](../../../docs/build.md#desktop-window-size) for scaling options.

The packaged assets contain a blank `FILE.IND`. To use existing saves, copy the matching `FILE.IND` and `UJ01.SAV` through `UJ10.SAV` files that exist into a separate play directory. Never stage over the only copy of your saves. Slots nine and ten hold automatic saves. At the title screen choose Load, select a row with Up or Down and press Space. With the mouse, wait for the row to turn red before clicking. A click can confirm the previously highlighted slot if the selection has not yet followed the pointer.

## Translation

The DOS/4GW program contains an LE image. The loader relocates it to `00400000`, with entry `0045c6b8` and initial ESP `00495db0`. pcrecomp supplies [flat block discovery, instruction lifting and the DOS32 runtime](https://github.com/soarqin/pcrecomp/blob/0a67ed91e79397b3a958d54a179528b2cd0bb9cd/docs/DOS32.md#flat-basic-blocks).

The game generator adds the mouse, keyboard and timer handlers, Watcom callbacks, relocated code pointers, function entries, driver wrappers and all 256 interrupt stubs. It checks gaps before the Watcom library at `0045be10` for padding, jump tables and driver data. Every inline table target must have a dispatch case. The Watcom library is translated from discovered control flow and registered entries. Unreferenced library bytes and data outside that graph have no dispatch cases.

Generated C pages use a linear EIP and guest return addresses. An unknown destination stops execution with the current EIP and ESP. The executable uses native code throughout. Unicorn runs only in tests. The game opens the original DIGPAK and MIDPAK files. The port supplies their interrupt services for PCM and XMIDI and uses the CUE for CD audio. The external DOS extender, setup utilities and resident real-mode COM drivers are outside the translated game.

## Reproducing verification

Run the [normal build](../README.md#build) or use the following command for an instrumented build. Run a regular build again before playing or installing.

```powershell
uv run --locked build.py super --game "$game" --verify --coverage
```

The game suite starts with empty slots in an isolated copy. Three processes create and verify a reusable save.

1. Select New Game, pass the opening movie and first dialogue, enter battle, then save through the System menu. Verify the 4,885-byte save and first 15-byte directory record. Set the volume dword at offset 8 to 40 in the copy.
2. Load slot one from the title screen. Check the volume, map and command menu. Save to slot two and compare the header and directory record. Remove the first save from the test copy.
3. Restart, load slot two and issue automatic battle commands. Check the restored volume, enemy attack, turn-three reinforcements, experience award and command menu on turn four. The suite checks frame hashes, PCM and MIDI activity, and CD tracks 2 and 7.

### Campaign replays

The suite builds each scenario from the second slot or a later autosave. [Save helpers](../tests/saves.py) parse both variable-length armies and rebuild the first slot of the 150-byte directory. The 61-byte header includes the current chapter, turn, next chapter, alternate chapter and cave discovery flag. Each army stores a count, 428 bytes per unit, funds, 225 item counts and a 39-byte tail. A malformed length fails the test.

Every [scenario](../tests/scenarios.py) launches a fresh process and selects a save at the title screen. The runner links immutable assets from an isolated package where the filesystem permits it. Each case has its own configuration, saves, scratch files, input trace and frame captures. The tests send normal mouse and keyboard input. They never set a guest instruction pointer.

- Win the opening battle, enter chapter 2, inspect deployment and take the field. Check the turn limit, three class promotions, ranged weapons and automatic spell selection. Check the promoted class and level in the new turn save.
- Buy and sell equipment, change gear, inspect the roster and magic descriptions, donate at the church and attempt revival with and without enough money. Exercise item targeting and rejection, six schools of seven spell slots and four summons. A separate teleport case selects the hero, chooses a free destination and confirms the move.
- Construct intermissions for different routes and deploy. Load the resulting slot-nine battle saves for chapters 3 through 34 and caves 36 through 46 in fresh copies. For the cave cases the chapter-three victory fixture sets the discovery flag and selects the desired alternate chapter. The game displays its cave prompt, loads the chosen map and writes the autosave.
- Use slot ten from the previous run to continue the large allied battle in chapter 13 through turn six and defeat, and chapter 24 through turn three. These saves pass unchanged to the next process. Each process rebuilds the slot directory around the selected record.
- Exercise story transitions 47 through 51. The chapter 35 victory fixture takes the final enemy identity and successor from `STAGE.BIN` and reduces the enemy to one hit point. Follow both choices in the chapter 52 epilogue. The game needs a writable `$$$.SWP` file during this sequence.

### Checks against written saves

The [discovery replays](../tests/discoveries.py) start one move from an event. Move onto the tile, rest and save to slot two. Check the final coordinates, HP, flags and all 225 item counts.

- In chapter 1, picking up the herb changes counts of 3, 98 and 99 to 4, 99 and 99. The treasure disappears in all three runs. Chapter 3 checks two other chests. Chapter 7 checks discovery at (16, 14) with the cave flag clear and already set. Reload the mid-turn save in a fresh process. The unit scan at `00403798` skips the hero who has rested and selects the other member.
- In chapter 10, the trap halves HP, rounded down with a minimum of one. Starting values of 1, 2, 3, 4 and 45 give 1, 1, 1, 2 and 22. In chapter 25, compare taking the sword as the hero with a companion's refusal, victory and defeat.
- At the church, `00458364` checks a signed word 35 bytes into the army's trailing record. Use 24 and 25 points with item 23 absent, in stock, equipped on either member or in both places. At 25 the game changes item 23 to 122. Compare the inventory and both equipped weapons in the chapter 3 deployment save.
- In chapter 15, sparing and defeating the opponent both start turn two. Check the choice flag and enemy status in slot ten. Also test dialogue choices in chapters 19 and 26, victory routes including 28 to 29, 43 to 24 and 44 to 30, and retreats from caves 36 and 38. Continue eight more battles from turn-two saves and six from turn-three saves.
- In chapter 29, advance into turns seven, eight and nine. Only turn eight triggers the reinforcements and experience award at `0044F4CF`. Check both promotion choices and the class, level, experience and HP of members 2 and 16 in the turn save and a manual save.

The [navigation replays](../tests/navigation.py) cover roster scrolling, deployment, spell and item targeting with the keyboard, and the save-name editor. A tenth typed character replaces the ninth. Check the entire directory and every save after editing, cancelling or selecting an occupied slot.

### Replay evidence

The [runner](../tests/campaign.py) checks the title image, exit tick, volume, chapter and turn. It hashes all captured frames in event order, then checks the ordered case names and digests for each group. A failure leaves evidence under `.work/super/campaign-*/`. Use `campaign.tsv` to locate the case, then inspect its `trace.txt` and frames. The coverage build also records each replay’s block count and the number of new blocks it added in suite order. Repeated blocks contribute once to the gameplay total.

### Reference comparison

The frame hashes are regression baselines from the native port. The independent x86 comparison runs each eligible block in isolation against relocated DOS instructions. It uses the same generated C objects as the executable, linked to a test-only module. For each reference state it checks the actual block hit, next EIP, eight integer registers, selected defined flags, reference writes and an interrupt and port event checksum. The test restores memory and registers between probes. A fault in the reference can select a different initial state. A comparison mismatch always fails. The INT 6 stub is modeled as an interrupt event because Unicorn rejects the software interrupt.

## Coverage

### Longer Windows x64 replays

The added routes start from chapter autosaves and issue six sets of automatic orders through 39,122 retraces. They cover promotion, defeat, return to title and the command menu. They check the guest stage and turn as well as the ordered frames. Later choices depend on surviving units and promotion prompts.

The 333 normal replays reached **20,667 of 29,864 eligible blocks (69.20%)**, up 15 from 20,652. There were no special entries. The DOS comparisons covered all 29,864 eligible blocks. The union was 100%. Exclusions remained at 13.

Save-based verification is **Complete**. Both builds passed the [long replay survey](../../../docs/build.md#long-replay-survey) checks.

### Earlier results

The Windows x64 build generated 129,455 instructions in 29,877 blocks. The opening and two cold loads reached 9,984 blocks. Another 326 campaign replays added 10,668 distinct blocks and checked 3,125 frames. All 329 replays use normal input. There are no special entries. The 13 exclusions below are unchanged.

| Source | Unique eligible blocks | Coverage |
| --- | ---: | ---: |
| Gameplay replays | 20,652 / 29,864 | 69.15% |
| Compared with x86 | 29,864 / 29,864 | 100.00% |
| Union | 29,864 / 29,864 | 100.00% |

The report directory under `.work/super/coverage-*/` contains the full map in `blocks.txt`, replay bitmaps, `probes.tsv` with the fixture and successor per comparison, `summary.csv` and `uncovered.md` with gameplay gaps.

### Save-based survey

The 113 new campaign cases add 1,220 gameplay blocks. The regular build reproduced 740 frames in 59 selected cases. The slot directories and saves matched byte for byte. A separate check ran the original x86 instructions for the five trap HP values, three herb counts, twelve church visits and seven chapter 29 transitions. It compared the resulting HP, item counts and branch decisions with the native runs.

Save-based verification is complete for this release on Windows x64. The survey tried 608 variations, including deployment, later turns, victory and retreat, item quantities, promotion choices and keyboard timing. The retained suite covers all blocks seen in 598 of them. Seven unmodified mid-turn saves reproduced the unit-scan branches without changing the order of the party.

Ten exploratory variations used unverified unit ordering, a duplicate identity, excessive HP or an uncertain starting tile. Four blocks seen only with excessive HP or the uncertain tile (`004076F7`, `004192D5`, `00408FC8` and `004107CD`) remain eligible and outside the gameplay count. The survey found no further reproducible gains from verified save states and normal input.

### Remaining gameplay gaps

The independent comparison accounts for the remaining 9,212 blocks. Of these, 2,963 lie at or above `0045AE18`, including runtime and interrupt handlers. The following checks explain why changing a normal save did not reach several other groups.

- **Treasure.** The loader at `00447202` takes the first matching treasure record in `SHOP.BIN`. All 44 checked save lists match, including chapter 6 with a second empty record and chapter 28 with no record. Of the 225 item definitions in the second section of the CD's `SUPER.DAT`, only item 90 has the value 39 at offset 25. None of the 155 entries in the 46 treasure records gives that item. The extra reward at `00415E6F` therefore lacks a matching pickup in the checked data.
- **Startup and developer commands.** The 86 blocks at `0044831C–0044870F` depend on a command-line option checked before loading. The 371 blocks at `0044F892–004509BE` require developer mode. The checks at `0044E083` and `00454CDE` read a flag set after a text comparison at `00450C03`. The survey left these modes off.
- **File errors.** Calls at `004005FC` and `00400630` lead to the error handler at `00436637` on failed opens or short reads. The survey kept the game files intact. No error path or uncertain target was removed from the inventory.

The traces include all 52 stage identifiers, including transitions and the epilogue. Prepared saves skip intervening story and party progression. Continuous campaign play, some spell effects and side quests, exact audio fidelity and other platforms remain unverified. Block coverage alone cannot establish all branch outcomes or floating-point states.

The DOS32 host logs unsupported probes for DOS DBCS information, vendor video BIOS functions and VGA bank port `03cd`. The tested configuration continues in standard VGA mode.

## Exclusions

All 13 entries below are compiled. Each immediately follows an unconditional jump. They are redundant branches or discarded cleanup sequences with no incoming direct edge, fallthrough, registered entry, table pointer or relocation into the block. Generation verifies the preceding jump destination and incoming references. A replay hitting an excluded block fails coverage.

| Excluded entry | Preceding JMP | Destination |
| --- | --- | --- |
| `00405192` | `0040518d` | `00404e25` |
| `00407545` | `00407543` | `00407516` |
| `00407575` | `00407573` | `00407516` |
| `004098cf` | `004098cd` | `004098d9` |
| `0041610f` | `0041610d` | `004160ae` |
| `00443a8b` | `00443a89` | `00443a1c` |
| `00445a50` | `00445a4e` | `00445a5d` |
| `0044d05c` | `0044d05a` | `0044cfe1` |
| `0044e5df` | `0044e5dd` | `0044e567` |
| `004521b5` | `004521b3` | `0045217e` |
| `004521c9` | `004521c7` | `0045217e` |
| `0045ba11` | `0045ba0f` | `0045ba04` |
| `0045bdc6` | `0045bdc4` | `0045bdb9` |
