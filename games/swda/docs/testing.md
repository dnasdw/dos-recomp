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

The separate [MEO comparison](../tests/reference.py) checks all 320 × 200 pixels before the first palette rotation. The 82 frame hashes cover six [opening frames](../tests/smoke.py) and 76 [other frames](../tests/frames.py), including 14 main-story and 16 ending frames. They are reviewed native captures, separate from the DOS comparison.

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

The four cases add 21 gameplay blocks across RPG and combat. Nine of
these previously needed special entries. Other encounters and item
effects remain open.

Of the 35 Windows x64 replays, 24 use the original chapter scripts and
reach 5,540 of 9,438 eligible blocks (58.70%). The other 11 install short
CHNA scripts to stage saves, test prices or trigger fights. They add 112
blocks beyond gameplay. Independent
[path comparisons](../../../docs/build.md#guest-block-coverage) cover all
9,438 blocks in 4,415 paths (100% combined). The launcher has 28 unreachable
blocks. The fixed arena satisfies its allocation and the host reports no
XMS manager, leaving the launcher's cache disabled.
