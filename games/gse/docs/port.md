# GSE port notes

## Supported release

Build from the Traditional Chinese `GSE` directory. The generator checks SHA-256 for all 26 executable images and for the configuration and scenario directory used by this port. The main identifiers are below.

| File | SHA-256 |
| --- | --- |
| `GAME.EXE` | `325b1409579c7e7aceef4d9c4174b4e8f7b4465bff7d6a6d650d3a6cddef18e6` |
| `MAIN.EXE` | `bb4bbede4571ac64a6de0d79695c236c12f9a171772d4cce0a49f1bcadb6e0af` |
| `TBL/SCEENTRY.TBL` | `abcc8812c09863a56b30d40433ada72b138c4845569cb1ea18ebcc0d87bc95d0` |
| `CONFIG.INI` | `49dc0e2c4f865324b95b11b09c817da8a1106c56f405f5c741dff8892f2e7d62` |

### Running the game

Use the mouse to choose settings, scenarios and actions. Left-click advances dialogue and selects a map unit. Right-click opens the field menu or cancels a selection. The flag on the map controls reinforcements. A character on a town square can enter its services through the conversation command.

Keep the original `SETUP.INI` paths. The host treats `C:\GSE\` and the game's own `..\GSE\` references as the executable directory. Writes are limited to `GAME.ENV`, `EMS.ENV`, `DATA/SAVEUSER.TMP` and `DATA/USER01.DAT` through `USER12.DAT`. Preserve all of these when moving saves. Tactical reloads use the last two files together with the current scenario.

### Execution

The port follows the startup order in `PLAY.BAT`. SIM98, N18 and the font TSR stay resident. CDSHELL starts TALKDRV and CDDRV. GAME uses DOS EXEC and child exit codes to select PROTCD, SETENV, ICATCH, LOGO, SELECT, OPEN, MENU, MAIN, VA, VB and END0 through END7. The host restores the parent registers, PSP and allocation cursor after each child. The process releases resident memory at exit.

This folder contains no audio tracks. The port also starts its bundled `SB207.EXE` to play the MDP music and sampled effects. It handles the driver's IRQ mask on port 21h and the configured DSP vector. The alternative `MIDI.EXE`, standalone `SETSOUND.EXE`, DOS shell cleanup commands, MSCDEX and physical CD playback are outside this configuration.

The original font service at TSR 0700:0532 assumes Big5 codes. The name for GS102 begins with two Shift-JIS characters. They request a source offset outside the font block at 0700:05B2. The XMS handler returns AX = 0 and BL = A4h and leaves the destination alone. The invalid glyphs can remain blank or stale. The test checks the error and entry into the original mission.

## Replay construction

Run `uv run --locked build.py gse --game "D:\DOS\GSE" --verify --coverage` from the repository root. Use `--verify` alone for the regular build. Replays run in separate writable copies under `.work/gse/`. Only those copies have their settings and slots reset. Save timestamps are fixed during replay so the load dialog has a stable hash.

- The smoke test reconstructs the supplied forest save from `STORY02.TBL`, checks its SHA-256 and loads slot 1. Camp tests verify the gold, inventory, spell count and experience stored in slot 2. A cold restart must reproduce the same 7,904 bytes.
- Story saves use the original `STORY00.TBL` through `STORY07.TBL`. The word at offset 2 selects a 49-byte record in `SCEENTRY.TBL`. The following six-byte records hold the chapter and two commissions. Commission losses can restore a campaign-relative chapter index. Testing a job against the wrong campaign can make MENU subtract 32 from 1 at 2000:2A6A and overflow the original byte divide at 2F4C:1872. The commission tests start with campaign zero and chapter one.
- Tactical checks first save in game. On restart they choose the quick slot from SELECT and check status 05h. The 52,568-byte USER11 has 175-byte unit records from offset 254. The 29,566-byte USER12 includes scenario flags at 0402h. Tests change positions, health, equipment, stock and objective state. The prepared GS008 save sets event flag 11 for the last encounter. In GS049 the player talks to a neutral character, then saves after the original script sets the transformation flag. The scenario bytecode and script pointer are preserved. The guard defeat fields are cross-checked against an actual attack followed by a quick save.
- Three forest tiles trigger the collection reward, checked via the next chapter and balance. Other replays follow a defeat, retreat, reinforcement, full combat, negotiations, villages, the tavern, promotion, forging and research. Tests vary both sides of prices for training, spells, supplies, monster tonic, research and clinic services.
- Shortcuts through prepared saves allow all eight final battles and both interludes to be checked. The first campaign saves between three boss stages and runs the final replay for 800 seconds of guest time through the credits. The ending checks require the appropriate MAIN exit code, the correct ending module on screen and a return to SELECT.

## Coverage

The first Windows x64 replay reached 4,609 of 25,273 blocks (18.24%). The forest entry left the opening, VA, VB and all eight ending programs untouched. Replaying the title's story option revealed an additional timer callback at OPEN 2000:282A, bringing the inventory to 25,309 blocks.

The first expanded survey reached 16,602 blocks (65.60%). The biggest gaps were MENU (1,958) and MAIN (4,589), especially MENU 2000, MAIN 2000 and MAIN 37DA. This pass included only the first 310 seconds of the longest credits sequence.

The next survey reached 18,445 blocks (72.88%) after the complete credits, commissions, captured monsters, elemental spells and animated combat. The larger unvisited regions included MAIN 2000:99A8–AFF0 (town shops), 355C:0125–11B3 (negotiation) and 3F67:0006–0963 (town interactions).

The first full verification passed with 165 normal replays, 19,914 gameplay blocks (78.68%) and all 25,309 blocks compared with DOS. The remaining gaps led to longer roster lists, scrolling while targeting, summons and additional item selections.

The next full run passed with 178 replays and 20,270 gameplay blocks (80.09%). The completed campaign also enabled GSOP7 after a cold restart. Remaining calls at MAIN 2000:575E, 7FB0 and D14A led to the NPC conversation, map redraw and multi-digit quantity controls.

### Final Windows x64 results

The final 183 replays added 262 blocks through the GS049 conversation, multi-level maps and shop controls. Save-based verification is **Complete** for this release.

| Check | Distinct blocks | Coverage |
| --- | ---: | ---: |
| Normal starts and menu-loaded saves | 20,532 / 25,309 | 81.13% |
| Special entries | 0 | None used |
| Compiled paths compared with DOS | 25,309 / 25,309 | 100% |
| Union, with no exclusions | 25,309 / 25,309 | 100% |

The DOS comparison ran 11,767 paths of 2–12 blocks each, with 104,278 block visits. It checked registers, defined flags, memory and service events against the original instructions in Unicorn. These tests use prepared CPU and memory states. The gameplay count comes solely from the replay bitmaps.

The regular Windows x64 build passed the same replay suite. Both builds retained 230 frame files after cold starts reused some filenames. Their timestamps in guest time and SHA-256 digests matched. An additional windowed check used the software renderer and a dummy audio device on an isolated desktop. It loaded the supplied forest slot, saved to slot 2 and loaded that slot after a restart. The restored `SAVEUSER.TMP` matched all 7,904 bytes of `USER02.DAT`. This check contributes no coverage counts.

### Remaining gameplay gaps

All 4,777 blocks below remain in the comparison inventory. No stable save and input sequence was found for the remaining combinations.

- MAIN (2,087). The scenario interpreter at 2DC9:038C–05EF and the handler at 2DC9:182F–1A7B depend on commands and operands in the original scripts. Changing a save cannot supply a missing command. Moving the script pointer or replacing bytecode would bypass normal play. Recruitment at 2000:9408, clipped redraws at 34B4:06BC and combat effects at 37DA:0FC4 depend on party limits, live viewport or animation state. The GS030 sell tests use a stock of 2,500, all four digit controls and the maximum button. Some carry and borrow paths in the quantity routine at 2000:D14A remain unobserved.
- MENU (886). A 16-record roster exercises scrolling and reordering. Some attribute calculations at 2000:2465 and list bounds around 2000:9E9E depend on specific combinations of character data and selection state that the load screen resets.
- Other images (1,804). These include N18 (185) and CDSHELL (371). Resident service calls, startup failures, CD operations and compiler runtime errors depend on the environment or on callers outside the normal save cycle. Other gaps include timing and input variants in the introductions, interludes and credits.

The campaign tests enter selected chapters from prepared saves. They do not cover every intermediate mission in sequence, every AI decision or every story branch. Other releases, platforms and the alternate audio configurations listed above remain untested.

## Generator review

The pinned pcrecomp revision `b92aef72ed6127360e5f4865637dd994abc957ab` handles COM and relocated MZ loading, block discovery and instruction translation. The 26 images produce 129,233 instructions. `blocks16.near_tables` reads 353 entries in eight tables, including the 70 scenario handlers in MAIN. The BX switch hook found no matching indirect jumps in this release.

The four exact XMS pointer encodings select 16 calls for `step16.host_far_call`. All sites match the independent DOS service list in `tests/path_cases.py`. Checking the segment overrides explicitly preserved all 26 generated translation units, the image table and the block map byte for byte.

The remaining roots, addresses, hashes and table layouts describe this release. The review found no new translation operation to add to pcrecomp. The shared DOS host now provides the XMS implementation in `common/dos_xms.h` for BGS and GSE. GSE opts into timer masking, VGA plane writes during file reads, local path mapping and save timestamp handling. The regular BGS verification suite also passed on Windows x64.
