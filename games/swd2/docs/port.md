# Xuan-Yuan Sword II

[Game README](../README.md) · [Build and test](../../../docs/build.md)

## Revision and execution

The [generator](../generate.py) checks all five MZ hashes, including SWD2.EXE starting with SHA-256 `01e5193b804e` and the supplied MEO.EXE starting with `ac7ce3378a46`. Other MEO variants are untested. PLAY.BAT runs SWD2.EXE. The resident launcher at 0200h uses DOS EXEC to run each child at 0700h. The children exchange a return tag and party data at 4000:0000. MT starts RPG, DE starts DEMO, MO resumes the opening, FI enters FIG and CO returns from combat.

MAPA, MAP0, CHNA*, DATE2, ITEM, ITEM2 and ORC have EXE names but the game reads them as data. The launcher does not execute the installer, editor, joystick tools or programs under GA. Keep the original subdirectories next to Swd2Native. The host maps DOS paths under C:\SWD2 to this directory.

## Controls and saves

Use the arrow keys, Enter or Space to confirm and Escape to cancel. Confirm three choices on the opening screen. On the title screen press Enter and choose the upper entry for a new game or the lower one to continue. Escape finishes naming. In the field press Enter, then choose the top book for settings, loading, saving or exit.

Each numbered slot consists of SAVE.DA1 through SAVE.DA5 (1,350 bytes), MAPZ.DA1 through MAPZ.DA5 (38,147 bytes) and NAME1.DSK through NAME5.DSK (514 bytes). RPG also writes a working MAPZ.DA0 and the Q files for transitions. It ignores failed reads during loading. The port checks for missing or short components before taking the existing cancel branch.

## Reproducing the tests

Run from the repository root on Windows. Use a source directory that still has the supplied first slot. Only verification needs the original slot contents. The [smoke test](../tests/smoke.py) pins NAME1.DSK for the initial name sheet, and the full suite also checks SAVE.DA1 and MAPZ.DA1. The supplied slots two through five lack matching name sheets.

```powershell
uv run --locked build.py swd2 --game "D:\DOS\SWD2" --verify --coverage
uv run --locked build.py swd2 --game "D:\DOS\SWD2" --verify
```

The [scenarios](../tests/scenarios.py) start SWD2 each time. Workers use private resource trees and reset writable files before each case. The [save builder](../tests/saves.py) keeps the original map index and name sheet, and changes selected little-endian fields in the party file. There is no checksum on the records read by this revision. Map entries supply the camera, actor arrays, filenames and chapter. For pending conversations the builder sets the actor offset used by RPG command 48. RPG consumes it at 0700:0129 after a normal load. The suite leaves all CHNA and MAP0 records intact.

The [checks](../tests/verify.py) retain module and resource traces and frames under `.work/swd2/verify-*/`. The frame hashes are regression references from inspected native replays. The independent DOS comparisons use [compiled paths](../tests/path_cases.py) and compare CPU and memory results with the original instructions. See [guest block coverage](../../../docs/build.md#guest-block-coverage) for the inventories, masks and reports.

## What the replays check

- The 236-second new game follows the title, naming screen, sword sequence and opening conversation into the first map. The test confirms the return from DEMO to RPG. A separate prepared event in CHNA1 shows a trial message and exits via 0700:5BFC. Forcing this pending event does not establish which normal story paths lead to it.
- Saving into slot two preserves all three parts apart from the clock-driven random cursor at 049Ch. A fresh process loads the result. With a truncated NAME2.DSK the next load cancels before RPG overwrites its live party.
- Map changes include the first town, a shop and the transition from FOG to AREA2. A weapon priced at 25 is checked with 24 and 25 on hand. Other cases cover poison at one and two HP, party changes, equipment, field magic, insufficient energy and insufficient ingredients.
- The pot accepts two ingredients, produces a result and rejects unsuitable items. In battle two saved random cursors yield different capture results. The first inventory word after victory is 446 or zero.
- Walking reaches a random battle. The shorter encounter cases use the game's own F10 check at RPG 0700:1FA8 while moving. The first victory leaves 47 money and party HP of 59, 56 and 65. Three defeats return through FIG, save zero HP and reopen slot one. At FIG 0700:2115 levels 14 and 15 exercise the comparison against an enemy seven levels below the leader.
- The music test checks OPL output. The victory case loads SP106.VOC and writes 18,296 direct DAC samples during combat. The Sound Blaster mixer holds each unsigned sample until the next write, with a one-millisecond limit to bound the final DC offset. No physical sound card or sample-perfect hardware comparison was used.

### Windows desktop check

A separate launch of the regular executable opened a 1600 by 1000 SDL window. Timed Windows key messages loaded the supplied first slot, started a battle, won and returned to the map. Closing the window exited with status zero. The license dialog also opened and closed normally.

RPG reads the DOS clock at 0700:4CB0 and adds hundredths of a second to the random cursor at 049Ch. The interactive clock uses wall time. Replays use elapsed time. The desktop victory differed from the fixed replay in two bytes of SAVE.DAQ, the second member's HP (59 versus 56) and the low byte of the random cursor (55h versus 53h). Changing only the starting cursor from 1000h to 1002h reproduced all 1,350 bytes of the desktop result. This timing check is separate from the coverage counts.

## Coverage

Windows x64, supplied revision, no exclusions. The initial title and world-map baseline reached 2,064 of 9,424 blocks. Allowing RPG to update MAPZ.DA0 removed the write-error path and left 2,059 gameplay blocks. Compiled paths compared all 9,424 blocks with the DOS images. Neither count measures story completion.

The first expanded batch ran 180 replays, including a cold restart with slot two and a retry with a truncated name file. It reached 6,977 blocks (74.03%). The 4,516 DOS comparison paths made 40,898 visits and covered all 9,424 blocks. There were no special entries.

The next batch ran 252 replays and reached 7,177 blocks (76.16%). It added original events from all seven CHNA script files, tile triggers, capture outcomes, a fourth party member and additional item and ability cases. The DOS comparisons and exclusions were unchanged.

Adding the trial event, shop confirmation, inventory categories, field and battle rejections and level boundary raised the count to 7,194 blocks (76.34%) in 261 replays. This batch also passed the regular Windows build.

The final batch added poison across battle return, three temporary enemy effects and two longer four-member fights. Save-based verification is **Complete** for this revision on Windows x64. The suite ran 264 scenarios, one startup smoke test and two additional cold starts. The coverage and regular builds produced byte-identical results for the 275 retained frames and 264 scenario traces. The suite used zero special entries and zero exclusions. The union counts each block once.

| Image | Gameplay | Gameplay gaps | DOS comparisons | Union / eligible |
| --- | ---: | ---: | ---: | ---: |
| SWD2 | 14 | 1 | 15 | 15 / 15 |
| MEO | 262 | 148 | 410 | 410 / 410 |
| RPG | 3,171 | 830 | 4,001 | 4,001 / 4,001 |
| FIG | 2,935 | 959 | 3,894 | 3,894 / 3,894 |
| DEMO | 819 | 285 | 1,104 | 1,104 / 1,104 |
| Total | **7,201 (76.41%)** | **2,223** | **9,424** | **9,424 / 9,424 (100%)** |

### Remaining gameplay gaps

All 2,223 gaps remain eligible. The survey varied title inputs, map and actor combinations, battle groups, random cursors, levels, inventory, ingredients and ability lists. After the final additions the only extra hits in successful exploratory runs were the five old write-error blocks at RPG 0700:7CF8–7D0E. Reproducing those would require a failed write to the working file. Other examples illustrate the limits of prepared slots.

- SWD2 0200:000F handles a failed DOS memory resize before the game can load any slot.
- MEO 0700:0E51 and 0E69 are alternate AND and XOR drawing loops. DEMO 0700:16A7 is another drawing variant. The palette and opening inputs left these unused. A saved party cannot select the graphics primitive or change the music driver. DEMO alone has 169 gaps in its 08C7 sound segment.
- RPG 0700:5BFF handles a script action that the tested chapter and actor combinations did not request. Other gaps include collision branches, flag-dependent chapter events, alternate drawing loops such as 0700:683A and device paths. Loading a pending actor does not reconstruct every preceding quest decision.
- FIG 0700:0B1E, 28BA and 28CD depend on temporary combat counters. FIG builds these in battle. The field save cannot set them. Long battles still leave particular enemy choices, effect orders and expiration times unobserved. Alternate drawing routines include 0700:6D47.

The replays sample events across the game. No continuous start-to-ending playthrough, exhaustive quest-state search, alternate hardware configuration or other platform was tested.

### Diagnostic outside the gameplay suite

Forcing ability 2, 3, 8, 41 or 105 into the leader's first skill slot can reach FIG 0700:5C4C with DS:313A and DS:2F2B both zero. The affected records do not select a party target before the effect uses the target word. Repeating the selection after a prior ally-targeted turn also reproduced the fault. These artificial assignments are excluded from replay counts. No block was removed.

With those input words, executing the original FIG instructions from 0700:5C4C raises interrupt 0 at 0700:5C66. Subtracting 0106h from zero leaves FEFAh, whose quotient on division by 159 exceeds AL. Valid record offsets 0106h, 01A5h, 0244h and 02E3h produced indices 0 through 3. The native host reports the same divide error. Whether normal progression can supply these particular combinations is unknown.

## Generator review

The [pinned pcrecomp revision](../../../cmake/pcrecomp.rev) provides MZ relocation and entry checks through `load_dos`, segmented near-pointer decoding through `near_tables`, control-flow discovery through `discover` and instruction lifting through `lift_blocks`. The [shared translator](../../../common/translate.py) emits the host dispatch and coverage inventory.

SWD2 supplies its executable hashes, load addresses, interrupt roots and table layouts. The similar launcher in SWDA also places its children at 0700h, but those placements are properties of the games. No extra DOS decoder, loader, analysis pass or instruction implementation was needed. The opt-in direct DAC mixer belongs to the DOS Ports sound host. The pcrecomp checkout and pin are unchanged.
