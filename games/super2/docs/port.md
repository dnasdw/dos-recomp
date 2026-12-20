# Super 2 desktop port

## Input and controls

`PLAY.BAT` starts `SUPER2.EXE` without arguments. The supported edition identifies itself as The Super2 Game V1.7, U&J Technology, 1997. Generation checks the executable and data track against SHA-256 digests in [generate.py](../generate.py). Keep `SUPER2.CFG`, the BIN, CEL and PAL resources, the DRV files and the 15-track disc together. The CUE names one ISO 9660 image and fourteen Ogg Vorbis tracks.

Use the original mouse and keyboard controls. Escape skips the introductions. Right-click opens the command menu in battle. F11 or Alt+Enter toggles fullscreen. For a fixed initial window size, use `--scale 2` for 1280 by 960.

The game reads resources relative to the executable. It can write its configuration, `SAVE/FILE.IND` and `SAVE/UJ01.SAV` through `UJ10.SAV`. To continue a campaign, copy the complete save directory into a fresh play directory before starting the port. Keep the original files as backups.

## Static translation

The LE image loads at `00400000` with EIP `004710C8` and ESP `004E2180`. Execution uses compiled pages. An unexpected target stops with its address and caller. The generator uses LE fixups, installed callbacks, Watcom frames, assembly entry points and two validated interrupt tables. MGL builds additional callback tables with relocated immediate stores. The generator selects targets in the library code range.

Through `004693C4` the generator checks gaps for padding, switch data and the byte-key table read at `00440D81`. It verifies switch destinations and retains compiler tails after unconditional jumps. The rest of the executable object uses reachable control flow and library callback roots. Block totals describe the discovered inventory.

The host supplies a VBE 2.0 linear framebuffer for 640 by 480 video. At `00472580` it clears UVBELib's request to ignore the BIOS so the game can use this framebuffer without installing the UniVBE TSR. The host also handles mouse and timer return frames, DOS file access, disc lookup and INT 66h audio services. The generated page dispatcher is shared with [Super](../../super/README.md). The interrupt tables, video adjustment and callback addresses belong to Super 2.

## Coverage

### Longer Windows x64 replays

Three starts vary whether the leader, the whole party or the enemy begins at one HP. In addition to the earlier turn-three tests, later commands run through 93,000 retraces. The slot index reaches turn nine in the party case and turn four in the other two. Two longer starts at the farm and in the north returned to title without adding hits.

The 159 normal replays reached **22,649 of 44,828 eligible blocks (50.52%)**, up 108 from 22,541. There were no special entries. The DOS comparisons covered all 44,828 eligible blocks. The union was 100%. No blocks were excluded.

Save-based verification is **Complete**. Both builds passed the [long replay survey](../../../docs/build.md#long-replay-survey) checks.

### Earlier results

On Windows x64, version 1.7 produced 44,828 basic blocks and 199,767 instructions. The 156 gameplay replays reached 22,541 blocks (50.28%), up 7,539 from the palace baseline. The DOS comparisons covered 44,828 blocks. The union reached 44,828 of 44,828 (100%). There were no special entries or exclusions.

| Linear EIP range (inclusive) | Gameplay | Eligible | Gameplay gaps |
| --- | ---: | ---: | ---: |
| 00400000–0041FFFF | 5,696 | 8,466 | 2,770 |
| 00420000–0043FFFF | 6,195 | 8,656 | 2,461 |
| 00440000–0045FFFF | 5,994 | 9,491 | 3,497 |
| 00460000–004693C3 | 1,785 | 2,683 | 898 |
| 004693C4–004775E7 | 1,470 | 3,128 | 1,658 |
| 004775E8–004A6194 | 1,401 | 12,404 | 11,003 |
| Total | 22,541 | 44,828 | 22,287 |

The report under `.work/super2/coverage-*/` contains the per-run bitmaps, `summary.csv` and `uncovered.md`. The single LE module uses linear addresses. The last two ranges include graphics and runtime library paths that depend on driver and hardware selection.

From the repository root, with `$game` set to the original directory, run

```powershell
uv run --locked build.py super2 --game "$game" --verify --coverage
uv run --locked build.py super2 --game "$game" --verify
```

The title smoke test starts with a blank index. The full suite also checks the SHA-256 digests of the supplied `FILE.IND`, `UJ09.SAV` and `UJ10.SAV`. See [verify.py](../tests/verify.py). These files are private inputs. Each replay group gets a fresh copy. The save round trip intentionally starts a second process on the copy that just wrote slot one.

### Verification history

Each row uses the same inventory of 44,828 blocks. Only the latest suite determines the current result. The 100-case trial included a shared tile and a cleared experience threshold in some prepared battles. The next pass corrected both, added sword and deployment inputs and generated fresh expectations. No discarded capture contributes to the published gameplay bitmap.

| Windows x64 batch | Replays | Gameplay hits | Gameplay |
| --- | ---: | ---: | ---: |
| Palace baseline | 18 | 15,002 | 33.47% |
| Town, branching campaign and magic trials | 100 | 21,439 | 47.83% |
| Revised combat saves, manual deployment and controls | 116 | 21,921 | 48.90% |
| Item effects, equipment and roster | 148 | 22,268 | 49.67% |
| Self-target HP boundary, stimulant effects and difficulty | 156 | 22,541 | 50.28% |

The regular build passed the same 156 cases in two batches. The second batch repeated the route choices and item 227 alongside the eight new cases.

### Gameplay

The initial slot-nine run reached 5,626 of 44,725 blocks. Discovery then picked up more callbacks and compiler tails. Thirteen replays reached 12,176 of 44,828 blocks after the final gap audit. Adding the two healing cases raised the count to 12,350.

- Start a campaign, select difficulty, enter the prologue, load the palace dialogue from slot nine and the first battle from slot ten. Check reviewed frames, MIDI events, CD tracks 2 and 3, and digital effects.
- Follow the menu at `00456C52` through the slot path at `00457217` and loader at `00457709`. Check the 11,755-byte save, all ten 50-byte index records and a cold reload. The game selects the index record at `0045726F`.
- Exercise the unit list, equipment, options, movement, targeting and skill selection. Around `00443547` and `00443E2D`, test the second unit with 4 and 5 ST. The first attempt reports insufficient ST. The second reaches the range check.
- Unit records start at file offset `BEh` with stride `127h`. The first name starts at `CEh`. Change only the current stat in a copy of slot ten. The second unit's ST starts at `2FAh`. The leader's HP starts at `1CFh`. Use a healing herb at 1 and 80 HP, save through the menu and read back 80 HP in both cases.
- End a turn and use automatic combat through the third turn. Run the same inputs with the leader, the entire party or the opponents at 1 HP. The replays check attacks, spell effects, combat panels and the return to command selection. Follow turn processing near `0042175B` to the automatic saves at `00457370` and `0045742E`. The third-turn index points to a 12,050-byte slot with an extra unit. The leader has 22 HP in the first two cases and 80 HP in the last.

### Prepared saves and extended play

[The campaign tests](../tests/campaign.py) build saves in the replay directory. The [manifest](../tests/campaign.txt) gives the first CD track, quit tick, capture ticks and SHA-256 of the concatenated BMPs in capture order. Each case starts at the title. The game reads the selected slot through its own menu. The prologue starts a new campaign. Cases that depend on a previous game process wait for its checks to pass. They copy its save and index or read specific unit fields from its slot-one save. Only immutable assets are shared. No game or script bytes are stored in the repository.

The loader at `00457709` reads a 60-byte event area, a 25-byte settings area and a 29-byte state area. In the supplied revision, file offsets 89, 93, 97, 101, 109 and 113 hold the town flag, current stage, turn, next stage, previous stage and difficulty. The roster reader at `0040A90F` handles a count, 295 bytes per unit and a 313-byte trailer for each team. The first count is at offset 186. The second is at `503 + 295 × first_count`. Battle saves also have a counted event list read at `00432C0D`. Town saves retain the two player characters, both trailers and an empty opposing team. The inn writes the resulting 1,410-byte layout back to disk. No checksum adjustment was required.

| Input or condition | Observable result |
| --- | --- |
| 59 or 60 gold for cloth, 53 or 54 for revival | Insufficient funds versus a zero balance or the revival animation |
| Level 9, level 10 one point short, and level 10 at the threshold | The check at `004211B7` compares unit offsets 256 and 254, then level at 162. The two successful promotions save class 88 or 93 at level 1. |
| Shop, temple, tavern, inn and deployment | Buy and sell, donate, talk, inspect equipment, preview the map, cancel placement or confirm it. The second unit remains at (15, 17) in the solo save and moves to (11, 55) after manual deployment. |
| Stage 2 and stages 36, 69, 71, 78 and 99 | Use the original `SUPER2.BIN` scripts. Check branching dialogue, battle objectives, retreats, losses, victory sequences and ending exits. The two choices at stage 69 write seven opponents or one. The ending cases check clean exits at ticks 8,216 and 14,106. |
| Automatic saves from the deployment cases | Check stage, opposing count and event-list length. Restart with the original or a near-outcome copy. Victory fixtures mark opponents down. Combat fixtures start with living opponents at 1 HP. |
| Six sword techniques and 34 spell selections across nine schools | Check targeting, rejection, confirmation, damage, status and summoning frames. The caster comes from the inn save. The spell setup preserves the experience threshold at unit offset 254. The displaced palace guard moves off the leader's target tile. |
| Items, roster and map controls | Read back slot one after use, check depletion and changes to stats or flags. Test failed targets, roster paging and enemy details, map edges, diagonal keys, F2, F3 and F5 through F7. |
| Stimulant and difficulty | Reuse the effect bit and duration from item 227 for the leader, allied team or enemy team. Automatic combat then takes the branch at `0044CE01` through `00404437` into `00404681`. Also compare difficulty 1 with 3. |

**Self-targeting item 226.** With 1, 19, 20 and 21 HP, the same inputs produce a saved signed HP of −19, a saved −1, mission failure, and a saved 1 respectively. The DOS subtraction at `00442496` and the zero test at `00440DB7` reproduce the boundary with a 20-point hit. Only exactly zero takes the defeat path here. The extra instruction check is separate from gameplay.

The long prologue reaches the palace battle from a new game. The north road replay follows repeated turns through defeat and back to the title. Exploratory runs continued to tick 85,500 on several maps. After a terminal screen or a waiting menu, repeating the same commands stopped advancing the scenario. The suite retains the shorter sequences with distinct outcomes. Exploratory bitmaps do not contribute to the reported totals.

### DOS comparisons

[paths.py](../tests/paths.py) compares the same compiled pages used for play with the relocated x86 instructions in Unicorn. Each block has a valid input state. Alternatives provide selectors, denominators, pointers or interrupt frames if the reference faults. A comparison mismatch fails immediately. The test checks the actual block number, general registers, next EIP, masked flags, interrupt and port events, and memory written by the reference. It restores the dirty ranges and checks both memory images at the end.

The reference models software INT 6 explicitly because Unicorn reports it as an invalid instruction. Device requests use deterministic stubs. The checks do not establish every branch outcome, exact x87 exception state, non-flat selectors, paging behavior or hardware timing. See `probes.tsv` for the chosen fixture, instruction count and next EIP per block.

### Limits

The DOS32 startup log reports unhandled INT 21h/AH=63h, INT 2Fh/AX=160Ah and VBE 4F08h requests. The tested release continues through these probes to the title and battles. DBCS table lookup, Windows detection and selectable DAC width are unverified.

Save-based verification is **Complete** for the supported single-player launch. The supplied saves both start in the first palace. Constructed town and battle saves cover selected later events and endings. They do not establish an uninterrupted playthrough of every route.

| Remaining area | What limits further save-based checks |
| --- | --- |
| Developer functions | The flag checked at `00457F97` gates the PCX dump at `0043B59B`, stat editing at `00459C78`, and developer menus including `0045ADD0` and `0045A5FE`. The normal launcher leaves it off. |
| Alternate mode | The dispatch at `00459792` selects `004585DD` for two-player mode. `VS.BAT` and its separate setup and save paths, including `00452085` and `0040ACD0`, are outside the tested `PLAY.BAT` launch. |
| Combat, equipment and events | Roster and inventory calls through `00414834`, item effects at `004134B9`, targeting at `0042F5AF` and combat at `00443333` still have untested combinations. They depend on compatible classes, equipment, status, live targets, map geometry or event history. The prepared cases vary these inputs independently. Reaching every combination would require correlated campaign state or transient selections that the two source saves do not preserve. |
| Graphics and runtime | 12,661 of the 22,287 gameplay gaps fall in the last two address ranges. These include alternate display drivers, device probing, callbacks and failure paths. Menu-loaded saves do not change the host's VBE and audio devices or the DOS extender environment. |

All uncertain blocks remain in the denominator. Other host platforms, DOS setup utilities and other audio configurations remain untested. The suite samples optional events and endings.
