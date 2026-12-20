# Super 2 SP desktop port

## Original files and controls

`PLAY.BAT` starts `SUPERSP.EXE` without arguments. The supported version identifies itself as The SuperSp Game V1.3, U&J Technology, 1997. [Generation](../generate.py) checks the SHA-256 digests of the executable and both ISO data tracks. Keep the original file names, including the spaces in some Ogg names. Each CUE sheet refers to its own track list.

Use the mouse to choose actions and right-click to cancel. F11 or Alt+Enter switches fullscreen. `--scale 2` requests a window at twice the original resolution. Resources are relative to the executable. The game writes `SUPERSP.CFG` and `SAVE/UJnn.SAV`. To continue a campaign, copy the original saves into the separate play folder before launching. Test runs never use the original directory for writes.

## Translation and desktop services

The DOS/4GW LE object starts at linear address `00400000`, with entry `00481494` and initial stack `005162D0`. The generated C dispatches 239,000 instructions in 54,688 discovered blocks. An unknown EIP stops with the address and caller. The desktop program uses no instruction interpreter.

LE fixups, relocated pointer stores, interrupt vectors, Watcom frames, two validated INT/RET tables and compiler tails supply the roots. Through `00477B96` (exclusive), the generator checks gaps for padding and inline switch data. Two tables have prefixes at `0044704F` and `0045BF53`. The library code uses reachable control flow and explicit callback roots. At `004D03B9` a CALL pushes the address of a powers-of-ten table. The callee pops that address, so decoding a normal continuation would interpret constants as instructions.

The shared pcrecomp code handles the frame search, table audit, non-returning CALL sites, DS overrides on indirect branches, AAM, SMSW and x87 TOP in FNSTSW. The port supplies all image-specific addresses, tables and hashes. The host and page dispatcher stay in DOS Ports.

The host uses the VBE 2.0 linear framebuffer. At `00480CB0` it clears the request for UVBELib to install a TSR and uses the BIOS. It delivers timer and mouse callbacks and preserves interrupt frames. The disc check at `00442DDD` selects the corresponding data image and audio track map. Open streams keep their backing images until shutdown. The title plays track 17, the first battle uses track 16, and the disc-two town case plays track 19. The Miles adapter mixes up to four game-supplied PCM voices and plays XMIDI through the shared sequencer. The original program still manages sample data, sequences, game logic and drawing.

The DOS32 runtime logs unsupported probes for the DBCS lead-byte table (INT 21h/63h), Windows and VxD presence (INT 2Fh/160Ah and 1684h) and VBE DAC width (INT 10h/4F08h). The tested version continues through these probes. The tests check rendered Traditional Chinese frames and palette output in the port. They do not validate these optional services on real hardware.

## Automatic disc changes

The [disc-change checks](../../../docs/adding-a-game.md#automatic-disc-changes) keep the original disc-ID validation. If the game rejects an image at `00442E1E`, the host reports the error before the retry dialogue. The coverage run fails if any normal replay reaches that branch.

The `disc2` replay loads a stage 72 town on disc two and stops sending input at slot selection. The town appears by tick 1,250 and plays track 19. The later click in `disc2-inn` enters the inn. To test the reverse direction, `disc-back` marks a game-written stage 72 battle save for disc two at offset `027A`, then loads slot 52 from the system menu. The first-disc battle resumes on track 16 without further input. Both cases check the actual mount and the captured frames.

In a separate test copy, pointing the second CUE at the first ISO caused the town load to exit with status 1 and report `SUPERSP disc 2 failed validation`.

## Coverage

### Longer Windows x64 replays

Both cases load the rotating save through the normal menu, then repeat automatic orders at intervals of 4,400 retraces. On stage 2 the last autosave reaches turn 96. The stage 72 route returns to the title after a turn-nine save. Continuing stages 9 and 129 over the same interval added no new blocks.

The 119 normal replays reached **22,144 of 54,688 eligible blocks (40.49%)**, up 38 from 22,106. There were no special entries. The DOS comparisons covered all 54,688 eligible blocks. The union was 100%. No blocks were excluded.

Save-based verification is **Complete**. Both builds passed the [long replay survey](../../../docs/build.md#long-replay-survey) checks.

### Windows x64 follow-up

The game writes UJ52 during staging. The follow-up runs copy it to UJ51 and load through the menu, then issue automatic orders at 4,400-retrace intervals. Four frames and the active audio track distinguish desert combat from the late campaign dialogue. The two replays add 163 blocks. Longer runs from stages 25, 61, 78, 129 and 131 added no unique hits.

The 117 normal replays reached **22,106 of 54,688 eligible blocks (40.42%)**. There were no special entries. The suite compared all 54,688 eligible blocks using individual x86 reference fixtures. The union was 100%. No blocks were excluded.

Save-based verification is **Complete** for this revision. The [verification runs](../../../docs/build.md#startup-and-save-survey) used fresh copies with and without counters.

### Previous results

Run on Windows x64 with the original version 1.3 configuration and the matching `SAVE/UJ51.SAV`, `UJ52.SAV` and `UJ53.SAV`. The [suite](../tests/verify.py) validates their digests before creating test copies.

```powershell
$game = Read-Host "Original SUPER2SP directory"
uv run --locked build.py super2sp --game "$game" --verify --coverage
uv run --locked build.py super2sp --game "$game" --verify
```

Each coverage run records `summary.csv`, `uncovered.md`, the ordered block inventory, per-run bitmaps and `probes.tsv` under `.work/super2sp/coverage-*/`. All addresses in this report are linear EIPs in the single `super2sp` module.

| Windows x64 batch | Menu replays | Gameplay | Gameplay share | Special | DOS comparisons | Excluded | Union |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Opening dialogue and first battle | 1 | 8,135 | 14.88% | 0 | 54,688 | 0 | 54,688 / 54,688 |
| Combat, town, deployment and later chapters | 89 | 20,418 | 37.34% | 0 | 54,688 | 0 | 54,688 / 54,688 |
| Both protagonists, versus, settings and credits | 107 | 21,781 | 39.83% | 0 | 54,688 | 0 | 54,688 / 54,688 |
| Manual melee, movement confirmation and battle music | 113 | 21,928 | 40.10% | 0 | 54,688 | 0 | 54,688 / 54,688 |
| Disc-two town load and return to a disc-one battle | 115 | 21,943 | 40.12% | 0 | 54,688 | 0 | 54,688 / 54,688 |

[Campaign cases](../tests/campaign.py) start at the normal title. They use mouse and keyboard input and load through the game's menus. Each process has its own writable configuration and saves. Independent directories can hard-link immutable resources from the staging copy. The manual save case writes slot 1 and starts a new process to load it. Other cases reuse the game's own turn saves after a new game or deployment. The [frame list](../tests/frames.txt) stores the last CD track and the SHA-256 of each case's ordered BMP captures. The opening has two independent checks. The suite checks PCM output, MIDI activity, exit ticks and selected save records. The DOS program exits with status 32 after title confirmation and after the credits. These three cases require that result at the expected tick. All other replays require status zero.

The original battle save contains 14 allied records, including NPCs. Each side stores a count, 362 bytes per unit and a 353-byte inventory. Town fixtures retain four protagonists and both inventories, set the opposing count to zero and omit the battle event list. Other fixtures change individual fields for positions, health, proficiency, learned skills, supplies, gold and the destination stage. They preserve the save layout and use the game's own loader. No case replaces an event script, starts inside a function or injects CPU state.

- Battle checks include selecting, moving, waiting, melee, equipment, the roster, minimap, objectives, changing music, manual turn end and automatic combat. The long replay reaches turn nine and checks position, HP and experience in slot 52. A one-HP adjacent target dies and awards 15 experience. A second long replay starts with eight weakened enemies and checks the sixth turn.
- Skills include ice at 7 and 8 MP, out-of-range targeting, healing and multiple schools. Item cases vary health and inventory. Town cases exercise a 30-gold purchase with 29 and 30, a sale, armor and weapon shops, revival with 186 and 187 gold, class selection and the inn map.
- Deployment and event cases include stages 2, 9, 25, 61, 72, 78, 128, 129 and 131. The suite checks the choice prompt and one confirmed branch in stage 78, plays later battles from fresh autosaves, checks failure, and follows prepared final battles through the credits. Versus mode loads both armies from saves, changes maps and transfers control between sides.

[Compiled-block comparisons](../tests/paths.py) run separately. Each fixture compares a native dispatch with the relocated x86 instructions in Unicorn, checking the hit index, next EIP, integer registers, defined flags, writes and interrupt or I/O events. The comparison uses valid selector, stack, buffer and interrupt fixtures. The three banked spans starting at `004B7A7C`, `004B7C77` and `004B83BC` use SI = 1 with CX = 2. An initial unrelated pointer in SI wrapped the copy length and produced an inconsistent reference carry flag with the Unicorn memory-write hook enabled. Each block counts once in the union even when gameplay also reaches it. The comparison covers single blocks. Full sequences of DOS frames and audio are outside its scope.

## Remaining gameplay gaps

Save-based verification is **Complete** for the tested Windows x64 edition. The coverage and regular Release builds produced byte-identical results for all 358 frames, 343 save files and 114 configurations. The save and reload replays share a directory. Of the 32,745 blocks left outside gameplay, 18,215 are in the library ranges starting at `00477B98`. The combined union is 100% with no special entries or exclusions.

| Linear EIP range | Gameplay | Eligible | Remaining |
| --- | ---: | ---: | ---: |
| `00400000–0041FFFF` | 5,158 | 8,524 | 3,366 |
| `00420000–0043FFFF` | 5,273 | 8,630 | 3,357 |
| `00440000–0045FFFF` | 4,976 | 8,670 | 3,694 |
| `00460000–00477B97` | 3,384 | 7,497 | 4,113 |
| `00477B98–0048FFFF` | 1,558 | 4,428 | 2,870 |
| `00490000–004D0DA8` | 1,594 | 16,939 | 15,345 |

The largest library gaps include Miles driver services at `00486FE0`, INT stubs around `0048E7F8` and MGL drawing variants around `004B15AC`, `004B74C0` and `004BE86C`. Driver selection, video banking, alternate pixel formats and x87 runtime branches depend on the environment or operands. A different save cannot select the original hardware drivers on this host.

In game code, calls from `004625CA` and nearby sites lead to editor and diagnostic screens at `00463C92` and `00465420`. These also account for NPC and boss inspection code at `004275C4`. Other diagnostics reference map PCX and CHECK text exports. Event dispatch at `00439136` and `0043914F` selects handlers based on the stage script. The dispatch at `00448175` depends on the current attack and target. Remaining paths include uncommon scripted events, target combinations, animation variants, menu cancellations and failure handling. Keep these blocks eligible. Reaching every such branch would require specific live battle and script conditions, developer facilities, alternate devices or fault injection.

The tests sample both campaigns and local versus play. They do not cover every narrative choice, uninterrupted playthroughs of both routes, every matchup, physical CD drives, live audio quality or other operating systems and architectures. The DOS32 runtime currently requires x86-64 on Windows.
