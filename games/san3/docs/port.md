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

Run `uv run --locked build.py san3 --game "<game directory>" --verify --coverage` on the native host. The [coverage directory](../../../docs/build.md#guest-block-coverage) contains the exact block list, paths, per-module totals and remaining gameplay gaps.

The first scenario-start replay reached 2,312 blocks. The first inventory of 34,925 omitted callbacks in OPEN and END. An ending replay encountered 0900:4C76. Reusing the relocation list for immediate pointers as well as data tables added 203 blocks. The revised baseline is 2,312 / 35,128 (6.58%).

### Replay evidence

- The smoke test checks the opening logo, six-scenario menu, 189 map and audible FM output. The longer intro exercises playback without skipping.
- A one-player 189 campaign selects Gongsun Zan, saves through the city menu, then restarts through the launcher. The test checks slot one, Beiping's population, gold and grain, and the restored order screen. The two development cases differ only in the 16-bit gold at file offset 540. The game accepts both saves without a checksum change and offers limits of 99 and 100.
- Cold loads cover military, personnel, diplomacy, information, development, strategy, trade, special and system commands. The attack on city 5 reaches deployment at Yijing. Two expeditions send either Gongsun Yue or Gongsun Zan. The ruler's expedition also selects a governor and checks the February treasury after delegated combat. The quit case verifies MAIN result 64h and restoration of the BIOS timer vector. Officer creation opens the Chinese name picker.
- Zero-player campaigns let the original AI issue orders in all six scenarios. These are normal menu entries. The longer 235 run reaches November.
- The coverage-only ending uses the shell's zero MAIN result because reaching unification through a campaign requires a separate long playthrough. This skips MAIN and checks END's graphics from `ENDSTIL.DAT`. It is counted separately and runs through END and the shell's exit.
- The path suite compares actual compiled blocks to the DOS instructions in the same relocated images. It supplies valid callback indices, drawing limits and arithmetic operands where generic register patterns cannot form a path. Neither path tests nor the ending fixture count as gameplay.

### Windows x64 results

The first extended batch reached 16,085 blocks through normal inputs (45.79%). The battle and February replays added 441 further blocks. The final suite includes 65 ordinary replays and one special ending replay. All 35,128 eligible blocks were compared with the DOS instructions. No blocks were excluded.

| Module | Gameplay | Special | DOS paths (distinct blocks) | Union / eligible |
| --- | ---: | ---: | ---: | ---: |
| KOEI | 29 | 32 | 63 | 63 / 63 |
| FMDRV | 507 | 468 | 636 | 636 / 636 |
| OPEN | 1,019 | 496 | 1,706 | 1,706 / 1,706 |
| MAIN | 14,971 | 0 | 30,688 | 30,688 / 30,688 |
| END | 0 | 1,403 | 2,035 | 2,035 / 2,035 |
| Total | 16,526 (47.05%) | 2,399 | 35,128 | 35,128 / 35,128 (100%) |

The special run adds 1,410 distinct blocks to gameplay. The 16,490 DOS comparison paths contain 138,997 visits. The union counts each module and CS:IP pair once.

The 18,602 blocks outside gameplay include shell error and fallback paths (0200:0298 and 0200:02D4), FM services, skipped intro paths, all of END and 15,717 MAIN blocks. MAIN gaps by segment are 2,151 at 0900, 4,389 at 18F1, 4,122 at 28B5, 3,340 at 381B and 1,715 at 4683. The command and battle menus are reached by cold-loading slot one. A menu visit does not establish that every order completed. Save-based verification remains open for additional campaign events, full officer registration and tactical outcomes. A normal unification ending, all mouse-only routes, physical sound hardware and other platforms have not been verified.

### Generator review

MAIN uses CX for the offset of some far callbacks before loading the relocated segment into DX. The generator enables the optional `cx_dx` candidate form only for that image. A second pattern at 381B:92B6 indexes a 17-entry switch after testing the low bit and rejecting offsets greater than 32. pcrecomp recognizes that shared guard without a site-specific override. The unpacker, hashes, DOS vectors, data ranges, fixed graphics tables and writable glyph encodings depend on this revision and stay local. All five generated translation units, the image table and the block list matched byte for byte across the extraction.

The disassembly tests cover both patterns. The regular Windows builds of SAN3 and SAN4PK passed `--verify`. After integrating the concurrent pcrecomp change, all seven generated SAN3 files and all eight generated SAN4PK files matched the verified builds byte for byte. SAN3 also passed its regular replays again with coverage disabled.
