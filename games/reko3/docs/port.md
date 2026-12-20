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

`--verify` also builds three playable sets of slots in separate replay directories. Each starts with a copy of the save made during the Chenliu test. Independent replay groups can print their paths in any order. Look for directories with `slot-N` subdirectories. Launch the executable in the parent directory, press Enter, choose the second menu entry and pick a slot. Each subdirectory holds the replay inputs, trace and 640 × 480 BGRA frames for one slot.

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

These four Julu replays stop before the battle result.

## Extended coverage

### Longer Windows x64 replays

The slot-one replay selects the second display setting and continues to request the end of each turn for six more rounds of input. Frames at 603, 803 and 1,103 seconds check the resulting position. The three other display settings gave no new hits. The repeated orders eventually leave the selection prompt open.

The 110 normal replays reached **17,581 of 23,970 eligible blocks (73.35%)**, up 8 from 17,573. There were no special entries. The DOS comparisons covered all 23,970 eligible blocks. The union was 100%. Exclusions remained at 27.

Save-based verification is **Complete**. Both builds passed the [long replay survey](../../../docs/build.md#long-replay-survey) checks.

### Earlier results

Save-based verification is **Complete** for the Traditional Chinese release
on Windows x64. The [generator](../generate.py) pins all seven program hashes.
The 110 gameplay replays reach **17,573 of 23,970 eligible blocks (73.31%)**.
The 72 new cases add 3,470 blocks to the original 38 replays.
No replay uses a special entry. The 9,601 DOS comparison paths cover all
23,970 blocks, so the union counts **23,970 of 23,970 (100%)** once.
The [coverage report](../../../docs/build.md#guest-block-coverage) still excludes
27 unreachable shell blocks for low memory, missing mouse, driver EXEC failure
and DOS critical errors. No gameplay gap was removed from the inventory.

### Reproducing the checks

Run `uv run --locked build.py reko3 --game "<original game directory>" --verify --coverage`.
The [campaign tests](../tests/campaign.py) use normal program starts and load
paired files through the menu. Each group has its own copy of the resources.
Each new case preserves the input pair, replay, trace, sampled frames and any
second-slot output in a named subdirectory before the next cold start.
Replaying the 72 new cases on a regular Windows x64 build reproduced all
79 sampled frames and 170 save files byte for byte. Module loads and exits
matched and both builds produced FM audio.

- **Opening and ending.** OPEN plays through the series logo and starts a
  second loop. Interrupting it returns to MAIN. In section 3/4/7, decline
  both saves. MAIN at `17F6:8D29` passes ending value 3 to the shell.
  END reads it at `0B00:3049` and takes the branch at `0B00:30AF`.
  Check that it reads `END2GRP.R3` before `END1GRP.R3`, shows the epilogue
  and returns through both resident drivers to the shell.
- **Chenliu.** The first inventory byte is at MSAVE offset 069Fh for Liu Bei
  and 06B1h for Guan Yu. Compare taking the Green Dragon Blade with giving it
  back. With seven items, the blade occupies the last slot. With eight it
  stays with Guan Yu. The first free index and resulting eight bytes agree
  with DOS MAIN at `17F6:628C`. The store refuses a 50-gold manual at 49 gold,
  accepts exactly 50 and allows another recipient when Liu Bei is full.
  Selling the blade raises gold from 500 to 2,410. Canceling leaves 500.
  The tests read the balance at MSAVE offset 23h and compare the three
  inventories and the complete event file after saving to slot two.
- **Deployment and Julu.** Try empty, full, canceled and accepted exchanges,
  select and deselect officers, then deploy both brothers. Vary Liu Bei's
  level and first item while keeping the route fixed. Check item descriptions,
  the end-of-orders prompt and the enemy turn. After reinforcements, compare
  the terrain restriction on fire with a different tactic, a bomb, a landslide
  book and a direct attack on the adjacent infantry.
- **Other sections.** Four extra battle saves complete the deployment sample
  for parts 1/0 and 3/3. Five slots start parts 1/0, 1/1, 1/3, 3/3 and 4/1.
  Twelve further checkpoints include Hulao Pass and its first enemy turn.
  Check the chapter resources, frames and absence of save writes.

### Why the remaining gaps stay open in the block report

Screening 225 section starts across 18 scenario parts showed why a section
number alone cannot reproduce the whole campaign. Some late battles require
an existing roster or an initialized map. Loading 4/2/3 directly from the
Chenliu seed left the far pointer at `DS:D37F` null. Replaying the original
DOS instructions at `27F2:F6FF` with that state reproduced the write to the
timer vector at `0000:0020`. The invalid checkpoint and other inconsistent
deployments contribute no replay to the suite. The normal route into that
part of the final battle remains unverified.

The report lists all 6,397 gameplay gaps by module and address.

| Program | Unreached | Limits of the saved checkpoints |
| --- | ---: | --- |
| Shell, SBOPL2, GRPDRV and TF-DED | 1,025 | Driver state, drawing modes and loop counts, including `0300:03F1`, `0480:357D` and `0A00:01D3`. |
| OPEN and END | 2,094 | Shared runtime, message lookup and buffered I/O, including OPEN `0B00:125A` and `0B00:1CDE`, and END `0B00:15D2` and `0B00:2056`. Neither program loads campaign saves. |
| MAIN | 3,278 | 329 blocks in 0B00h, 1,367 in 17F6h, 1,446 in 27F2h and 136 in 37F0h. Examples include event handling at `17F6:DF56`, targeting at `27F2:A782`, live map updates at `27F2:F61A` and roster handling at `37F0:15E2`. |

The remaining battle and event branches depend on prior campaign decisions,
unit positions, terrain and turn history. The prepared pairs do not restore
all of those conditions. The suite leaves full campaign progression, every
possible battle outcome, long-term saves and other platforms untested.
