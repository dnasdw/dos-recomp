# ED3 desktop port

## Starting a game

The publisher logo runs for about 14 seconds. Use the arrow keys and Enter in the menu. With an empty `SAVE` directory the menu selects New Game. With a valid resume record it selects Continue. The introduction runs for about seven minutes before the village scene.

Press Enter to advance dialogue, use the arrow keys to walk and press Esc for the field menu. Select Other and then Save. The game writes the current resume record to `SAVE/ED3_S00@.DAT` and a numbered copy to a file such as `SAVE/ED3_S000.DAT`. Copy the original `SAVE` directory to a separate play directory to bring over an existing game.

## Supported revision

Use the Traditional Chinese CD installation with `PLAY.BAT`, `TITLE.EXE`, `NONE.COM`, `CDDRV.COM`, the 534-byte `ED3.EXE`, and the AFLB archives. The [generator](../generate.py) checks SHA-256 digests before interpreting addresses. The tested `GAME.INI` selects Sound Blaster at 220h, IRQ 7, DMA 1 and CD drive D.

The original startup sequence loads the title program followed by the timer and CD drivers. The initial 320×200 indexed image is doubled to fill the 640×400 game window. The menu switches to planar VGA and uses two pages. The timer programs the PIT with a divisor of 512. The host polls four times per millisecond to service it.

The launcher copies itself from segment 0400h to 7400h and reads the resident program from member 0 of `ED3_DT10.DAT`. Its INT 65h loader copies the menu or game into segment 11F0h and the opening or ending into 12F0h. Both the menu and the ending use service 81h, so the host checks the destination segment first.

The generator translates the two programs that share 11F0h separately. Script opcode 50h calls far routines from the current map or battle. Members 0 and 71 of `ED3_DT00.DAT` query the disc track count. Member 129 of `ED3_DT08.DAT` animates the hilltop, loads two graphics resources and launches the ending. The generator supplies each code region to pcrecomp's `discover_parts`, which checks image bounds and rejects duplicate instruction addresses. ED3 supplies the archive layout, relocated segments and callback addresses, including the return addresses pushed by the field and battle menus.

The map scripts share a segment at 27ADh. Some use the same IP for different instructions. Modules 6, 8 and 9 dispatch these callbacks by chapter, taken from the high nibble of the current map ID at SS:000Eh. The game loads the map bytes through INT 65h.

Battle scripts 8093h and 8094h and the auxiliary event script 810Ah share a second buffer at 296Dh. On entry to map 8002h, opcode 5Fh loads the last member of `ED3_DT08.DAT`. Its opcode 50h calls 296D:001Ah, which sets SS:0231h and SS:0232h to A8h and CAh before returning to the script. The generator includes this callback in `AUX_ROUTINES`. The road replay tests the load and return, and the CPU test compares the two writes with the DOS routine.

Two details matter when extending the generator. In `TITLE.EXE`, the call at 028Eh terminates through DOS. The following word at 0291h holds a segment value that the startup routine writes at 0003h. Keep the exit calls in the generator's `noreturn_calls` list so discovery stops before this data. In the map segment, a write to CS:148Eh in chapter 0 targets data. Chapter 2 has an `IMUL` instruction at the same address. Keep each script member in its own discovery region so pcrecomp can associate code writes with the image that makes them.

## CD layout

Keep `ED3.cue`, `Track01.iso` and `Track02.ogg` through `Track67.ogg` together under `CD/`. The sheet labels the Vorbis files as MP3. Leave those lines intact. The player opens the files with stb_vorbis and checks for stereo audio at 44,100 Hz.

The ISO has 35 sectors. A two-second pregap puts track 2 at sector 185 and track 3 at sector 2410. Each CD sector contains 588 stereo sample frames. The absolute minute, second and frame addresses in the table of contents include a separate 150-sector lead-in. The last track ends at logical sector 329267. The driver requests playback in logical sectors, checks the head position and decides when to repeat a track. An idle field screen can leave a pause until the game polls the driver again.

## Verification

`--test` checks the title, menu and first opening sequence on a fresh copy without existing saves. `--verify` also performs these checks.

- Run [short paths](../tests/paths.py) through every compiled basic block and the original DOS bytes. Check the per-module block counts and require a matching path for every entry.
- Run [selected DOS routines](../tests/machine.py) in Unicorn and the compiled dispatcher with identical input registers, stack frames and synthetic RAM. Compare registers, architecturally defined flags and a CRC of the data, extra and stack memory regions.
- Compare all track addresses against Ogg granule positions and the compiled driver's lead-out calculation against the original DOS code in Unicorn.
- Remove and then empty `TANDON.TTN` in the replay copy. Check that both errors lead to the normal menu frame and music. Restore the movie before testing the opening.
- Decode the first two seconds of each audio track, check for nonzero samples, query the position, stop, seek and cross a track boundary.
- Play the full opening, advance the prologue and save in the village. Decode the new save with the original DOS routine and check its signature and checksum.
- Restart, continue, walk and exercise the driver's track repeat path.
- Build ten numbered records with the original checksum and encoding routines. Decode them again, load each through Continue and compare the CD track sequence and ordered frame hashes with the recorded native runs.
- Sample six scenes with seed `0xED3`. Inspect equipment, close the menus, walk into an encounter, change orders, retreat, lose and win. Check the reward of 14 Goa and the return to the road.
- Exercise the map script dispatchers on the chapter 1 map, the chapter 2 card game rules and the chapter 7 hilltop.
- Defeat the queen with a strengthened party and follow the rooftop scene, castle, carriage ride and homecoming all the way to the credits in a single replay.
- Replay the homecoming, festival and hilltop dialogue from a separate record. Follow the transfer to the ending program, check tracks 61–63, the credits and the final copyright screen, and require a normal DOS exit.
- Return to the village save, open Other > Load and load the last numbered slot.
- Generate a separate set of ten [additional records](../tests/extended.py) in `extra/SAVE`. Run each via Continue and check the ordered frames and CD track changes. Keep the first set of numbered slots intact.
- Use ten temporary Continue records to mix spells, vary HP and VP, and retreat from battle 2087h after an enemy encounters a route cycle. Five cases keep the same injured party on map 2001h. Two of them hold spell IDs 20–23 fixed and switch all four strategy rows between orders 1 and 2. An additional Continue replay follows the formation setup into the battle order grid. It checks four menu frames and the CD track sequence. Check the route limit separately with a 127-step path and a cycle.

The DOS route walker stores four steps per byte in a 32-byte buffer. Its cursor starts at 127 and counts down. In the test on map 2011h, the original code follows two cells in a loop, wraps the cursor and eventually overwrites the animation count at DS:7334h. The ED3 generator guards the loop at 11F0:33B6h. A route ending at step 127 remains valid. If another step follows, the actor discards that route and can try again on the next update.

The machine tests cover decimal and hexadecimal conversion, signed palette arithmetic, carry rotations, string operations in both directions, saved interrupt flags, overlapping map routines and the final battle callback. The `LES DI,SS:[DI]` cases at 0400h:0A00h force the source pointer across offset FFFFh. They check the flat memory model used by the DOS runtime and Unicorn. The replays have not established that normal play supplies those offsets.

### Reading the block results

On Windows x64, the [game table](../../../README.md#description) reports gameplay coverage from the 41 standard replays in `--verify --coverage`. The [extended survey](uncovered.md) used additional replay inputs and lists the 1,828 blocks it missed.

| Test scope | Blocks reached | Coverage |
| --- | ---: | ---: |
| Gameplay (41 standard replays) | 8,366 of 11,128 | 75.18% |
| Extended replay survey | 9,300 of 11,128 | 83.57% |
| All tests (including 8,748 DOS comparison paths) | 11,128 of 11,128 | 100% |

In the fresh replay directory, `blocks.tsv` gives each module and `CS:IP`, its visit count and the first matching path ID. Look up that ID in `paths.tsv` for the starting state and the ordered list of blocks. Only paths with 2–12 distinct blocks count. Each step uses the previous step's destination. A repeated address, an unknown destination or a change to the next block's instruction bytes ends the path.

The [test library](../tests/paths.c) links the same compiled images as the game. The tests start both CPUs with matching registers and memory. The four starting states use zeroed data, patterned data, prepared stack frames and callbacks, or a script call through opcode 50h. After each block the tests compare registers, a conservative mask of defined flags, all guest RAM and the sequence of interrupt and port requests. The test supplies fixed input values and records interrupts without running device or DOS services. The separate replays exercise the host and game together.

The [coverage report](../../../docs/build.md#guest-block-coverage) includes both TSV files and counts DOS comparisons only in the all-tests column. A synthetic entry can exercise a routine even if the normal game never calls it.

## Playing the checkpoints

Open `Ed3Native.exe` in the fresh replay directory printed by `--verify`. Choose Continue, press Esc in the village and select Other > Load (其他 → 載入進度). The first page contains these ten records, counted from the top.

| Row | Location or action |
| --- | --- |
| 1–6 | Ship, forest, castle, checkpoint, coast and capital courtyard |
| 7 | Level 1 on the chapter 2 road. Walk down to test defeat |
| 8 | Same road at level 50. Walk down and press Esc in battle to change orders or retreat |
| 9 | Four level 50 characters on the tower roof. Let the battle run and press Enter during dialogue |
| 10 | Homecoming. Advance dialogue with Enter to reach the ending |

The [checkpoint tests](../tests/checkpoints.py) retain the village record in `ED3_S00@.DAT` for Continue. They change its map and entry state to create the numbered records. These records exercise individual scenes with synthetic party stats and incomplete story flags and inventory. The full campaign from New Game remains untested. Keep the records separate from personal saves. Each subdirectory of `checks/` contains the replay inputs, trace and raw frames for one case.

### Additional checkpoints

Use the `extra/SAVE` directory as `SAVE` in another isolated play copy. Choose Continue, open Other > Load in the village and select a row.

| Row | Scene and action |
| --- | --- |
| 1 | Chapter 8 road. Enter the map to run the auxiliary script. |
| 2 | Blackjack with 50 chips. Press Enter to start and choose whether to take another card. |
| 3 | Chapter 4 armour shop. Walk up and press Enter to buy bronze armour. Check the purchase in Items. |
| 4 | Chapter 6 ruins. Press Enter and move down to investigate the remains. |
| 5 | Chapter 8 castle. Walk up to trigger the event. |
| 6 | Chapter 7 encounter. Walk up to fight with four different orders. |
| 7 | Chapter 2 road. Walk down and win to level up. |
| 8 | Same road with a spellcasting party. Walk down to enter combat. |
| 9 | Open Battle Settings > Formation and move a party member. |
| 10 | Observatory. Advance the dialogue to fight battle 8093h. The replay covers defeat and the return to the tower. |

When editing these records, inventory item IDs start at offset 0280h and their counts start at 02A8h. The equipped-item flag in the weapon and armour slots does not belong in the inventory IDs.

The replays check the software mixer without an audio device. Non-Windows builds remain untested. The reader supports this separate-file CUE layout. Raw BIN tracks, actual MP3 files and shared-file indexes are outside its scope.
