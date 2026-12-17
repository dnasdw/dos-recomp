# Dark Seraphim desktop port

## Playing

Use a writable copy of the DOS installation. Keep `DARKS.SYS`, the four preallocated slots `DKGD.0` through `DKGD.3`, and the original resources. These include `HITOBUF.COM` (data), `FONTCHI.CHR` and both ASV files. The game retries some failed opens indefinitely. Back up existing saves before playing.

- Click a populated row to resume. The two bottom rows start a new game and play the opening, respectively. The opening returns to the menu after the last scene.
- Click or press Enter to advance dialogue. Hold a direction key or the left mouse button to move on the field.
- On the party screen, the top-left hand returns to the map. The computer icon at the bottom of the left toolbar opens save, load and quit commands.
- F11 or Alt+Enter toggles fullscreen. Use `--scale 2` for an initial 1280 × 960 window.

## Supported revision

The [generator](../generate.py) verifies SHA-256 for `MAIN.EXE`, `FONT.COM`, `OPEN.ASV` and `END.ASV`. It uses pcrecomp's EXEPACK decoder and MZ loader for MAIN, then runs the game's ASV decoder at `172c:2012` during generation. The resulting four modules are compiled into the executable. Desktop play requires no DOS emulator.

The host starts the translated font driver with the command tail from `GO.BAT`. It supplies the drive byte normally left by `DARKS.EXE` and resolves the DOS drive prefixes in the game directory. This skips the CD launcher, its batch-file changes, installer and separate publisher logo. Only the four save slots can be written.

MAIN loads at segment `0300` and enters at `0746:0000`. It chains its INT 15h keyboard hook to the resident font handler. The driver reads the entire font in 4 KiB chunks, so the host reserves 512 KiB for its nominal 400 KiB XMS request. The original menu code clears the glyph buffer before asking for the out-of-range padding character `8140h`. A failed XMS read leaves that buffer blank.

The translated game decodes each ASV through the EMS frame at `d000`. At `3381:0100` the host compares the expanded image with the version produced by the DOS decoder during generation and dispatches to the corresponding compiled program. Both overlays count VGA retraces for pacing. The host supplies 60 pulses per second.

## Verification

`--test` uses empty slots and `SOUND=2,220h` in an isolated directory. It checks the menu, the first town and two dialogue frames, keyboard and mouse input, and nonzero FM output.

`--verify` runs the original EXEPACK stub in Unicorn and compares its entry point, stack and entire relocated image with the static loader's output. It also continues through the prologue to the first playable field, checks movement and plays the full opening. A separate copy puts `END.ASV` in the opening slot to test the ending through the final credits. This exercises the shared loader without playing the campaign to its conclusion.

The [campaign test](../tests/verify.py) recognizes the supplied first slot by SHA-256. It saves to slot two, restarts, loads that slot, enters the river area and exits from the party screen. It compares the saved payload with the source slot and the header with MAIN's DOS load and save instructions in Unicorn. Two initial load counts exercise ordinary increment and carry from `0000ffff` to `00010000`. Elapsed time and the shuffle table can change during play and are excluded. A different or missing first slot skips the campaign and checkpoint tests.

### Playable checkpoints

The [checkpoint test](../tests/checkpoints.py) writes five groups of four slots under the printed `darkag-checkpoints-*` directory. Start the executable in a group, select a row and click the top-left hand. Use Enter to advance dialogue. Each `slot-N` subdirectory contains the recorded inputs, trace and any captured frames. All four save files must remain byte-identical during each replay.

| Row | `story` | `battle` | `special` |
| --- | --- | --- | --- |
| 1 | Bridge confrontation | Waterfall cave, pause and resume | Castle of the Lord of the Flies, audience |
| 2 | Tower of Babel, two scene changes | Road to the underworld, hold Left and re-engage | Pandemonium, four party members and special damage |
| 3 | Sodom, search for Sarah | Cliff, 1 HP, defeat and return to the menu | Silver Palace, crowded melee |
| 4 | Desert village, conversation and return to the field | Swamp, hold the mouse button to move north and defeat an enemy | Pantheon, final conversation, stairs and ending credits |

The two samples of four maps are fixed draws from separate pools of eight, using one Python random generator seeded with `20261217`. The `alternate` group flips one story flag per row. The `control` group leaves the battles unpaused, omits movement and restores the leader's usual 250 HP in row 3. The four `special` cases are additional targeted checks. The Pantheon script changes maps and loads the original `END.ASV` directly.

The [DOS reference](../tests/reference.py) runs MAIN's map lookup and the first conditional jump for each paired story and the castle event. For each landed melee attack it restores both units, equipment fields and random state, then recomputes damage starting at `0746:1d77`. It checks the resulting HP for both melee and special damage, including lethal hits. The reference starts after hit detection and uses the native damage amount for special attacks. Frame hashes are native regression checks.

These saves change the location and selected state without playing the preceding chapters. They are suitable for testing a specific scene. Full campaign continuity, every combat and item interaction, other sound settings and other releases remain unverified.

A four-member party also opens the inventory on map 5. The replay
checks the medicine description, selection and four rows of party statistics.
The slot must remain unchanged.

Three separate replays load four members on map 5 and open the bonus menu.
Spending two points manually, undoing those two points or choosing Auto
leaves 3, 5 or 0 points respectively. Each replay moves the second member
to reserve and saves to slot two. The tests compare the remaining points,
all bytes from offset 0100h onward and the unchanged first slot.

## Extended coverage

With the identified campaign, `--verify --coverage` starts a four-member
party on 39 more maps. The new routes include the four-map chain from
01C7h to 005Ah and two visits to 01E6h. The suite checks the initial
event against DOS and verifies 1,096 damage results. The isolated END.ASV
substitution counts as one special replay. The Pantheon save reaches
the ending normally. The special replay adds no unique blocks.

Fourteen of these routes use a second set of field and interior coordinates.
They include the exit from 0100h to 0001h and 389 damage comparisons.
The tests check the complete map sequence and the unchanged slot. They
leave unsampled event flags and encounters for further play.

The fourteen starting positions add 190 gameplay blocks, 187 in MAIN
at CS 0746h. The party follows the same inputs at each location.
Changing the party or moving before the first encounter can alter the
subsequent fights.

When constructing more saves, skip the empty map records 001Fh through
0030h. The original MAIN table at DS:BF0Bh gives them zero width and
height. The coordinate calculation at 0746:CA85h divides by zero there.
These invalid slots do not change the block inventory.

The 70 Windows x64 gameplay replays reach 7,535 of 11,857 blocks (63.55%). With
4,733 DOS comparison paths, total coverage is 11,857 of 11,857 (100%).
The paths check the font driver's XMS calls, retrace polling, display
buffer copies and overlay returns. See the
[coverage report](../../../docs/build.md#guest-block-coverage) for the address list.
