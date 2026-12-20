# Magic Dynasty port notes

## Original installation

`PLAY.BAT` starts `GAME.EXE`. The generator checks the executable digest and translates its DOS/4GW LE code. The port uses the original `DYNASTY.CFG`, `CONFIG.SYS` and the `FLI`, `FNT`, `FST`, `MAP`, `MUSIC` and `WAV` directories. The DOS extender and the standalone hardware setup utility are outside the game target.

The verified configuration uses Sound Blaster at 220h with IRQ 7 and DMA 1 and MIDI at 330h. Tests also exercise raw music, MIDI without effects and silent playback. Only replay copies receive fixed speed, volume and sound options. The original directory and its saves are never used for writes.

## Controls

Left-click to select a unit or a command. Drag a rectangle to select a group. Right-click to give an order. Use F10 for save, load, speed, volume, objectives and return to title. Press F11 or Alt+Enter to switch fullscreen. The window accepts an initial integer `--scale`.

The game stores options in `CONFIG.SYS` and progress in `SAVGAME1.SAV` through `SAVGAME7.SAV` beside the executable. The local resource package starts with empty slots.

## Coverage

### Longer Windows x64 replays

This run loads the normal mission save and lets the battle continue through 134,000 retraces. The ordered frame digest includes the later title. Continuing missions 1, 5, 7, 8 and 10 in the same way added no new blocks. Mission creation remains separate from ordinary menu loads.

The 93 normal replays reached **14,522 of 23,828 eligible blocks (60.95%)**, up 1 from 14,521. 11 special entries reached 9,019 blocks. The DOS comparisons covered all 23,828 eligible blocks. The union was 100%. No blocks were excluded.

Save-based verification is **Complete**. Both builds passed the [long replay survey](../../../docs/build.md#long-replay-survey) checks.

### Earlier results

Run the suite from the repository root with the original directory.

```powershell
uv run --locked build.py dynasty --game "D:\DOS\DYNASTY" --verify --coverage
```

Results below are cumulative on Windows x64 with the Chinese version 1.0 (August 1996). No blocks are excluded. Each column counts distinct blocks and the union deduplicates overlaps.

| Batch | Gameplay | Special | Compared with DOS | Union |
| --- | ---: | ---: | ---: | ---: |
| First mission, save and cold reload | 6,419 (26.94%) | 0 | 23,828 | 23,828 (100%) |
| All missions, combat, economy, options and endings | 13,920 (58.42%) | 9,019 | 23,828 | 23,828 (100%) |
| Long battles, healing, repair, construction and equipment | 14,521 (60.94%) | 9,019 | 23,828 | 23,828 (100%) |

The regular build and the coverage build produced identical images at all 558 checkpoints and identical first-mission save contents.

### What the suite checks

- 92 gameplay replays use a normal start or load a save through the title menu. The first pair checks save and reload across processes. Other checks cover all twelve objectives, grouping and orders, trade, hiring, production, equipment, naval units, mission transitions, defeat and the final credits. The first ten missions run for up to 63,200 retraces each, including enemy attacks and returns to the title screen.
- Eleven special replays supply the game's own `stage=N` argument for missions 2 through 12. Each starts a game, opens F10 and saves to slot 1. Later replays start a fresh process with an empty DOS command line and load the resulting file normally. Only 53 blocks in the special runs are absent from the gameplay set.
- Prepared saves preserve the game's record layout. The suite compares building at 699, 700 and 701 silver, repairing headquarters at 499/500 and 999/1000 health, and healing a wounded soldier versus one at full health. It also tests exhausted resources and the game's outcome checks with either headquarters destroyed. These saves have no checksum. The tests compare frame sequences, audio activity, exit timing, edited save names and persisted settings. Quitting through the title menu and finishing the credits both return 236 in this release.
- The separate x86 comparison executes the generated block and relocated DOS instructions from matching fixtures. It checks the next address, general registers, defined integer flags, memory writes and interrupt or port events. Reference faults may use another fixture. Any discrepancy fails the comparison. A passing fixture does not exercise every possible input or verify every floating-point result.

### Remaining gameplay gaps

Save-based verification is **Complete** for this installation. Of the 9,307 blocks outside normal play, 4,875 lie in library and device code, including alternate hardware and error paths. The other 4,432 include optional opening sequences whose files are absent here, command-line handling, alternate text input, class-specific orders, placement rules and AI responses. Several unit types have no instance in any of the twelve initial saves. Creating their full live state would require consistent object references, terrain occupancy and pending orders. Extending the battles also led to repeated combat and defeat on multiple maps. These gaps remain in the inventory.

Victory and defeat fixtures check the game's own transitions. The suite does not establish an uninterrupted victory from mission 1 through 12. Other releases, the DOS hardware setup utility, other hardware configurations and platforms beyond Windows x64 were not tested. Generated code, save files, frames, traces and coverage maps stay under the ignored `.work/` directory.

## Generator

pcrecomp handles LE relocation, Watcom procedure starts, interrupt stubs and switch table validation. Recognizing zero padding before pointer tables removed 23 explicit table offsets from this port. The generated block inventory, all 103 replay hit maps and x86 comparison results were identical before and after that change. This port retains the executable digest, interrupt entry points, locations and lengths of the two tag-3 destructor lists, compact switch layouts and other image-specific addresses.
