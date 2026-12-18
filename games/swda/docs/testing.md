# SWDA regression tests

[Game README](../README.md) · [Loader and controls](port.md)

Run from the repository root after installing the [build prerequisites](../../../README.md#build).

```powershell
$env:UV_PROJECT_ENVIRONMENT = ".work/venv-windows"
$game = Read-Host "SWDA game directory"
uv run --locked build.py swda --game "$game" --verify
```

Use `--test` for the short opening replay. Both commands ignore the supplied installation's SAVE directory. All writes stay in isolated copies under `.work/swda/`.

## How the fixtures work

The [suite](../tests/verify.py) runs the unmodified opening through the courtyard dialogue. A separate replay starts a new game and redirects one event in its private CHNA2.EXE data table to three words followed by the script terminator. Command 37 transfers to map entry 8 at the pier. Command 6 redraws the scene. Keyboard events then select the book and save to slot one. RPG writes all four files, including the 1,665-byte party state and the 65,490-byte map archive.

Each subsequent scenario starts with a new resource copy and a copy of that slot. Script tests append short command streams to CHNA1.EXE data and redirect the relevant event pointers. The suite checks asset hashes before using revision-specific offsets. It leaves the compiled code unchanged. The scripted encounters and shop transfer are synthetic fixtures.

| Scenario | What must happen |
| --- | --- |
| Reload | A save to slot five reads back all four components. The only allowed difference from slot one is the random index word at 0590h, updated from the DOS clock. |
| Price 49 / 50 | The same script asks for 50 silver. At 49 the party stays at the pier with flag 15 set. At 50 it spends exactly 50, replaces the current event, sets flag 16 in the next word and reaches the shop. |
| Field menus | Select herbs or magic at the pier. Check the unavailable item message and the healing target selector. The original party file must remain unchanged. |
| Healing | In the same encounter, choose Healing on the first turn and select the first member. After FIG returns to RPG, SAVE.ZAQ contains 60 silver and party HP of 61 and 100. |
| Safe / encounter | Identical movement with the map encounter word off or on either stays in RPG or enters FIG and returns. Two more copies start the second member at 18 or 19 HP. The same walk and attacks leave 0 or 1 HP in SAVE.ZAQ, with 60 silver in both cases. |
| Resume | Command 48 exits RPG with a pending event. FIG writes the battle results. RPG reloads, dispatches the second actor once, changes maps and saves with the event cleared and 64 HP retained. |
| Cancel / exit | Cancel keeps RPG active. Exit restores vectors 08h, 09h and 61h in order before returning to the launcher's DOS termination call. |

## Story checkpoints

The [story tests](../tests/story.py) start in four separate locations. For each one, a preparation run redirects the opening in a private CHNA2.EXE. The game transfers to the target map, redraws and executes command 48. This writes the working save with a pending actor. The replay stops on entry to FIG, before any combat turn.

The test copies the resulting party and map into slot one of a fresh installation copy. It keeps the seed journal and builds the four name rows from the original CHAIN.DSK glyphs because the tested installation lacks NAME.DSK. The replay loads the slot through the title menu. All chapter files in this second copy are original. The suite compares the entire map archive against the initial slot with only the listed changes allowed.

| Replay | Map entry and event | Checks |
| --- | --- | --- |
| passage | CHNA7, 01A4h, 0098h | Ximen Bao opens the passage. Slot five retains flag 213 and five changed map bytes. |
| inn | CHNA13, 0204h, 00AEh | The meeting moves to Xuchang Inn. The party returns outside at entry 0234h with one changed map byte. Slot five has the new map, updated state and no pending actor. |
| chamber | CHNA15, 02C6h, 0064h | After the first scene, walking up and pressing Space triggers event 018Eh at the altar. Six map bytes change. The book menu refuses to save here and creates no slot-five files. |
| ending | CHNA16, 0370h, 0006h | The confrontation updates two map bytes and starts the final battle. FIG returns the party to RPG. The story runs through the epilogue, credits, travel scene, end card and coda. |

The ending fixture raises the two starting members' HP, attack, defense and speed so normal attack commands win the battle. The enemy and victory logic are unchanged. Before combat, actor one switches from event 0006h to 000Ah. The working save after victory retains the pending actor, clears the fight selector and records 9,749 HP for each member. The next three chapter reads cover events 000Ah, 00D0h and 00DAh. After the coda, RPG restores vectors 08h and 09h and returns 0008h. The launcher restores 61h and reaches its termination call.

These replays test selected events and their consequences. They skip travel and earlier prerequisites, and use the starting party and flags. They do not measure normal battle difficulty or prove that a full campaign reaches these checkpoints.

## DOS comparisons

The [native driver](../tests/rules.c) links the same generated objects as the desktop game. [Python](../tests/rules.py) runs the corresponding relocated DOS bytes under Unicorn with identical inputs. For each case it checks the stopping address, twelve register values, the first 32 KiB of the test data segment and the full 64 KiB code window. The code comparison includes operands modified during execution. The tests stop before unrelated file, graphics or sound calls. They do not compare all CPU flags or hardware timing.

| Inputs | DOS entry offsets | Coverage |
| ---: | --- | --- |
| 3 | SWDA 0434h | INT 61h indirect dispatch, disk branch and IRET |
| 7 | RPG 07A2h | Self-modifying clipping checks at the four edges, hidden tiles and blit arguments |
| 14 | RPG 5AB9h | Set and clear event flags across byte and word boundaries |
| 6 | RPG 5C35h, 5AE2h | Price threshold, healing cap and 16-bit overflow |
| 4 | RPG 2367h | Step counter, encounter count and random table gate |
| 2 | RPG 2461h, 4F29h | Nonlocal SS:SP restoration on combat and exit |
| 4 | RPG 59FCh | Original CHNA16 command streams for the final fight, both flag-31 jumps and the unaligned command 52 at the end of the coda |
| 5 | FIG 365Ah | REP MOVSB from 6000h:0002h and selector high bits |
| 4 | FIG 2CC6h | Random table indexing and wrap at 2000h |
| 6 | FIG 263Fh | Normal and doubled damage at one HP below, at and above lethal |

The separate [MEO comparison](../tests/reference.py) checks all 320 × 200 pixels before the first palette rotation. The 448 native frame hashes cover six [opening frames](../tests/smoke.py) and 442 [other frames](../tests/frames.py), including 14 main-story, 16 ending and 179 map and encounter frames.

## Evidence

Open `index.html` in the printed `.work/swda/verify-*/` directory. It links to the frames, per-case input events, execution traces, `rules.csv` and `passed.txt`. The latter records the native executable hash and results. For manual inspection, copy a scenario directory and run SwdaNative.exe there, then load slot one. For the story checkpoints, use the named replay directory, such as `ending/`, and leave `prepare-ending/` for inspecting the setup trace. Preserve the evidence directory if you need the original test outputs.

## Extended coverage

The menu replay checks loading ME01.RSK at the pier. Three additional
command 48 scripts select ORC table offsets 12, 14 and 30 (decimal).
Each fight must load the expected backdrop, hand control back to RPG
and persist actor two with the expected party HP. The last fight leaves
both members at zero HP. The selector is a byte offset into a word table,
so arbitrary consecutive numbers can produce invalid encounters.

At the pier, the same prepared encounter also exercises defence, a failed
escape, repair of the second party member and cancelling an unusable herb.
Each fight checks both final HP values, the reward and the return to RPG.

Four more saves repeat the defence order with different starting HP.
The first member survives at 23 HP and falls at 22. With the first member
at 22, the second survives at 17 and falls at 16. A party defeat leaves
50 silver instead of 60. Each replay checks the battle frame, the return
to RPG and the HP, experience and balance in SAVE.ZAQ.

### Walking and encounters

The [map replays](../tests/routes.py) follow the step counter and encounter
check at RPG:2367h. The Windows x64 survey tried four directions from
34 entries on 33 maps with an encounter flag. Two entries lead to E00Ah.
Across 322 successful trials, 38 replays from 16 entries reproduce all
340 additional blocks, 137 in RPG and 203 in FIG.

Four entries use the book menu. For the others a separate command 48
run writes the party and map before combat. The test clears the pending
actor at 0610h and checks the whole map against the pier save. At entry
212 the resulting party matches the menu save byte for byte. At 528 the
menu save has 1 at offset 0016h where the working save has 0. The replay
keeps the menu value. Only these preparation runs use modified scripts.
Each walk loads a fresh copy through the title menu with original resources.

Of the 38 walks, 25 enter FIG and return to RPG. The suite checks silver,
HP, maximum HP, experience, map entry and pending actor in the working
save. At entry 840, with defence 30 and maximum HP 500, the second
member's survival changes the result of the same attack and escape orders.

| Starting HP | Final HP |
| --- | --- |
| 266 / 266 | 0 / 0 |
| 267 / 266 | 0 / 0 |
| 266 / 267 | 78 / 1 |
| 267 / 267 | 79 / 1 |

With both health caps set to the starting value, 266 / 266 still loses
and 267 / 267 leaves both members at 1. After defeat the tests check all
four slot reads. Selecting slot one returns to the same map and RI066.
Slot two returns to the pier and RI057. The suite checks the defeat
record separately from the reloaded map. The new frame captures and all
25 working saves matched in the regular and coverage builds.

### Menus, equipment and items

The [menu replays](../tests/menus.py) exercise the opening selections,
name editor, status pages, journal, sound and speed controls. The supported
installation lacks NAME.DSK. The star opens the empty panel in this
revision. These checks do not verify glyphs from an installation with that file.

The [inventory suite](../tests/inventory.py) uses the pier save. It checks
25 equipment choices, 18 field items and a separate cancellation. Swaps
and removals use the signed modifiers in ITEM.EXE. For 16 single exchanges
and removals, a separate run of DOS RPG 0700:449F–44ED matched all 80
saved attribute words. Item 26 can write slot one itself. The test checks
all four writes and verifies that cancelling leaves the source unchanged.
Item 181 changes map and music. Its map check allows exactly four changed bytes.

Eight refinement replays and six item actions check monster cards, equipment,
discarding and the resulting bag in slot five. RPG 0700:3B9A tests bit
zero at 04F8h. The locked control keeps the pier value. Clearing that bit
enables refinement. Two copies of item 314 produce 458, while 314 and
315 stay in the bag. Cancelling the combination of 110 and 95 preserves
both items. The full party comparison ignores only the refreshed
random index at 0590h.

### Reading incomplete saves

In an isolated game with only slot one, confirming slot two in the field
book used to overwrite working files with stale data and eventually return
to unmapped 0700:3001. Running the original RPG instructions from 4D0Eh
with a simulated DOS open failure reached 4D41h with the file error set
at 6E6Ch. The loader continues without checking it. The same comparison
with a complete party file read 142 silver.

The [port](../src/port.h) now takes the book's cancel branch before the
transfer if any component is missing or short. Four replays start at
50 silver, select slot two, then save the result in slot five. An empty
slot, a missing NAME.DA2 and a MAPZ.ZA2 one byte short preserve 50 silver.
A complete slot loads 142. Each case compares all four components and
checks the original slot. This guard applies to the field book. It does
not validate the contents of full-length files.

### Chapter events and trading

The survey followed MAPZ actor records to 438 distinct chapter script
addresses. It tried the pending actor field at 0610h, then repeated all
20 battle-producing cases with more HP and longer input. The retained
[event tests](../tests/actors.py) cover 20 original scripts, six stronger
party variants and two extended fights. Five extra checkpoint runs stage
entries 216, 794, 802, 818 and 820. The staging run uses a script override
and counts as special. Each gameplay run starts from the title on a fresh
copy with the original chapter file. It checks the actor's script index,
loaded modules and frame. When a working or numbered save exists, the
test also checks party fields and the MAPZ changes. Some captures stop
during combat or dialogue.

At the pier, actor 56 offers a headcloth for 12 silver. With 11 the bag
and balance stay unchanged. Starting at 12 or 13 adds item 109 and leaves
0 or 1. Cancelling a second purchase leaves one headcloth and 38 of the
original 50 silver. Selling items 110 and 255 yields 23 and 15. The merchant at
entry 818 has a separate storage menu. The frame checks cover the last
free word and full capacity in both the 50-item bag and 120-item store.
The book refuses saves there, so storage checks stop at the menu.

### Battle commands

The [battle replays](../tests/commands.py) cover 35 item and spell
selections, seven equipped relic pairs, two pier actions and ten capture
attempts. Spell 40 leaves 0 or 1 MP from 80 or 81. With 79 the party
backs out and finishes with a normal attack. Every case checks the return
to RPG and the working party file.

FIG 0700:20BC uses the refinement unlock bit. The capture check at
0EE4h rejects a full bag before testing the target and party levels.
At map entry 260, levels 10, 11 and 12 straddle the first level check.
Against the same full-health target, level 22 fails and 23 and 24 add
monster 542 followed by item 48. At level 30 the same inputs succeed
with room and leave all 50 items intact when full. Entry 840 also checks
how the timing of the command changes the result for monster 538.

### Measured coverage

On Windows x64 with the [pinned DOS revision](port.md#supported-revision-and-loader),
249 normal replays reach **7,238 / 9,438** eligible blocks (**76.69%**).
The 34 special replays include 23 map preparations. Together they
reach 4,230 blocks, adding 20 beyond gameplay. Independent
[DOS comparisons](../../../docs/build.md#guest-block-coverage) cover all
9,438 blocks in 4,415 paths. The union is 9,438 / 9,438 (100%),
including 2,180 blocks seen only in the DOS comparisons.
The launcher has 28 excluded blocks. The fixed arena satisfies its
allocation and the host reports no XMS manager, leaving the cache disabled.

| Module | Gameplay | Special | DOS comparisons | Gameplay gaps |
| --- | ---: | ---: | ---: | ---: |
| Launcher | 64 | 45 | 85 | 21 |
| MEO | 254 | 251 | 640 | 386 |
| RPG | 3,860 | 1,869 | 4,656 | 796 |
| FIG | 3,060 | 2,065 | 4,057 | 997 |
| Total | 7,238 | 4,230 | 9,438 | 2,200 |

The regular build ran 281 replays together and the last two cancellation
cases separately. The coverage build ran all 283 together. All 283 input
files, 636 raw frames and 2,300 save components matched byte for byte.
The suite pins 448 frame hashes and captures the other frames at replay
endpoints.

Save-based verification is **Complete** for this revision. The remaining
2,200 blocks are still eligible. The following limits apply to normal play.

- The launcher and MEO run before the save picker. Examples include the
  launcher's hexadecimal output at 0200:03BA and MEO's self-modifying
  graphics routines at 0700:0F76–16FA. The opening input survey varied
  palette choices and timing without reaching those routines.
- RPG still has graphics paths such as the size mismatch at 0700:7AEE,
  plus chapter command 80 at 0700:6941 calling 6AB9. The scanned actor
  entries did not reproduce that command with their original scripts.
  Earlier chapter progression and all possible flag combinations remain
  untested.
- FIG selects 0700:0F8E for a combatant index above nine at 085Ah and
  281Dh for effect four at 2721h. The encounter walks, extended fights
  and command variants did not reproduce those live formations and
  effects. A level-70 experiment reached 055Dh but produced 42,062 HP
  on level-up. The test suite keeps that block eligible and omits the
  unverified party state.
- The RIX and DSP segments still have device and interrupt paths outside
  the normal save flow. The checks cover the Windows host's sound setup.
  Other platforms and a continuous playthrough remain untested.
