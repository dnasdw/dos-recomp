# ORFD desktop port

## Supported edition

The Chinese mixed-mode CD has the volume label `ORFD` and an ISO creation date of 1996-12-12. The [generator](../generate.py) checks the SHA-256 of all eight executable images, the installed resource archive, the single 2352-byte-sector disc image and its CUE. The launcher hash begins with `09a99f0f03ff4697`. The installed assets are authoritative for this revision. Leave any optional replacement fonts and the DOS installer outside the play folder.

Use the arrow keys to move or select a command, Z or Space to confirm and X or Esc to cancel. Esc opens the field menu. Use the shrine to save. The desktop port reads and writes the original eight save slots beside the executable. Packaging copies only the two media files. A fresh play folder starts without saves.

## Translation and host

`PLAY.BAT` starts `APPARE.EXE`. The resident lives at segment 0200 and EXEC loads one of seven MZ children at 1800. Each child runs its own startup code with the relocated initial stack. Termination restores the resident CPU and heap. The code segment selects the resident dispatcher during interrupts, even while a child owns the foreground. The eight C dispatchers contain 105,811 decoded instructions in 20,501 blocks. There is no runtime instruction decoder.

Discovery starts from MZ entries, relocated far pointers, code immediates, redraw callbacks and the resident keyboard, timer, CD and DMA handlers. Three sparse switches use parallel key and near-offset arrays. Their locations, sizes and callback roots belong to this revision. pcrecomp recognizes direct BX jump tables bounded by a 16-bit comparison or a low-bit mask before the shift. The ordered block inventory was byte-identical after moving these two patterns into the disassembler.

The host handles the launcher's saved INT 21h vector and the far-returning CD strategy and interrupt calls. The compiled game continues to run its own EMS, PIT, keyboard and sample routines.

A planar 640 × 400 frame uses a 70 Hz retrace clock. The port streams little-endian stereo PCM from the 34 audio tracks of the BIN, using the CUE index positions compiled at build time. Track 1 is the data track. MSCDEX time addresses include the 150-sector lead-in. Read requests for game resources use the installed `OR.DAT`.

## Replay design

Run the suite in the repository root with

```powershell
uv run --locked build.py orfd --game "D:\DOS\ORFD" --verify --coverage
```

The [tests](../tests/verify.py) take a fresh copy of the resources and verify the original first save against SHA-256 `3555c02e440f4d212f5e5387f6ca75069daa8b6a3173dc51397bc5905b0978b7`. Each worker has its own directory and starts a fresh process per replay. Only the two copied read-only assets are shared. The shrine test compares the entire second save against a known digest, then loads it from the title screen in another process.

The 0xBE8-byte save is a direct record with no extra checksum. The [routes](../tests/routes.py) retain the stock record or vary individual little-endian words. Five words at 0xBB0 select the area, scene, X, Y and direction. The first party member starts at 0x400 and the stride is 0x10E. Status and current HP are at 0x406 and 0x40A. The second member's learned spells start at 0x546. Item quantities start at 0x946 and gold at 0xBAC. The inn rejects 199 gold and accepts 200. The tests compare both frames before the dialogue converges.

All scenarios start at the resident entry. Timed key presses, the EXEC log and frame hashes check both transitions and visible outcomes. The opening and ending each run for 155 seconds. The duel includes an uninterrupted run back to the field. Flight, enemy encounters and the cat race likewise enter through the game's own controls. The ending test starts near its event, so it does not establish a continuous campaign clear.

### Checkpoint limitation

Scene 12305 should be entered from the scripted crossing at (34,19). A constructed phase-two position at (15,13) facing the second NPC bypassed that entrance. The move at script offset 01D0 re-entered the same event through 1DB5:1AE9, consuming 44 stack bytes per call. Eventually the local array write at 1DB5:2313 overlapped the video segment table at DS:B468. Executing the relocated DOS block at 1DB5:2275 with the colliding stack layout in Unicorn confirmed the same store. This artificial checkpoint is unsuitable for play. The suite exercises all four stages from the entrance and keeps the original movement code unchanged.

## Coverage

### Longer Windows x64 replays

After loading each prepared world save, six cycles alternate combat commands with movement for 324 seconds. Three coastal routes and two snow routes check the exact field and combat transitions. One snow route returns through the title and enters the opening dialogue. Four shrine duels and four other item routes gave no further distinct hits.

The 192 normal replays reached **15,045 of 20,501 eligible blocks (73.39%)**, up 64 from 14,981. There were no special entries. The DOS comparisons covered all 20,501 eligible blocks. The union was 100%. No blocks were excluded.

Save-based verification is **Complete**. Both builds passed the [long replay survey](../../../docs/build.md#long-replay-survey) checks.

### Earlier results

Windows x64, December 1996 Chinese release. The first two cold starts (new game through the snow conversation and menu load of APPARE01.SAV) reached 2,885 of 20,501 blocks (14.07%). The separate DOS comparisons reached all 20,501. No exclusions or special starts.

The first extended pass with 176 replays reached 14,797 blocks (72.18%). It exercised both minigames, flight, the world map, item and spell menus, enemy encounters, scripted battles, a shrine save/reload, defeat and both movie modules. The largest remaining field gaps were in script handlers at 2092 and commands at 2996.

The final Windows x64 pass adds eleven story and map crossings. It runs 187 replays with about 136 minutes of guest time. Save-based verification is **Complete** for this revision. No special entries or dead-block exclusions were used. The DOS suite compares all 20,501 blocks across 9,181 paths and 68,943 visits. The union counts each eligible block once.

| Module | Gameplay | Eligible | DOS compared | Union |
| --- | ---: | ---: | ---: | ---: |
| 0 APPARE | 450 | 540 | 540 | 540 |
| 1 ORTITLE | 563 | 684 | 684 | 684 |
| 2 ORFIELD | 6,410 | 8,265 | 8,265 | 8,265 |
| 3 ORBTL | 4,538 | 6,900 | 6,900 | 6,900 |
| 4 SFIGHT | 1,067 | 1,772 | 1,772 | 1,772 |
| 5 NEKORUN | 842 | 1,176 | 1,176 | 1,176 |
| 6 OPENING | 785 | 809 | 809 | 809 |
| 7 ENDING | 326 | 355 | 355 | 355 |
| **Total** | **14,981 (73.07%)** | **20,501** | **20,501** | **20,501 (100%)** |

### Remaining gameplay gaps

The save-based pass stops at the limits of reproducible field checkpoints and ordinary input. There are 5,520 gameplay gaps. The separate instruction comparisons keep all of them in the denominator.

- Field scripts account for 593 gaps in 2092, including the shared default at 2092:006F and uncommon script operations. Scene-specific NPC positions, story bits and the previous script's live state must agree. Typing in more arbitrary locations can produce the recursive event described above. Field commands in 2996 have 317 gaps, including 2996:0353. Other partial cases include item, spell and flight restrictions. The tested party and progression do not cover every roster and equipment combination.
- Battle entry and turn handling still miss branches in 1A20, 25FF and 27BF, including 1A20:008A, 25FF:006A and 27BF:020F. The action routines in 3167 are selected from 27BF:1992 by a live combatant record. World saves do not store an in-progress turn, the chosen enemy command, effect timing or target state. Different map zones, scripted bosses, health, status, inventory and spell selections exercised distinct cases. Remaining enemy AI, rare effects and target combinations are unverified in play.
- The field event in scene 4200 invokes the fighting program with selector zero. Three similar groups at 1D97:000F, 1E1F:000D and 1EA7:000B each have 112 gaps. Ordinary input in the available match did not select them. Neither minigame exposes a mid-round save. Precise collision, scoring and animation paths remain untested.
- Resident and movie gaps include alternate device responses, interrupts, asset failures and timing-dependent branches. The supported media and the emulated device configuration are fixed. No other game revision, operating system, physical CD drive or hardware audio device was tested.

The [path setup](../tests/path_cases.py) supplies registers, memory and pointer operands solely to the DOS comparison harness. It does not contribute to gameplay. The harness compares generated C against original relocated x86 in Unicorn. It checks instruction behavior independently of the host's rendering and sound.
