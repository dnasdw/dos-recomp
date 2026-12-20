# Dark Seraphim desktop port

## Playing

Use a writable copy of the DOS installation. Keep `DARKS.SYS`, the four preallocated slots `DKGD.0` through `DKGD.3`, and the original resources. These include `MICRO.LOG`, `MICRO.MTV`, `HITOBUF.COM` (data), `FONTCHI.CHR` and both ASV files. The game retries some failed opens indefinitely. Back up existing saves before playing.

- Click a populated row to resume. The two bottom rows start a new game and play the opening, respectively. The opening returns to the menu after the last scene.
- Click or press Enter to advance dialogue. Hold a direction key or the left mouse button to move on the field.
- On the party screen, the top-left hand returns to the map. The computer icon at the bottom of the left toolbar opens save, load and quit commands.
- F11 or Alt+Enter toggles fullscreen. Use `--scale 2` for an initial 1280 × 960 window.

## Supported revision

The [generator](../generate.py) verifies SHA-256 for `MAIN.EXE`, `FONT.COM`, `OPEN.ASV` and `END.ASV`. It uses pcrecomp's EXEPACK decoder and MZ loader for MAIN, then runs the game's ASV decoder at `172c:2012` during generation. These four modules and LOGO.EXE are compiled into the executable. Desktop play requires no DOS emulator.

The host plays the original publisher logo with sampled audio before starting the translated font driver with the command tail from `GO.BAT`. It supplies the drive byte normally left by `DARKS.EXE` and resolves the DOS drive prefixes in the game directory. The port leaves CD setup, batch-file changes and installation to DOS. Only the four save slots can be written.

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

The empty-slot replay starts the same party with the leader at 15 HP.
It clicks empty stone and item cells, cancels the formation dialog,
opens the load list and saves to the second row. Five frames cover the
menus and the return to the party screen. The original slot stays intact.
The load counter advances once and all 11,998 bytes after the second
slot's header match the source. The DOS header comparison matched in
both builds. The replay, five frames and four slot files were identical
in the regular and coverage builds. This one replay covers the new
branches from 64 menu trials, including MAIN 172C:017B, 02CF and 07F2.

Three separate replays load four members on map 5 and open the bonus menu.
Spending two points manually, undoing those two points or choosing Auto
leaves 3, 5 or 0 points respectively. Each replay moves the second member
to reserve and saves to slot two. The tests compare the remaining points,
all bytes from offset 0100h onward and the unchanged first slot.

## Extended coverage

### Windows x64 follow-up

Module 4 reads MICRO.LOG and MICRO.MTV. The port provides 256 EMS pages so the player can allocate 208, runs the IRQ7 handler at 046A:0002 and presents 320 × 200 graphics doubled to 640 × 400. The smoke replay checks the moving logo, the final wordmark and nonzero PCM before checking the game’s own FM output. The original four programs still reach 9,681 of 11,857 blocks. The additional program reaches 754 of 1,365, including the audio completion path. The player runs before any save can be loaded. Unvisited blocks include the memory check at 0200:006D and the loop at 0200:16B3. Other DOS device and BLASTER settings are outside the supported configuration.

The 233 normal replays reached **10,435 of 13,222 eligible blocks (78.92%)**. The separate special replay reached 2,232 blocks. The suite compared all 13,222 eligible blocks using 5,257 DOS paths. The union was 100%. No blocks were excluded.

Save-based verification is **Complete** for this revision. The [verification runs](../../../docs/build.md#startup-and-save-survey) used fresh copies with and without counters.

### Previous results

Save-based verification is complete for the tested Windows x64 release.
The 233 gameplay replays reach **9,681 of 11,857 blocks (81.65%)**.
One special entry reaches 1,478 blocks, all shared with gameplay.
The 4,733 DOS comparison paths bring the union to 11,857 of 11,857
(100%). No blocks are excluded. The comparisons include the font
driver's XMS calls, retrace polling, display copies and overlay returns.
See the [coverage report](../../../docs/build.md#guest-block-coverage)
for the address list.

With the identified campaign, `--verify --coverage` starts a four-member
party on 39 more maps. The new routes include the four-map chain from
01C7h to 005Ah and two visits to 01E6h. The suite checks the initial
event against DOS and verifies 1,096 damage results. The isolated END.ASV
substitution counts as one special replay. The Pantheon save reaches
the ending normally. The special replay adds no unique blocks.

Fourteen of these routes use a second set of field and interior coordinates.
They include the exit from 0100h to 0001h and 389 damage comparisons.
The tests check the complete map sequence and the unchanged slot.

The fourteen starting positions add 190 gameplay blocks, 187 in MAIN
at CS 0746h. The party follows the same inputs at each location.
Changing the party or moving before the first encounter can alter the
subsequent fights.

When constructing more saves, skip the empty map records 001Fh through
0030h. The original MAIN table at DS:BF0Bh gives them zero width and
height. The coordinate calculation at 0746:CA85h divides by zero there.
These invalid slots do not change the block inventory.

### Field, party and merchant tests

The [encounter tests](../tests/encounters.py) use the Traditional Chinese
release with MAIN.EXE SHA-256 starting with `c900cd783c89ee5e` and DKGD.0
starting with `762d20e5ea0356a8`. Each case starts a fresh copy and loads
the first slot from the title screen. Map numbers below are decimal.

These 162 cases add 2,109 distinct gameplay blocks. The suite checks
132 frame hashes and 6,522 HP results, including 6,517 melee rolls
recomputed in DOS. The regular build repeats 20 cases. All 33 captured
frames and the first two save files in each sample match the coverage build.

- The search covered 490 map records, including both states of 101
  entry flags, in 591 launches. The suite keeps 30 entrances, including
  ten flag pairs. MAIN selects the script and evaluates the conditional
  branch in the DOS comparison. Map 284 has no entry script. The first
  script after the transition belongs to map 285.
- Field tests distinguish keypad movement from DOS E0 cursor codes,
  drag the party display and change battle settings. Four, five and
  eight active members exercise the scrolling threshold and the last
  row. Saving after scrolling must preserve the whole slot body.
- The recovery item and its cancel control start with the same damage
  sequence. The next attack sees 100 HP after treatment and 75 HP after
  cancellation. The test runs the DOS recovery arithmetic at 172C:2565.
  Each of the eight summon stones uses the unit table at DS:F540.
  Tests check the saved unit, stone and inventory as well as the call,
  cancel and recall screens in combat.
- From 201 candidate NPC locations, the suite keeps conversations,
  combat and both sides of merchant limits. On map 8, 90 G fails and
  100 G buys one medicine. Buying ten succeeds with 89 in stock and
  fails with 90. On map 650, asking to sell ten with nine in stock
  sells nine. The tests compare stock and cash with the original buy
  and sell routines starting at 172C:300D and 172C:3310.
- The 75-second replay from map 456 continues onto map 91 until
  unit 85h's timer rolls over. The travel cases walk toward the field
  boundaries, check the last tile and follow two routes through world
  map 256 to maps 12 and 345.

### Remaining gameplay gaps

The 2,176 gameplay gaps consist of 1,686 blocks in MAIN segment 0746,
390 in MAIN segment 172C, 67 in the font driver, 12 in the opening and
21 in the ending. Further progress with the prepared saves would require
reproducing transient combat, event and interface states for which the
map, party, equipment and input trials found no reliable route.

The largest continuous gap starts at 0746:4D94. The effect dispatcher
at 0746:488F reads live effect records. Its table selects this handler
for effects 92h–94h and 9Ch–9Eh. Assigning items with similar numbers
does not create those effects. The branch at 0746:1F7B depends on two
counter carries and a random roll during combat. The normal saves do
not preserve the intermediate field state needed to repeat those paths.

The restore path at 172C:3619 requires bit 7 in a bank record. Walking
the 160 DKIBANK entries with MAIN's record stride found that bit clear
in all 897 records on disk. Runtime modifications remain possible.
These blocks stay in the inventory. The tests do not establish full
campaign continuity, every possible battle or support for other
releases and platforms.
