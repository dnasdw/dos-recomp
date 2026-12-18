# First Queen IV desktop port

## Running the game

Keep the original resources, including `GRBUF.COM` and `HITOBUF.COM`, beside the executable. MAIN reads both COM files as data. Keep `FQ4.SYS` and all four preallocated save files, `FQ4GD.0` through `FQ4GD.3`. The game retries missing file opens and can appear to hang if resources are absent. Only the four save files can be opened for writing. Back them up before playing.

- Press Esc during the opening to advance to the title. The publisher and title screens have their own delays.
- Enter five digits at the Chinese manual prompt. The supplied MAIN revision accepts `12345` in the replay.
- Click an existing slot or the bottom row for a new game. Use the mouse for commands and the arrow keys for movement. The disk icon on the world map opens the system menu for saving, loading and quitting.
- F11 or Alt+Enter toggles fullscreen.

## Supported input and runtime

[The generator](../generate.py) checks SHA-256 for `SPIC.EXE`, `FQ4OPN.EXE` and `MAIN.EXE`. It uses the executable selected by the batch file. `MAIN.ORI` is a different revision. The original prompt and input handling remain in the translated code.

Each program loads at segment 0200h. The host supplies SPIC's command tails and preserves video memory between the title and its Chinese overlay. The translated drivers program the timer and both OPL3 banks. The host implements the font reader's XMS transfers. The [EMS adapter](../../../common/dos_ems.h) uses pcrecomp to map MAIN's two eight-page allocations through the frame at D000h. MAIN installs an INT 15h keyboard intercept and a mouse callback. The game uses planar VGA at 640 × 480.

The two font readers request read/write access for read-only assets. The generator changes those open modes in the translation only. It also translates the Borland stack-built interrupt stub and the XMS entry calls through host services. The original files stay untouched.

## Verification

`--test` starts a new game, checking the publisher, title, prompt and castle frames with Sound Blaster 16 configured at 220h in a temporary copy. `--verify` also compares the shuffled random state and run-length decoder with DOS instructions running in Unicorn.

The [campaign replay](../tests/verify.py) uses the SHA-256 of slot one to identify the tested map and roster. It checks exploration, combat, movement, damage and a casualty message. A separate run saves to an empty fourth slot, compares the campaign payload, restarts, loads that slot and exits through the closing picture. A different slot one skips these campaign-specific checks.

### Constructed saves

[Checkpoint replays](../tests/checkpoints.py) generate a new copy of slot one per case. The tests exercise all five map events checked at `1a58:02e2` and 38 spells and a no-spell control. All save offsets below are hexadecimal and refer to the identified campaign.

- **Story.** Set the word at `0016` to 6, 8, 10, 20 or 22 (decimal). Loading the slot starts scene `01f4`, `01f5`, `01fc`, `01fe` or `01f7`, respectively. Click through the dialogue to return to the map. Each preceding counter is a negative control. Unicorn checks the original scene selection and counter increment.
- **Orders.** With spell 1 assigned, load the same slot six times and use the world map commands for time, movement, diplomacy, party editing, roster details and map display. In the party editor, open the destination list and select a member. Six additional runs enter combat and check the toolbar with Space released. Compare the original slot after every run.
- **Spells.** Change the third team's leader to class 6 and equip the spell at character offsets `0c` and `17` respectively. The character record begins at `0e12` plus the word at `7342`. Fill the four class spell entries at `06df` with the same ID. Use the magnifying glass, choose the third team and hold Space in combat. The replay checks the caster, the native handler against the DOS dispatcher at `0a59:ce85`, and the effect frame. Spell ID zero is the control.
- **Exploration.** Change only the third team's location at `7334` in the spell 1 save. The 26 destinations include outdoor battles, shops and indoor events. The routes include a river crossing at `003b`, an interior at `012b`, a dungeon at `015b` and the tavern at `017d`. Check each selected scene, the frame after ten clicks and the untouched source slot.
- **Ending.** Set the third team's location word at `7334` to `0150`. Set bit 1 of byte `02a1` for the ending and leave it clear for the control. Explore with that team and advance the five messages. The replay checks the epilogue, both sets of credits, the copyright screen and the character roll. This route goes through the map script and skips the preceding battles.

The character roll repeats. Hold the number-row keys **1 + 3 + 5** together during the roll to reach the original reset loop at `1a58:0548`. DOS prints a reset prompt there. The desktop window retains the last graphics frame, so close the window to finish. This path is separate from the system menu's normal exit through SPIC.

These checks cover selected scenes and casts and one ending branch. They do not establish full campaign progression, every spell's damage and duration, alternate outcomes, other DOS revisions or other sound configurations.

### Shop visits

The [34 shop replays](../tests/counters.py) load the same party through slot one. They set the balance at `047e` in units of ten gold and check that slot one stays unchanged. Each run starts with a blank fourth slot.

- At `0130`, try all seven spells. For the 800 and 1,000 gold prices, try ten gold below, exactly enough and ten gold above. The purchase code checks the price at `1a58:7d43`. Walk back through `0051` and save to slot four. In 13 runs, compare the balance, spell count at `06de`, new spell at `06e3` and following lists. A successful purchase increases the count from four to five. Insufficient funds leave the lists intact. Requesting the same spell twice charges only once, even with enough money for two purchases.
- At `0121`, try four elemental wards, a repeated request and balances of 2,990, 3,000 and 3,010 gold. The DOS routine compares against 300 at `1a58:7955` and deducts the cost at `1a58:795d`. At `012c`, request a sword appraisal with 490, 500 and 510 gold. Check the counter frames and encounters at `0056` and `0034` on the way back. These runs leave slot four empty, so they do not verify a saved ward or appraisal.
- Check the toolbar, camp menu, short mouse movements and arrow keys. The game can enter an encounter before the party reaches the save menu.

In a coverage build, each replay checks the branches taken in module 2 at CS `1a58`. A ward can charge the party at `795d`, reject an existing ward at `796c` or report insufficient funds at `7971`. Appraisal takes `7b0f` or `7b05`. The spell shop takes `7e4d` or `7e6c`. Buying twice with only one fee available exercises both spell branches in one visit. The fourth-slot comparison checks the net change because a block bitmap cannot count charges.

For this batch, a separate check ran the relocated DOS routines with the same balances. It checked all four ward bits at the three prices and repeated the eight successful requests. It also checked the three appraisal balances and the six spell price boundaries. These comparisons do not add gameplay hits.

### Saved transactions

The [return trips](../tests/commerce.py) compare 21 fourth-slot saves with a second save after a cold start. Choose slot four from the title screen and save to it again. Compare bytes `08` through `1f` and the full campaign payload from `0100` onward. The checks cover both successful and refused transactions.

- **Wards and appraisal.** The encounter scan at `1a58:1ac4` checks the low location byte for foreign teams. For the return to `0056`, move the two faction 4 guards to `0055` with their allies. For `0034`, move one faction 5 guard to `002d`. Change only those location bytes in the prepared slot. The six ward visits check the four protection bits at `42ba` and balances around 3,000 gold. The three appraisal visits check byte `04a4` around 500 gold. A separate control leaves the guards in place and selects the party to fight at `0056` instead of saving.
- **Class changes.** At `011c`, select the first soldier in the list and try each of four classes with ten gold below, exactly at and ten above the fee. Check the updated class at `42be`, the balance and the return to `0018`. Choosing the current class leaves both class and balance unchanged.
- **Goods.** Try all 12 rows at `01c2`. The 24 cases include single items and bundles of two and ten. Buying up to 99 units succeeds. A purchase that would take stock to 100 fails before the price check. Coverage builds check the original branches at `1a58:8064`, `8073` and `8078` for success, insufficient funds and excess stock. These visits check the counter frame and leave slot four empty.
- **Recruits and mounts.** In the [field replays](../tests/routes.py), hire a level-four mercenary at `014c` with 570, 580 and 590 gold. At 580 the balance falls to zero, the reserve team `fc` gains a member at `4260` and the following records move forward by two bytes. Check all ten members of the visiting party. At `0144`, try buying a horse for 2,000 gold. Check the rider and balance on screen and the return to `0044`. The encounter prevents a fourth-slot check for the horse.

A separate run of the original DOS instructions checked 12 class choices, 24 stock and price decisions, three recruitment fees and four horse purchases. The class and recruitment checks compared saved values. The stock and horse checks compared the branches taken in the desktop replays. These reference checks do not contribute gameplay hits.

### World map and combat

The [56 world map cases](../tests/world.py) cover movement, diplomacy, roster and map controls, equipment and party editing. Check the destination words at `7310`, `733c` and `7360` for three parties, including cancelling a destination. Issue equipment orders in both selection orders. Reload the resulting saves to replace, return or pass a weapon and compare the stock and character records. Moving a soldier, changing leaders, forming a party or dismissing a member can change the length of a roster. Read each saved team by its member count and compare the resulting member lists.

The field survey tried 332 locations from the map data. At 69 of those locations the game first requested a party for combat. Choosing the party opened all 69 scenes. The survey also tried 1,169 directional approaches across 231 locations. The retained 48 routes check the sequence of scene IDs and the final frame. They include an encounter followed by scenes `01f8` and `01f9` at `0027`, and a round trip from `015c` through `0154`.

The combat checks cover 24 commands and menu selections, including the observation windows, status display, formations and automatic combat. Another six checks click the sidebar and hold and release the mouse across rows. The DOS handler at `0a59:97e8` tracks the destination until release. The tests compare the selected frames and verify that both save slots stay unchanged.

Two longer replays start with the turn counter at one. Advancing time through the hourglass triggers `01f4`, `01f5`, `01fc`, `01fe` and `01f7` in order. The resulting save records turn 32. Interleaving map clicks with the same hourglass input interrupts this sequence and leaves slot four blank.

### Coverage

On Windows x64 the 336 gameplay replays of the Traditional Chinese edition reach **11,631 of 14,814 blocks (78.51%)**. The tested `MAIN.EXE` has SHA-256 `e6aa90bfba9af64ca0837ae0230bc4b83b92b31d33e611702935b32ef540c18e`. The tests require the [identified slot one](../tests/verify.py) for this campaign.

| Gameplay checks | Replays | Additional blocks | Cumulative hits |
| --- | ---: | ---: | ---: |
| Previous suite, including the 34 shop visits | 127 | 9,567 | 9,567 |
| Saved transactions, restarts and goods | 66 | 128 | 9,695 |
| Orders, party editing and equipment | 56 | 510 | 10,205 |
| Field routes, combat controls, hiring, mounts and campaign progression | 87 | 1,426 | 11,631 |

The 209 added replays retain every previous hit. They add 2,064 blocks in module 2, with 1,135 in `0a59`, 928 in `1a58` and one in `2274`. Block counts in the table use the union in row order.

The regular build ran 330 replays together and the six pointer checks separately. The coverage build ran all 336 together. The replay scripts, 516 retained frames and 1,336 save files matched byte for byte across 334 fresh directories per build. The original campaign check reuses one directory for exploration, saving and restarting.

There are no special entries or exclusions. The 5,724 DOS comparison paths cover all 14,814 blocks, including music dispatch, input waits, XMS calls and exit through SPIC. The union is 14,814 of 14,814 (100%).

The [coverage report](../../../docs/build.md#guest-block-coverage) lists 3,183 gameplay gaps. SPIC and the opening account for 383 and 224 respectively. Both run before the campaign picker. MAIN has 1,799 gaps in `0a59`, 746 in `1a58` and 31 in `2274`. These remain in the inventory.

Save-based verification is **Complete** for this campaign. The retained suite covers every block reached in the 2,870 exploratory runs. The survey varied map entrances, movement, party selection, equipment, balances, roster actions, combat controls and time progression. It found no further reproducible save or input sequence for the remaining blocks. For example, `0a59:4b78` tests live field entries, `0a59:7498` dispatches on the current combat dialog and `1a58:400d` reads a transient selection on the stack. The campaign save cannot resume those states directly. The survey does not establish that the remaining blocks are unreachable. Untested scenarios include uninterrupted play from a new game to the ending, every battle outcome, saving after the mounted encounter, other revisions and other platforms.
