# Emperor desktop port

## Running the game

Use the [build instructions](../README.md#build) to prepare a separate writable folder. The game looks for files beside the executable. Right-click during the opening film to reach the title menu. Choose the right button to start a reign or the left button to continue. Save slots run from right to left.

In the palace, click the small blue circle at the upper left to open settings. The two rightmost buttons save and load. Keep a backup before replacing a slot. The five files are named `KING1.SAV` through `KING5.SAV`. F11 or Alt+Enter toggles fullscreen.

## Original installation

`P.BAT` invokes `VMM.BAT` to select the DOS extender configuration, then starts `SKING.EXE`. The supported file is 859,145 bytes with SHA-256 `48103d169240f108878f0ff842e3c55c176792e2bfc82e0c8b69055bb81f478a`. Generation reads and relocates its LE image at 00400000. Execution starts at 0048ABB8 with ESP 004EF660. The port needs neither DOS4GW.EXE nor the swap file.

The generator follows relocated callbacks, Watcom stack-check prologues, the int386 stubs and the timer and floating-point vectors. The pcrecomp discovery pass checks gaps below 0048A380 for isolated loop jumps. This replaces 45 manual roots. The startup branch at 00405874 skips three bytes. The stack failure call at 0048A9EC terminates the program. At 00494C17, CALL pushes a table pointer that POP EDI consumes before RET.

The graphics routines use VGA mode 12h. FLC decoding needs a masked write per pixel. The cursor also combines the destination latches with a logical operation. The generator selects the byte accesses in the drawing, cursor and FLC routines. The pcrecomp DOS32 runtime applies the VGA registers and latches directly to the four planes and decodes the visible pixels at retrace. The game reads SOUNDRV.COM and VECTOR.COM as data. Its INT 66h calls play unsigned mono samples from SOUND.BIN through the shared mixer.

## Coverage

### Longer Windows x64 replays

The month-two frontier save loads through the title screen. Additional battle commands extend the advance to retrace 31,000 and check the court prompt. Calendar starts in months 0, 5 and 11 and the delegate, hold, withdrawal and attack variants did not add distinct blocks. The court needs a specific reply before later events can occur.

The 196 normal replays reached **19,651 of 34,709 eligible blocks (56.62%)**, up 10 from 19,641. There were no special entries. The DOS comparisons covered all 34,709 eligible blocks. The union was 100%. No blocks were excluded.

Save-based verification is **Complete**. Both builds passed the [long replay survey](../../../docs/build.md#long-replay-survey) checks.

### Earlier results

Run `.\build.cmd emperor --game "D:\DOS\EMPEROR" --verify --coverage` for the instrumented suite. See the [coverage guide](../../../docs/build.md#guest-block-coverage) for the reports. Addresses are linear EIPs.

| Windows x64 batch | Gameplay | Special entries | DOS comparisons | Excluded | Union |
| --- | ---: | ---: | ---: | ---: | ---: |
| Title and difficulty | 2,881 | 0 | 34,709 | 0 | 34,709 |
| New reign, save, reload and court | 6,120 | 0 | 34,709 | 0 | 34,709 |
| Four more destinations and overwrite, eight replays total | 6,448 (18.58%) | 0 | 34,709 | 0 | 34,709 (100%) |
| Extended survey with 144 replays | 18,817 (54.21%) | 0 | 34,709 | 0 | 34,709 (100%) |
| Story, exit, prescriptions, deadlines and final ratings, 170 replays | 19,590 (56.44%) | 0 | 34,709 | 0 | 34,709 (100%) |
| Final save survey with 195 replays | 19,641 (56.59%) | 0 | 34,709 | 0 | 34,709 (100%) |

The smoke test independently expands the first TITLE.FLC byte-run frame and checks every displayed pixel against its colour index during the fade. The longer runs answer the questionnaire, enter a name and era, save to slot one and restart from the title menu. They check the 16,574-byte save, nonzero PCM output, the court examination decision, palace activities and a city excursion. The overwrite case gives slot five a stale suffix and checks that the DOS zero-length write at 0048B026 removes it while slot one stays unchanged. The slot reader and writer start at 00481B6F and 00481C6D.

The independent probe compares each generated block against relocated x86 instructions in Unicorn with fixture registers, memory and interrupt and port stubs. It checks the next EIP, general registers, selected flags, writes and service requests. Graphics and audio devices are exercised by the replays. The block count covers the discovered inventory only. It does not measure all possible transitions or prove campaign completion.

### Save and replay evidence

The extended tests start with the exact first slot written by the new-reign replay. The position builder requires the preceding save digest check because the officer list has variable length. It only writes the private replay copy. For this layout the menu's date is at byte 7 and the active calendar at 15,696. Both copies use zero-based year, month and period. Byte 15,699 selects morning, afternoon or night. No checksum is written by the guest serializer. Each worker starts a fresh process, selects Continue and clicks slot one. The sole input timing change for the frontier scenario is in the ordinary click sequence. All rolls still come from the game.

- The title sequence also runs without a skip into STORY.FLC. The normal settings exit returns 1 as encoded at 00405BAD. The suite checks the confirmation frame and the exit tick.
- In court, the replays exercise officer assignment, provincial reports and projects, tax, recruitment, diplomatic offers, military transfers and the examination. Visits include the study, theatre, workshop, pharmacy and palace household. Scheduled activities at save offset 70 lead to hunting, the town or travel.
- The hostile frontier case changes relations in region 15 in the second month. The game recomputes strength and rolls at 00470987. The tests deploy troops, issue orders, try negotiation and surrender and allow the delegated battle to reach the court again. The offensive replay begins by selecting the defence minister, forms units, confirms the decree and advances time to reach the other side of the battle.
- Period advances exercise 00401F65 and 00402055, including the sixth and twelfth month boundaries. At 0040368B the game reads the 93 by 7 table of pending orders from offset 15,830. For the same cell, 1 stays pending, 2 calls 00404F20, 3 decrements and 100 stays locked. The coverage run checks these branches and the post-transition dates.
- The medicine cases reproduce the first completed prescription record at 15,036, with ingredient flags, consumed stock and counters consistent with 0045FC90. The age tests compare 29/30, 49/50 and 64/65 with remaining life already zero. They start at the end of a reign. The score tests put all four attributes just below and at each hundred up to 500. The coverage run checks the corresponding appraisal branch even when later frames show identical credits.

The suite checks final BMP digest prefixes, save contents, calendar transitions and selected audio and block outcomes. The per-block x86 checks use separate fixtures. See `summary.csv`, `uncovered.md`, `blocks.txt`, `probes.tsv` and the per-run bitmaps under the coverage directory. No game bytes or generated binaries are required in source control.

### Residual gameplay gaps

Save-based verification is **Complete** for this revision on Windows x64. The final survey used 185 extended replays from 74 distinct slot images plus ten startup, save, reload and exit runs. The ordinary build repeated representative cases, including war, the new year, the treasury deficit and the examination.

| Linear range (inclusive) | Played | Unplayed |
| --- | ---: | ---: |
| 00400000–00405FFF | 944 | 401 |
| 00406000–0041AFFF | 3,472 | 1,477 |
| 0041B000–0042D7FF | 2,492 | 1,149 |
| 0042D800–0044BFFF | 3,891 | 3,521 |
| 0044C000–004583FF | 1,372 | 1,319 |
| 00458400–0046F5FF | 3,015 | 2,217 |
| 0046F600–00477FFF | 1,185 | 780 |
| 00478000–0048A35F | 2,528 | 1,340 |
| 0048A360–00494D48 | 742 | 2,864 |

The 15,068 unplayed blocks stay in the inventory. The largest groups reflect these limits.

- A slot restores a campaign, not an open dialog. Court callbacks such as 0042F601, 004359C3 and 0043EC4E depend on a live selection, the officials in office, previous orders and available resources. The tests reopen these dialogs with the mouse. Many remaining continuations would need a particular sequence of substitutions, negotiations or construction decisions.
- The serializer at 00485A13 clears pending event entries before writing them. Tests trigger the event dispatcher at 0044CB5F through calendar, province and ruler changes. They cannot resume inside a battle, force a particular roll or reproduce arbitrary combat histories from a slot. The campaign and defence tests cover both directions of war. Exact losses, chained incidents, every ending text and an uninterrupted reign remain untested.
- Comparing the exploratory bitmaps with the retained union left six extra case addresses from unvalidated inputs. They needed an out-of-range time phase, an unsupported order column or several simultaneous project flags without a matching allocation. These inputs were discarded. The remaining Watcom and driver paths include faults, debug traps, unused INT stubs and alternate library callbacks. No address was declared dead.

Other operating systems, physical audio output and exhaustive campaign play remain unverified.

### Toolchain comparison

The last survey before extraction used pcrecomp `92c8ecb`. With [the shared implementation](https://github.com/soarqin/pcrecomp/commit/49c23867de677a25996ab5f921de4f1bc70ea10e), the ordered inventory, all 195 replay bitmaps including duplicate hit sets, 198 captured BMPs and the complete x86 comparison log matched. The reference probe still binds the aperture to plain RAM and observes port writes. The DOS32 synthetic tests check latch semantics separately.

In a separate regular-build run using copies of five original slots, resuming slot one in the third month reproduced the palace and court images and played PCM audio. All five files remained byte-identical. These personal saves are outside the automated suite.
