# REKO3 desktop port

## Running the game

Keep the original `*.R3` resources and `ZIKU.16P` beside the native executable. To bring in an existing campaign, copy both `MSAVE0.R3S` and `ESAVE0.R3S` for slot one. The remaining slots use digits 1 through 4. Keep backups of both files before overwriting a slot. The host permits game writes only to these ten names.

Press **Enter** at the initial password prompt for this release. Use the mouse for the menu. From top to bottom the choices start a campaign, load a save, change settings and play the introduction. Click to leave the introduction or advance dialogue.

In Chenliu, click the scroll at the lower right and choose the fifth entry to save. Click Guan Yu and confirm readiness to enter the first battle. After confirming the objective, click a unit and a destination to see its action menu.

## Supported revision

The [generator](../generate.py) checks the SHA-256 digests of all seven programs before using any offsets. The shell runs at segment 0200h. SBOPL2, GRPDRV and TF-DED remain resident at 0300h, 0480h and 0A00h. MAIN, OPEN and END share the arena beginning at 0B00h. MAIN returns a status to the shell, which selects the next program.

The translated drivers handle music, graphics and decompression. The host supplies DOS and BIOS services, VGA planes, the mouse callback and FM synthesis. TF-SSC patches viewport dimensions, sprite sources and direction inside its own code. The generated blocks read those operands from guest memory. Running the native program requires no DOS emulator or separate DOS executables.

The generator uses MZ relocation records to find pushed callbacks to three C++ runtime routines. It derives five switch sizes from bounds checks in MAIN. The game supplies the mutable instruction sites and allowed encodings to pcrecomp. This includes the driver's mask rotations, the glyph operations and the viewport direction. The counter increment and the indirect color call read their patched address fields from CS.

## Verification

The [build guide](../../../docs/build.md) describes the available switches. Both suites copy resources into a new directory under `.work/reko3/` and start without saves.

- `--test` starts the shell, installs the three drivers, enters the main menu and begins the prologue. It checks rendered frames and nonzero FM output.
- `--verify` compares the compiled MAIN routines at offsets 1D50h and 1DF0h with Unicorn running the relocated DOS instructions. Four viewport sizes exercise the patched drawing origin, row stride and dirty-tile loop. Replays cover returning from OPEN, starting a campaign, saving in Chenliu, restarting, loading both files, moving Liu Bei at Sishui Pass and shutting down the drivers.

The light lettering on the gold menu background also appears in the DOS release. The native menu matched a DOSBox-X capture at all 640 × 480 pixels when compared at the VGA DAC's six bits per channel. The conversion to eight bits differed by at most one level.

## Story checkpoints

`--verify` also builds three playable sets of slots in separate replay directories. Each starts with a copy of the save made during the Chenliu test. The run prints the paths in the order below. Launch the executable in a set's directory, press Enter, choose the second menu entry and pick a slot. The `slot-N` subdirectories hold replay inputs, traces and 640 × 480 BGRA frames for each slot.

| Slot | Story | Battle | Ending at Luoyang |
| --- | --- | --- | --- |
| 1 | Talk to Zhang Fei and Cao Cao's messenger in Xuchang | Julu, including two AI turns and the arrival of Geng Wu and Min Chun | Neither Guan Yu nor Zhang Fei present |
| 2 | Visit Zhuge Liang and advance to Cao Cao's southern campaign | Qinghe, including Yan Gang's duel with Qu Yi and removal from the roster | Zhang Fei present |
| 3 | Consult Zhuge Liang and negotiate with Lu Su over Jingzhou | Hanshui, Cao Hong's orders and the victory condition | Both present |
| 4 | The council before the last campaign against Wei | Tiandang Mountain, Xiahou De's orders and the victory condition | Empty |

The [test cases](../tests/scenes.py) freeze one random draw for reproducible comparisons. With Python 3.12 and `Random(0x524B33)`, draw a part with `randrange` for each of the four chapters using bounds 5, 4, 5 and 3. Then use `sample` to take two sections each from `[11, 13, 15]` in part 1/0 and `[4, 6, 8, 10, 12]` in part 3/3. Those battles include their own deployment scripts. The sections and parts use zero-based indices.

The paired saves keep the early roster and inventory. MSAVE supplies the slot label and chapter for the objective screen. ESAVE selects the script and section. The cottage case also resumes the entry interaction. The ending cases start after the victory at Ye. They change flags 3Ah and 87h in the saved flag array at 395h. The suite checks how the original DOS routine at 17F6:94E8 reads those bits. MAIN stages the audience and selects END through the resident shell. All three replays check the palace, the ride, the peach garden, the cast roll, the KOEI logo and program exit. The sampled garden scene is monochrome in slots 1 and 2 and in color in slot 3.

The checkpoints skip intervening battles and campaign decisions. They do not test earning the flags, winning the final battle, long-term save compatibility or every dialogue branch. Frame digests are regression checks from reviewed native runs. The replays check audio activity without comparing individual samples.

Six more Julu replays check the retreat and restart prompt, objectives, display options
and three rejected orders after moving Liu Bei. An attack out of range,
unavailable tactics and an empty inventory produce different messages.
Each replay checks both files in the prepared slot.

Another Julu replay starts from the same deployment in slot one. Select
Liu Bei in the friendly roster, move and wait on each of the first two
turns, then advance the reinforcement dialogue. On the third turn he
attacks the adjacent infantry. The replay checks the first move, the
reinforced roster, the experience award and the end-of-turn prompt.
Both files in the original slot must remain unchanged.

Four Julu replays vary the display settings before ending orders with
the troops still in place. Check the first computer attack, the battle
after reinforcements and the map or confirmation prompt at 491 seconds.
No orders or reinforcements are written to the paired save files.

Three more replays deploy at Qinghe, Hanshui and Tiandang Mountain.
Each one loads a fresh pair of files in slot one, closes the objectives,
ends orders and selects the first enemy in the opposing roster. Four
frames check the intervening turn and the view of the selected unit.
The original pair of files must remain unchanged.

The four longer Julu replays add 295 gameplay blocks, 265 in module 5
at CS 27F2h. The tests stop before the battle result. They leave other
deployments and reinforcement orders open.

## Extended coverage

With `--verify --coverage`, four additional battle saves complete the
deployment sample for parts 1/0 and 3/3. Five other slots start parts
1/0, 1/1, 1/3, 3/3 and 4/1. Each replay checks the loaded chapter, a
native frame and the absence of save writes.

The 38 Windows x64 gameplay replays reach 14,103 of 23,970 eligible blocks (58.84%).
With 9,601 DOS comparison paths, total coverage is 23,970 of 23,970 (100%).
The extra states include a TF-DED image width, GRPDRV loop counters and
the saved TF-SSC return stack. The [coverage report](../../../docs/build.md#guest-block-coverage)
excludes 27 unreachable shell blocks for low memory, missing mouse,
driver EXEC failure and DOS critical errors.
