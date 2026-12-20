# Dune port notes

## Original installation

The Chinese floppy release uses DUNE.BAT to run the separate LOGO.EXE, then DUNEPRG.EXE with `CHI VGA SDB2227 EMS 386`. The desktop port follows both steps. Keep LOGO.HNM beside the game. INSTALL.EXE is the standalone installer.

The [generator](../generate.py) checks the SHA-256 hashes of the four inputs before using their offsets. These are the supported files.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| LOGO.EXE | 8924 | `275e1a3fa7694803979626b46d1c4b60a5b2ad1e988c5d017c994fd79c7f93d1` |
| DUNEPRG.EXE | 79088 | `733f0b56c422efa4ef82a743a65dccf07e8fb919585e1a72a7660d6900a2f74c` |
| DUNE386.HSQ | 9543 | `25d029e936edd3dc1097ab032b23dbf5f0dbe1f39fe3ed5d5cb3325cfbf7d1c8` |
| DUNESDB.HSQ | 3242 | `0d64923a9e2b9c970b12f0097dbcb398f283dbbcf9956bd9313492da133e5c3a` |

Keep the original HSQ, SAL, TABLAT.BIN and FONT16.16P files beside the binary. The host restricts writes to local DUNE23S?.SAV files. Keep separate backups of the original saves, particularly the automatic slots.

## Controls

- Press Esc to leave the intro. Move the mouse over the numbered lines below the scene to read the available commands. Click to select one. Arrow keys select hotspots, Enter activates the selection and P pauses.
- To load a game from the throne room, choose the first command to open the map. Click the globe at the lower left. Choose the fourth line to load, then the desired slot. Leave the globe and the map with the first line in each menu. The third line on the globe saves a game.
- The fifth line on the globe opens the sound and exit menu. Choose the fourth line, then the first to confirm exit. The bedroom mirror also offers saves, loads and exit.
- The original printed-manual prompt can appear during play. It accepts keyboard input. The suite checks a digit followed by Backspace and leaves the answer blank.

## Translation

The MZ loader relocates at 0200h. The image includes the INT 20h stub at 01F0:0000 used by the writable exit jump. DS and SS switch to 11F6h. The game installs its own timer and keyboard vectors. IRQ1 chains to the BIOS keyboard buffer. DOS INT 67h uses the shared EMS implementation. The game allocates three pages and then 96 more.

The generator expands the two HSQ drivers for discovery with their COM-style 0100h entry tables. The original program still loads the drivers and fills the runtime far pointers at DS:3458 and DS:350C. The dispatcher selects the matching compiled module using those segment words. It uses each live CS to read data and patched operands. The graphics code changes blitter strides and loop displacements for clipping and reflection, and selects alternate map shading instructions. No x86 interpreter runs in the game. HSQ unpacking, callback tables and patch sites are specific to this version. No toolchain changes were required.

## Prepared saves

The [save helpers](../tests/saves.py) read the original records, check a byte-for-byte round trip, edit the reconstructed DS area, update the time and compressed length, and decode the result again. BB19..BC46 pack the map, CS:A9, DS:D07B and DS:0, then encode runs as marker, count and value. The two-byte displayed time precedes the compressed stream. The suite stages each prepared save in slot 1 before launch and follows normal menu loads. It never writes to the source installation.

[Verification](../tests/verify.py) identifies the original slots 0, 3 and 4 by hash. The supplied saves are from the opening day. Different or missing saves cause the dependent replays to be reported as unavailable. A fresh save, exit and restart still runs independently.

- The boundary cases start at clock ticks 14 and 15 and observe ticks 15 and 16 after normal timer updates. The suite reads back the time from a newly written save. A separate desert route waits for dusk and dawn.
- The day 17 cases give eight troops jobs, check spice production and training, and move the second troop to a neighbouring sietch. The equipment replay assigns an ornithopter to a troop. The movement replay checks both the source list and the moving troop's destination in the next save. It also tests a new demand, a reminder, a missed deadline, and reading the emperor's message in the palace.
- Combat starts with a Fremen troop linked into the defenders' list. Order 6 selects the original combat routine at 0200:8247. With 80 attackers the tests vary the strength of each defending troop between 1, 45 and 190. They check capture, a continuing battle with 27 survivors and 53 casualties, and the defeat sequence. An additional attack targets the enemy palace.
- The prepared victory starts **outside the Harkonnen palace**, at room 3001h. Entering 3002h triggers the game's script through 0200:43D9. The replay advances the conversation through THE END, the cast, credits and final screen. This is a prepared ending and does not demonstrate a continuous campaign from the starting room.

## Coverage

### Longer Windows x64 replays

Three battle saves vary the site and the opposing force. A fourth starts with the overdue demand. The replay follows reports through 248 seconds where play continues. At site 3 the force facing 45 defenders reaches the death sequence and baron portrait, then exits early. The checks use the original slot-four data as the starting point.

The 36 normal replays reached **7,847 of 11,099 eligible blocks (70.70%)**, up 109 from 7,738. There were no special entries. The DOS comparisons covered all 11,099 eligible blocks. The union was 100%. No blocks were excluded.

Save-based verification is **Complete**. Both builds passed the [long replay survey](../../../docs/build.md#long-replay-survey) checks.

### Windows x64 follow-up

Module 3 uses the BIOS clock at 0040:006C to pace LOGO.HNM. The callback at 0200:0E46 runs through the indirect call at 0200:0FF5. The replay checks the moving pen and the completed logo before the original intro, sound and campaign checks. The logo contributes 190 of 290 blocks. The supplied stream leaves decoder branches such as 0200:0B24 untouched. File errors and the keyboard wait at 0200:108B remain untested. The player runs before any campaign save loads. The original three modules still reach 7,548 blocks.

The 32 normal replays reached **7,738 of 11,099 eligible blocks (69.72%)**. There were no special entries. The suite compared all 11,099 eligible blocks using 4,817 DOS paths. The union was 100%. No blocks were excluded.

Save-based verification is **Complete** for this revision. The [verification runs](../../../docs/build.md#startup-and-save-survey) used fresh copies with and without counters.

### Previous results

Save-based verification is **Complete** for this save-based survey. The host is Windows x64. The DOS Ports base is `aab2e23dacad1e955a00335ba02755ae9b2e5252`. The pcrecomp revision remains `49c23867de677a25996ab5f921de4f1bc70ea10e`. All runs use the Chinese release identified above.

Run from the repository root with a directory containing the matching resources and original saves.

```powershell
.\build.cmd dune --game "D:\DOS\DUNE" --test
.\build.cmd dune --game "D:\DOS\DUNE" --verify --coverage
.\build.cmd dune --game "D:\DOS\DUNE" --verify
```

| Module | Gameplay | DOS comparisons | Eligible |
| --- | ---: | ---: | ---: |
| 0, game and PSP | 5,902 | 8,803 | 8,803 |
| 1, 386 graphics | 1,277 | 1,561 | 1,561 |
| 2, Sound Blaster | 370 | 445 | 445 |
| Total | 7,549 (69.84%) | 10,809 | 10,809 |

Both verification runs passed. The 32 gameplay replays, zero special entries and 4,693 DOS comparison paths cover 10,809 of 10,809 eligible blocks in union (100%). No blocks were excluded. The reference checks compare the original guest instructions with compiled blocks from matching states, including control flow, registers, defined flags, memory and I/O. The isolated 7807h case steps CMP and LOOPNZ separately in Unicorn to preserve the comparison flags. The final uninstrumented verification used fresh copies and the same inputs. All 91 retained frames and 55 save files matched byte for byte across the 23 run directories. The ordered block inventories and retained traces also matched. Compare frames with the same slot number and directory contents. Loading identical data from a different slot can change animation timing.

The retained evidence directory is `.work/dune/coverage-uk4e25hd/`. It contains the ordered block list, per-run bitmaps, `paths.tsv`, `blocks.tsv`, `summary.csv` and `uncovered.md`. Earlier batches reached 34.59% for startup and menu loads, 54.82% after flight and recruitment, and 62.76% with battles and endings. Resolving the communications return at 2D92h and room callback at 4386h added two block heads. Production, messaging and troop movement brought the result to 67.71%. The last pass added the keyboard-driven story, issuing equipment and two visions.

### Remaining gameplay gaps

The ordered list of individual addresses is in `uncovered.md` in the retained coverage directory. The groups below refer to guest IPs. Some branches in each range ran during play. The examples describe the remaining conditions.

| Segment and sample IPs | Routes tried and limits of the survey |
| --- | --- |
| 0200, 007C, 0A8C, 1497..170B, 22E0..2352 | The automatic intro, keyboard-driven story, prepared visions, death and last-room ending exercise different scripts. Remaining story triggers require a sequence of progress changes, character moves, and previously seen or pending messages. The first vision and queued notification reconstruct two triggers. Moving Paul to the palace does not establish a full sequence of campaign milestones. |
| 0200, 2398..248B, 2600..28D5, 28F4..2AC8, 30F1 | The day change, demand, reminder, missed deadline, communication room and palace assault reach the scheduler. Other events depend on combinations of mission flags, the emperor's response, NPC positions and the result of earlier random or timed updates. A timestamp alone cannot reproduce these conversations and attacks. |
| 0200, 39EE..3B75, 444D..44E2, 503D, 563A..5795, 5F85 | Visited the bedroom and balcony, entered the sietch, crossed the desert by air and advanced the day. Alternate arrivals depend on room exits, companions, unlocked transport, route and viewport. The opening desert save has the worm option disabled. Moving to another site does not unlock it. |
| 0200, 6700..67A4, 6E4A..6FBE, 7131, 73F5..7493 | Tested the large map, rotating the globe, viewing a region and moving to the adjacent sietch on the small map. Alternate overlays depend on survey, vegetation and occupation history across the map. The stored map contains only two mutable bits per cell. Manually toggling isolated pixels would not establish a valid regional history. |
| 0200, 7C32..7D6C, 8159..823A, 8507..8674, 917C..9296, 9500 | Tried different garrison strengths and jobs, a troop in transit, equipment assignment and direct orders. Other cases need simultaneous arrivals, reinforcement, prisoner and retreat chains or a particular random target. The retained fights have one attacking unit. A complete siege cannot be reconstructed by varying its strength alone. |
| 0200, 9500..9597, AC08..AD31, AE16..B15B, BE82..BF1E | Talked to the duke, Jessica and Fremen, accepted and declined orders, and exercised the manual prompt without submitting an answer. Alternative scripts need the appropriate speaker, followers and previously satisfied dialogue conditions. The D-key diagnostic menu was inspected separately. Its state-changing shortcuts are outside normal campaign play. The manual was not part of the installation. |
| 0200, C739, D510, E08B..E155, E55A..E612, E985..F528, F7B0..FC34 | Map selection, keyboard navigation, pause, the original font and the SDB/EMS command line cover the usual UI and DOS services. Residual branches include unusual selection geometry, text wrapping, joystick, XMS, controller failures, exceptional exits and DOS file errors. Alternate driver settings and damaged files are outside the selected installation. |
| 21E2, 0DCC..0EF7, 0FA7..1076, 16AD, 238A, 2656, 32C0..3323 | Tried portrait changes, flight, transitions, globe shading, credits and both endings. The remaining blitters depend on particular sprite dimensions, mirror and clipping combinations, and transition indices requested by the original asset and scene scripts. Saves do not specify those parameters directly. |
| 458E, 011E, 064E..0705, 0B4A, 0B66, 0F56, 1026 | Tested music and effect settings, sample completion, battle and long music tracks. Some tracker commands, DSP timeouts, alternate IRQs and device failure paths cannot be selected with normal input and a working SDB2227 device. |

This survey does not establish every possible playthrough or every target of computed guest transfers. Unmapped transfers fail with guest CS:IP. Other platforms, interactive audio fidelity and uninterrupted play from the opening to the ending remain untested.
