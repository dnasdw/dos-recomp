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
- **Exploration.** Change only the third team's location at `7334` in the spell 1 save. The 25 destinations include outdoor battles, shops and indoor events. The added routes include a river crossing at `003b`, a dungeon at `015b` and the tavern interior at `017d`. Check each selected scene, the frame after ten clicks and the untouched source slot.
- **Ending.** Set the third team's location word at `7334` to `0150`. Set bit 1 of byte `02a1` for the ending and leave it clear for the control. Explore with that team and advance the five messages. The replay checks the epilogue, both sets of credits, the copyright screen and the character roll. This route goes through the map script and skips the preceding battles.

The character roll repeats. Hold the number-row keys **1 + 3 + 5** together during the roll to reach the original reset loop at `1a58:0548`. DOS prints a reset prompt there. The desktop window retains the last graphics frame, so close the window to finish. This path is separate from the system menu's normal exit through SPIC.

These checks cover selected scenes and casts and one ending branch. They do not establish full campaign progression, every spell's damage and duration, alternate outcomes, other DOS revisions or other sound configurations.

The twelve additional locations add 138 gameplay blocks in module 2
at CS 0A59h. The shared clicks stop before selecting goods or checking
a purchase at the indoor counters.

The 92 Windows x64 gameplay replays reach 9,173 of 14,814 blocks (61.92%). With 5,724
DOS comparison paths, total coverage is 14,814 of 14,814 (100%). The paths
exercise the music dispatch, input waits, XMS calls and exit through SPIC.
The font readers use the port's read-only mode in both images. The
[coverage report](../../../docs/build.md#guest-block-coverage) lists
gameplay gaps by program.
