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

The [runner](../tests/campaign.py) checks the title image, exit tick, volume, chapter and turn. It hashes all captured frames in event order, then checks the ordered case names and digests for each group. A failure leaves evidence under `.work/super/campaign-*/`. Use `campaign.tsv` to locate the case, then inspect its `trace.txt` and frames. The coverage build also records each replay’s block count and the number of new blocks it added in suite order. Repeated blocks contribute once to the gameplay total.

### Reference comparison

The frame hashes are regression baselines from the native port. The independent x86 comparison runs each eligible block in isolation against relocated DOS instructions. It uses the same generated C objects as the executable, linked to a test-only module. For each reference state it checks the actual block hit, next EIP, eight integer registers, selected defined flags, reference writes and an interrupt and port event checksum. The test restores memory and registers between probes. A fault in the reference can select a different initial state. A comparison mismatch always fails. The INT 6 stub is modeled as an interrupt event because Unicorn rejects the software interrupt.

## Coverage

The Windows x64 build generated 129,455 instructions in 29,877 blocks. The 216 normal replays and separate block comparisons overlap. The opening and two cold loads reached 9,984 blocks. The 213 additional campaign replays added 9,448 distinct blocks and checked 1,793 frames.

| Source | Unique eligible blocks | Coverage |
| --- | ---: | ---: |
| Gameplay replays | 19,432 / 29,864 | 65.07% |
| Compared with x86 | 29,864 / 29,864 | 100.00% |
| Union | 29,864 / 29,864 | 100.00% |

The report directory under `.work/super/coverage-*/` contains the full map in `blocks.txt`, replay bitmaps, `probes.tsv` with the fixture and successor per comparison, `summary.csv` and `uncovered.md` with gameplay gaps.

The remaining 10,432 blocks were reached only by isolated comparison. No special entry contributed to the replay total. The traces include all 52 stage identifiers, including story transitions and the epilogue. The constructed saves skip intervening story and party progression. These tests leave continuous campaign progression, some spell effects and side quests, exact audio fidelity and other platforms unverified. Basic block coverage alone does not establish all branch outcomes or floating-point states.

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
