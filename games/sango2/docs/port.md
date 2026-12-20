# SANGO2 desktop port

## Inputs and loading

The [generator](../generate.py) checks SHA-256 hashes for ten MZ files from the Traditional Chinese installation. This revision has MAIN `2096134be070`, SANGOKU2 `c581ef1585a4` and FIGHT `059942d842ad` (hash prefixes). The installation also contains LZSS.EXE, which MAIN never launches.

MAIN runs at 0200:02AB. Its resource cache, INT 66h service and shared state survive DOS EXEC. The nine children share an arena starting at segment 0600. The host passes the command tail from the EXEC parameter block and restores the parent CPU, PSP and heap on termination. The original code selects each subsequent program.

TITLE2, TITLE3, SANGOKU2, FIGHT and THANK use PKLITE. During generation Unicorn stops at the relocated Pascal entry and the generator checks the resulting stack. The native build contains compiled dispatchers and relocated images. It reads assets from the executable directory. The only writable game data file is `SAVEFILE`.

The generator marks the relocated System.Halt entry as a non-returning target. Pascal's Dos.Intr writes the vector into INT imm8 at runtime. The processor probe at System:00CA requests the 386 PUSHF layout. These use pcrecomp's direct-call discovery, writable interrupt operand and instruction replacement helpers. The game keeps its Pascal unit addresses and driver tables here.

## Drivers

The Pascal units move their embedded drivers down to paragraph boundaries. Discovery uses the aligned addresses, including the music driver's seven segment fixups, INT 61h/62h entry points and timer. The guest still performs the moves. The Graph unit's filter dispatches to SVGA256. ROLE uses 640 × 480 mode 61h, with the bank number split between ports 03C2h and 03D0h. The main game uses 320 × 200 pixels.

The CT-VOICE initialization transfers two DSP identification bytes through DMA channel 1 into its own command table. The resulting word points to the playback procedure at 083Ah. The [DMA test](../../../common/tests/dma.c) checks the byte sequence across resets. The title and battle tests also exercise sample playback.

## Playing and saving

Press Enter during the title to continue. Use the arrow keys, Enter and Escape for movement and menus. Press S three times while walking to open the save menu. Choose a slot and confirm with Enter. Use the first option on the opening menu to resume. Choose the last entry in Settings to return to DOS.

`SAVEFILE` has six 6-byte index records followed by six 1,500-byte slots. The game writes the index at 134A:321E and seeks to 36 + 1,500 × (slot − 1) at 134A:3238. The party starts with seven 42-byte records. For the two opening saves the word at slot offset 852 stays 41 even after leaving town. Loading the second slot starts the party in the palace with Guan Yu and Zhang Fei present. The replay checks the party and location on a cold start.

## Coverage

### Longer Windows x64 replays

The initial command sequence matches the previous siege test. Alternating Down, Right and Enter after the first 300 confirmations extends the routes to 396 seconds. Four checkpoints distinguish continuing battle from returning to the map. The late routes enter through the book menu.

The 135 normal replays reached **20,178 of 42,165 eligible blocks (47.85%)**, up 40 from 20,138. 1 special entry reached 1,500 blocks. The DOS comparisons covered all 42,165 eligible blocks. The union was 100%. No blocks were excluded.

Save-based verification is **Complete**. Both builds passed the [long replay survey](../../../docs/build.md#long-replay-survey) checks.

### Windows x64 follow-up

The longer route loads the prepared book normally, issues the same initial commands as attack-320 and continues through 148 seconds. It checks four frames and adds 40 gameplay blocks. The same extension on flags 221, 246, 271 and 275 added no new hits. The machine-speed-dependent TITLE2 entry is still counted separately.

The 132 normal replays reached **20,138 of 42,165 eligible blocks (47.76%)**. The separate special replay reached 1,500 blocks. The suite compared all 42,165 eligible blocks using 18,030 DOS paths. The union was 100%. No blocks were excluded.

Save-based verification is **Complete** for this revision. The [verification runs](../../../docs/build.md#startup-and-save-survey) used fresh copies with and without counters.

### Previous results

Run these commands from the repository root on Windows.

```powershell
.\build.cmd sango2 --game "D:\DOS\SANGO2" --verify --coverage
.\build.cmd sango2 --game "D:\DOS\SANGO2" --verify
```

Windows x64 results for the revision above

| Test group | Distinct blocks | Eligible blocks | Coverage |
| --- | ---: | ---: | ---: |
| Normal gameplay | 20,098 | 42,165 | 47.67% |
| Special entries | 1,500 | 42,165 | 3.56% |
| DOS comparisons | 42,165 | 42,165 | 100% |
| Union | 42,165 | 42,165 | 100% |

### Save-based verification

The [smoke test](../tests/smoke.py) starts with an empty six-slot book. [Verification](../tests/verify.py) loads the first slot, recruits Guan Yu and Zhang Fei, crosses town, saves in slot two, loses an encounter in the forest and returns to the palace. Cold restarts verify troop counts, strategies and exit through Settings. The idle introduction uses 640 × 480.

The original eight-run baseline reached 12,294 gameplay blocks (29.16%). The next 99-run suite reached 19,875 (47.14%). Another 33 normal replays added 223 blocks. The final suite has 131 gameplay runs and one special entry. All 42,165 blocks were compared across 18,030 paths. The [additional routes](../tests/routes.py) use separate copies of the game and the two-slot book. The test reads the original stat and experience tables, constructs the slot in memory and launches MAIN normally. The game decides which location to restore and which child to launch. Only TITLE2 still needs a special entry because MAIN selects TITLE3 on the replay clock.

- **Recovery points.** At 25E7:6C75 the game scans flags 349 down to 1. The first match selects a row through the 28 bounds at DS:64FA. We swept each candidate from 18 to 349, starting at the last flag set in the three-person save. The retained cases include adjacent flags, distinct dialogue, forced fights and the ending. Flag 135 alone reaches the DOS diagnostic about a missing person. The fixture includes the preceding changes at 120, 125 and 127. The diagnostic run contributes no coverage.
- **Party and book.** Slot two uses offsets 296 and 298 for the adviser and strategy points. Event bytes start at offset 500. Level, gold, experience and difficulty start at 850, 856, 860 and 864. The [fixture builder](../tests/saves.py) reads growth values from the 28-byte general records used by 2D39:01E8. Weapon class and equipment totals follow 25E7:523E and 25E7:5281. Copy and erase tests compare all 9,036 bytes. Other cases exercise formation, equipment, giving items, the map, healing, settings and the keyboard load shortcut.
- **Thresholds.** Three guests at the inn cost 15 gold. A book with 14 produces the insufficient-funds message. Starting with 15 or 16 leaves 0 or 1 after resting. A separate run declines the offer. In battle, the fire tactic fails at seven points and accepts a target at eight and nine. Each group varies only the relevant field.
- **Mouse.** At 134A:EF09 the game halves the DOS horizontal coordinate and uses the row directly. Previously a click at row 28 landed in the party menu instead of Search. Five click sequences check the selected menu, follow-up actions and right-button cancellation.
- **Travel, combat and ending.** The late-game party walks across the bridge to the cave at (290, 150). Separate runs leave the cave and fight inside it. The battle routes cover the four difficulty settings, troop inspection, attempted retreat, tactics, medicine, all-out attack, victory and defeat. With event 330 set, normal dialogue leads through REVIEW and THANK. The replay checks the chapter montage and the scrolling credits. Each checkpoint tests a local event. Story continuity between them remains unverified.

[Frame digests](../tests/frames.sha256) cover the chronological sequence of raw captures in each additional route. A failed run or missing capture fails verification. The Windows suite also checks FM music, digitized speech and the child program sequence.

### Scope of the result

[Path tests](../tests/path_cases.py) compare native dispatchers with original DOS instructions using independent register and memory states. They supply valid transfer buffers, mode descriptors and callbacks. XMS calls use the synchronous service model. A path stops before the processor test when an undefined auxiliary carry could affect the saved FLAGS word. The probe is also compared from an independent state. No blocks are excluded.

**Save-based verification is Complete.** The 126 additional routes cover every gameplay block observed in the 332-case event survey. The 22,067 remaining gaps include interactions inside the long story dispatcher at 134A:B22A, town and NPC movement around 08E1:17A5, other cave layouts under 1166:1C9C, and battle scripts and enemy decisions at 0600:A674 and 10B4:3AE5 in FIGHT. A cold load resolves to a recovery scene. It cannot restore a specific NPC position, an unfinished conversation, a step inside a particular cave or a pending combat turn. Reaching these branches would require recreating the intervening story, inventory, movement and random decisions. The game also embeds alternate video adapter tests, drawing functions and Pascal error paths that normal saves cannot select.

Before and after moving the reusable translation logic into pcrecomp, all 132 replay bitmaps matched, as did the address inventory and the path and visit reports.

The scope is Windows x64 with this game revision. Full block comparison applies only to the discovered inventory. Later story continuity, every shop, cave, enemy action, hardware error and other platforms remain unverified.
