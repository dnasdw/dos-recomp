# High Reward

## Playing

Run `HrNative.exe` beside the original data files. Press a key or click once per publisher slide. Click during the opening characters to go to the title map. Select the top row for a new campaign or the bottom row to read a save. The top right icons show the world map, troop list and system menu. The system menu includes load, save, pause, settings and exit. Left-click to select or advance dialogue. Right-click backs out of many menus. F11 or Alt+Enter toggles fullscreen.

Keep `FNAME.DAT` with `GAMEFILE.000` through `GAMEFILE.004`. The port allows writes only to those six files. Use a writable copy, especially when trying existing saves. At the end of the credits the game holds the copyright screen. Close the window there.

## Supported installation

The [generator](../generate.py) checks SHA-256 hashes before interpreting addresses. This Traditional Chinese installation uses the following programs.

| Module | File | SHA-256 |
| --- | --- | --- |
| 0 | SIG.COM | `512f0feeb6835cf99d9211a7c74606e153219968a34689b77ec0fe18d8a52981` |
| 1 | OP.EXE | `8154bb80d018210d8d96493bcdb80c44d1c0adb81419966539ae83812e79d2e2` |
| 2 | MAIN.EXE | `08ed144e8f8d6e97d19f0759bce2420665998143f2f0f056ab7adc718e550e3e` |
| 3 | END.EXE | `7734e3fb0f39fb047dda0fbf39643a4874d519ba9da96ce6fb1e64b59d2b2c60` |

`HR.BAT` also uses the DOS/4GW picture viewer PSH for `RAIN.PCX` and `H-TXT.PCX`. The host reads and displays the two original PCX files in order, then starts SIG and OP. It implements PSH’s single-plane RLE decoder, six-bit palette conversion and character wait directly. PSH itself contributes no guest blocks. SIG installs its INT 81h handler at 0100:0105. Each child starts at 0200:0000 in a new conventional memory arena while SIG's transfer buffer survives. An exit code of zero chains to the next program. Closing the process releases SIG without running the batch file's separate removal command.

The FBOV header starts at file offset 0x58580 in MAIN. The pinned VROOMM loader relocates 138 nonempty overlays and resolves 608 INT 3Fh slots to permanent far jumps. The overlay area begins at B000, between the VGA aperture and the E000 EMS frame. The generator omits the two disk overlay manager callbacks, follows the Borland startup records, timer and error vectors, and resolves the near switch tables and formatted I/O continuations. The local CPU detection hooks preserve the reserved FLAGS bits and the alignment-check bit read by this specific processor probe.

The generator uses pcrecomp's `bx_switch_targets` for the 161 Borland switches
that double BX with `ADD BX,BX`. OP contains 5, MAIN contains 144 and END
contains 12. Two defaults in MAIN branch back to code before the comparison.
The generator still handles the sparse table at offset `5203h` separately
and skips the corresponding indirect jump at `4D77h`.

## Audio

This installation lacks `CTMIDI.DRV`. The generated images register a host far entry at F000:0200. The original programs still load tracks, select and stop music and program DMA channel 1 for the samples in `SOUND_E.PCM`. The port interleaves MIDI tracks from the EMS buffer, applies tempo changes and sends channel messages to the project's synthesizer. It selects the Sound Blaster Pro environment for the game's direct stop path. SB16 mixer fades are untested. The supplied `ALCOHOL.MID` has zero bytes, so there is no independent tavern track. Use `--no-midi` to mute music.

## Verification

Run from the repository root with the original, unmodified saves. The [suite](../tests/verify.py) pins the five files and their index so a changed campaign cannot silently invalidate the coordinates. `--test` only needs the new-game path.

```powershell
.\build.cmd hr --game "D:\DOS\HR" --test
.\build.cmd hr --game "D:\DOS\HR" --verify --coverage
.\build.cmd hr --game "D:\DOS\HR" --verify
```

Each replay stages resources in a private directory. Checkpoints use the first 16 hexadecimal digits of the SHA-256 of the complete 640×480 frame. The suite also checks audio peak, MIDI events, DMA playback, saved cash and the save index. After saving slot 0 to slot 4 it exits via the system menu and loads slot 4 in a fresh process. The map comparison skips the clock in the lower left because game time elapses while saving. Both full frames have separate expected hashes.

The prepared saves change just the unsigned little-endian cash field at byte offset 25072 in a 31,839-byte record. All cases start normally and use the load menu.

- Slot 0 starts in July 632 with 2,122,304 G. It covers troop reports, formation, transfers, city services, job boards, the tavern and shops. Buying armor with 4,999, 5,000 and 5,001 G checks the balance before the trade-in credit.
- Slot 1 starts at the island fort. The foot route to the red fort is blocked by water. Slot 2 starts on land. Marching on the southeast fort covers declining the attack, siege, the battle command menu, continued combat and retreat. Slot 3 exercises a different regional map and roster.
- Slot 4 is immediately before the June collection. The cash variants cover both sides of 5,000 G and 10,000,000 G. Refusing payment leads to an apology or a fight with the collection party. The prepared ending begins here with 10,000,001 G in hand and the original 10,000,000 G debt. Selecting full repayment enters END through the normal exit code and SIG transfer. The replay continues through the score panels and credits. This does not establish an uninterrupted campaign win.

## Coverage

### Longer Windows x64 replays

After the original collection battle, the route changes destination every third click. Three checkpoints at 264, 384 and 531 seconds follow the party on its journey. Extending the other siege and pursuit routes did not add hits. Further orders depend on the assignment and map position.

The 56 normal replays reached **11,799 of 27,227 eligible blocks (43.34%)**, up 64 from 11,735. There were no special entries. The DOS comparisons covered all 27,227 eligible blocks. The union was 100%. No blocks were excluded.

Save-based verification is **Complete**. Both builds passed the [long replay survey](../../../docs/build.md#long-replay-survey) checks.
The [pcrecomp switch update](../../../docs/build.md#reusable-code-review)
preserved the ordered block inventory, all 56 replay bitmaps, 198 retained
frames and the DOS comparison results.

### Windows x64 follow-up

The host decodes RAIN.PCX and H-TXT.PCX at their original sizes. Two Enter presses advance the slides. Replays check both full screens before SIG installs. The new campaign checks continue from the mainland siege or the collection party through 227 seconds. They distinguish another battle from continued travel and check the calendar after collection. This adds 207 MAIN blocks. Battle timing, other army compositions and late assignments still depend on earlier orders.

The 55 normal replays reached **11,735 of 27,227 eligible blocks (43.10%)**. There were no special entries. The suite compared all 27,227 eligible blocks using 13,112 DOS paths. The union was 100%. No blocks were excluded.

Save-based verification is **Complete** for this revision. The [verification runs](../../../docs/build.md#startup-and-save-survey) used fresh copies with and without counters.

### Previous results

Save-based verification is **Complete** on Windows x64 with pcrecomp `49c23867de677a25996ab5f921de4f1bc70ea10e`. The first 24 replays reached 8,586 blocks (31.53%). The second pass with 41 replays reached 10,945 (40.20%). Both compared 27,227 blocks, with no exclusions or special entries.

The final run in `.work/hr/coverage-h7fc76br/` retained 52 gameplay bitmaps, `blocks.txt`, `blocks.tsv`, `paths.tsv`, `uncovered.md` and `summary.csv`. The 13,112 comparison paths made 126,233 block visits. There were no exclusions or special entries.

| Program | Gameplay | DOS comparisons | Union | Eligible |
| --- | ---: | ---: | ---: | ---: |
| SIG | 27 | 69 | 69 | 69 |
| OP | 1,591 | 3,139 | 3,139 | 3,139 |
| MAIN | 8,461 | 20,525 | 20,525 | 20,525 |
| END | 1,449 | 3,494 | 3,494 | 3,494 |
| Total | 11,528 (42.34%) | 27,227 | 27,227 (100%) | 27,227 |

A separate Release build without counters passed the same 52 replays on fresh copies. All 80 frame hashes matched across builds. The ordered inventory was identical. The original five saves and their index retained their SHA-256 hashes. The final non-instrumented copy also loaded slot 0 with the expected map and music. Full coverage is the union of gameplay and the short DOS comparisons. It does not imply every campaign event was played.

The [reference fixtures](../tests/path_cases.py) exercise matching translated and DOS states. They set up CRT callbacks, an indirect far return for the external driver, the exception unwind frame, a sparse switch key and graphics stack frames. These comparisons cover the relocated images including the loader adaptations. The audio service and menu behavior are checked separately in gameplay.

### Remaining groups

Addresses below use the loaded guest segments. The complete per-block list is in `uncovered.md` in the coverage directory.

| Group | Evidence and limits |
| --- | --- |
| SIG 0100:0375, 038A, 03FB | Clean launches install one resident service. Reinstall, help, argument parsing and removal require a different DOS environment or a separate invocation. |
| OP, MAIN and END at 0200:006D, 007E, 00B5 and later CRT branches | Normal memory size, valid resources, formatted reads, writes and save reloads do not request alternate CPU types, low-memory startup, exception handling or failing stream routines. Breaking the installation would change the fixture. |
| OP 0A15:003F, 0FED:005C and END 0A2B:00BE, 1148:001E | The suite lets OP run through the title and also skips it, then plays END from the collection save. Other ending panels depend on a different campaign history. The original END code sets 1509:000C at 0A2B:1C8E and waits at 0A2B:210A. The final card still held at 230 seconds in a longer probe. |
| MAIN B000:0000, C13E:0017, C75B:0016, CCD6:0015 and their 54xx jump slots | The new opening, all five saves, audience, rumor, performance, job and collection routes leave character, cave and faction events. The supplied saves cluster in June and July and do not provide the prerequisite chains. Changing a dialogue pointer or forcing a quest number would bypass those chains. |
| MAIN 0BBC:0043, 0D8C:0037, 0F2C:009D, 1133:01CE, BC67:0239, BEE5:001E, C55E:005D | World and regional maps, blocked movement, foot march, siege, job offers and extended battle waits leave other factions' orders, owners, routes and campaign-specific outcomes. The five snapshots do not provide independently changeable, consistent AI orders and map ownership. |
| MAIN B5B3:0128, C358:012B, C8F2:0184, CE0A:01DD | Both the fort and collection battles, retreat, transfer and formation menus exercise the available armies. Other equipment combinations, casualties and unit-specific combat branches require different rosters and battle states. |
| MAIN B95F:0030, CF27:0012, D01D:0152, D10D:0046 | Tested shops, sale and replacement, troop contracts, cargo and insufficient funds. Other inventories, cargo restrictions and shopkeepers depend on the town, personnel and equipment already owned. Repeating transactions on the same roster cannot supply every combination. |
| MAIN CA4E:0146, D1ED:0072, CB97:007C, 17DC:0363, 1D47:0073 | Payment boundaries, default, combat, payoff, configuration, saves, map drawing and menus leave later collection cycles, invalid media, rendering edge cases and transient cursor states. A save alone cannot reproduce a particular interrupt or drawing phase. |

Other operating systems and game revisions have not been tested.
