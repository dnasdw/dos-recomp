# Xi Xiao Chun Qiu

## Original installation

Launch PLAY.EXE directly. The supported 95,575-byte MZ has SHA-256
`5511ae31258c2ae54bc91205155b3529a697ac22f9e3baa691d073c292ee055f`.
The PKLITE stub relocates the Borland image to 0500:0000 with SS:SP 3D1C:0080.
The loader runs only during generation and reference checks.

The expected installation has a flat directory layout. The startup attempt to
change into DATA fails as it does in this edition of the game. Only the five
`WDATA-[A-E].DAT` slots are writable. The input directory passed to the builder
is read in place. Keep the original SUN files in the playable copy because
Borland's spawn routine checks each filename before DOS EXEC.

## Controls

- Let the introduction play or press Esc once per sequence. Use the mouse on
  the title screen and board. The supplied edition displays a numeric panel
  before the first game. Confirm with the small button on the left.
- Select a dynasty, choose a ruler and confirm. The top left command starts the
  movement reels. Click again to stop them and choose a road with the arrows.
- Open the disk icon at the bottom right of the command panel. The fourth and
  fifth rows save and load. Choose a slot and click the confirmation mark beside
  it. The last row returns to the title screen.
- A repeated Esc during the intro can remain in the guest keyboard state.
  PLAY checks for 011Bh at 0DA1:6468 as soon as the slot menu opens. If it
  closes immediately, press Space on the title screen before starting play.

## Native integration

| Module | Input | Role |
| --- | --- | --- |
| 0 | PLAY.EXE | Board, city management, cards, battle and save logic |
| 1–3 | UNALIS.SUN, PSLOGO.SUN, WSTART.SUN | Logos and opening story |
| 4 | ABOUT.SUN | Ruler biographies and credits |
| 5 | ACTCEL.SUN | READY.CEL and the common END.CEL sequence |
| 6 | OVERCEL.SUN | Ruler-specific ending |

[The generator](../generate.py) checks all seven SHA-256 digests. PKLITE's
relocation groups provide 2,815 sites. The LZEXE 0.91 stubs restore each
child's stack and transfer to 6000:0000. The host passes the DOS command tail,
dispatches parent callbacks below the child base and restores PLAY on exit.
No runtime instruction interpreter is required.

The game asks for 34 EMS pages at startup. The sequencer programs PIT divisor
291, so the host polls at 200 microsecond intervals. PLAY and PSLOGO use DSP
command F2h to identify IRQ7. The opt-in host response raises the normal IRQ
without a DMA transfer. CT-VOICE then uses the E2h identification transfers
and the original playback interrupts. The game draws its own pointer during
play and restricts its upper left corner to 304 × 184.

## Verification

Run both commands from the repository root on a fresh copy of the supported
installation. The tests require the original Qin opening in slot A.
Its SHA-256 is `5c0303a17a15fa4d2256794d2bee8009b8df063f693ab0a08da92d6b721e8021`.
The smoke test reads A and recreates E only inside the replay directory.

```powershell
.\build.cmd xxwar --game "D:\DOS\XXWAR" --verify --coverage
.\build.cmd xxwar --game "D:\DOS\XXWAR" --verify
```

The [smoke test](../tests/smoke.py) plays through the title, loads the first
slot, saves into a missing fifth slot, exits, compares all 10,320 bytes and
restarts to roll on the same board. The [extended suite](../tests/verify.py)
also starts a Tang campaign and overwrites an existing fifth slot. It checks
the 11,080-byte result and opens that save in a fresh process.

The writer at 0DA1:5F65–6019 emits a 38-byte header, 14 ruler records of 80
bytes, 143 officer records of 54 bytes and 36, 55 or 67 city records of 40
bytes each. There is no checksum trailer. [Prepared saves](../tests/scenarios.py)
use that layout to vary the month, ruler control, officer roster, garrison,
card inventory and ownership. Each run begins at the title with the normal
menu load. All files in a worker's folder belong to its private copy.

The ending fixtures begin after territorial consolidation on the Qin map.
PLAY performs the ownership check at 0DA1:1EF8 on the next turn. The suite
checks all personal sequences from END00.CEL through END13.CEL, the common END.CEL
and the return to the title. It does not reproduce a complete conquest from
a new game.

The [DOS checker fixtures](../tests/path_cases.py) supply the startup data
segment, screen buffers, callback pointers, valid divisors and floating-point
operands. For a software floating-point interrupt the saved FLAGS word can
contain undefined bits from the preceding arithmetic instruction. The checker
compares its defined bits and the remaining interrupt frame, registers, memory,
I/O and transfers. The only exclusions are the eight hardware probe blocks
in each of PLAY, UNALIS, PSLOGO and ABOUT. INT 11h advertises no hardware
coprocessor, and the generated code traps if these instructions are reached.

## Coverage

### Longer Windows x64 replays

With the 2,000-soldier border setup, both officers deploy before the follow-up commands. Three checkpoints through 205 seconds check the battle and the map after the result. Two alternative officer pairs repeated the same additional path or reached only existing blocks.

The 102 normal replays reached **12,961 of 26,284 eligible blocks (49.31%)**, up 1 from 12,960. There were no special entries. The DOS comparisons covered all 26,284 eligible blocks. The union was 100%. Exclusions remained at 32.

Save-based verification is **Complete**. Both builds passed the [long replay survey](../../../docs/build.md#long-replay-survey) checks.

### Windows x64 follow-up

The twelve additional Qin-map saves vary the opening ruler, transfer consolidated cities and generals and preserve the seat order when swapping an existing participant. Seven routes use the manual rest command and five use delegated turns. Each checks the selected ENDnn.CEL, two personal frames, the common ending and return to the title. Repeated strategic play through 332 seconds added no distinct hits. The new films use the same player, so their visual coverage is more informative than the change in block count.

The 101 normal replays reached **12,960 of 26,284 eligible blocks (49.31%)**. There were no special entries. The suite compared all 26,284 eligible blocks using 11,564 DOS paths. The union was 100%. The inventory excludes 32 hardware-only blocks.

Save-based verification is **Complete** for this revision. The [verification runs](../../../docs/build.md#startup-and-save-survey) used fresh copies with and without counters.

### Previous results

Save-based verification is **Complete** on Windows x64.

The first Windows x64 pass covered 6,418 of 26,284 eligible blocks (24.42%) with
normal launches and menu loads. The DOS reference tests compared all 26,284.
The second pass reached 11,527 (43.86%) over 56 launches, including the credits,
three maps, orders, cards, battles, and the two ending programs. All 26,284
passed the DOS comparisons again.
The third pass reached 12,866 (48.95%) over 82 launches. It added the complete
intro, Tang save and reload, combat cards, rear ranks, calendar changes and
the second ruler ending.

The final pass added different routes through neutral and defended cities,
an empty inventory and later battle results. Windows x64, DOS Ports base
`aab2e23dacad1e955a00335ba02755ae9b2e5252` and pcrecomp
`49c23867de677a25996ab5f921de4f1bc70ea10e` produced the following results.

| Module | Gameplay | DOS comparisons | Eligible |
| --- | ---: | ---: | ---: |
| PLAY | 7,819 | 13,869 | 13,869 |
| UNALIS | 868 | 2,703 | 2,703 |
| PSLOGO | 994 | 3,084 | 3,084 |
| WSTART | 1,144 | 1,982 | 1,982 |
| ABOUT | 1,069 | 3,208 | 3,208 |
| ACTCEL | 524 | 716 | 716 |
| OVERCEL | 541 | 722 | 722 |
| Total | 12,959 | 26,284 | 26,284 |

Across 89 replays, gameplay reached 49.30% of the eligible inventory.
There were no special entries. Of 26,316 generated blocks, 32 were excluded.
The 11,564 reference paths made 105,706 block visits. The union covers all
26,284 eligible blocks (100%). The 13,325 blocks outside normal replays have
DOS path evidence only. The ordered inventory, per-launch bitmaps, path and
block reports, summary and gap list are retained locally under
`.work/xxwar/coverage-l5j7i4ch/`.

The release build without counters passed the same 89 launches. Both builds
checked each scene against its recorded digest. Comparing the six pairs of
replay directories also found byte-for-byte matches for all 79 retained raw
frames, final traces, input scripts and WDATA slot files. An additional test
ran the packaged executable and its DLLs with a separate copy of the assets,
loaded slot E and reproduced the board and movement frames.

## Reading the remaining gaps

The comparison inventory includes compiler libraries and the IRQ handlers
inside each program. A save controls board state. It cannot choose the CPU,
interrupt timing, compiler error paths or the exact operands of a math call.
The following groups remain in the denominator, including conditional branches
whose reachability is uncertain. Addresses are hexadecimal CS:IP.

| Program and examples | Cases tried and limits |
| --- | --- |
| PLAY 0500:006D, 0500:027A, 09C0:0132 and 2E3F:29A8 | Normal startup, command tails, existing and missing saves and every child launch exercise the runtime. Other paths require insufficient memory, missing media, incompatible hardware or failed opens. A damaged installation would invalidate the fixtures. |
| PLAY 0DA1:004E and 0DA1:4CE0 | A newly generated Tang save and the Qin opening exercise different maps and turn orders. Resting on the last turn in January, March and December crosses ordinary, seasonal and annual boundaries. Further outcomes depend on the preceding economy and event rolls. The slot does not store the precise DOS clock or random sequence. |
| PLAY 15CB:013D, 15CB:41A3, 1C93:0139 and 1C93:0143 | The suite visits officer, item, movement, garrison, recruitment and command menus. The same road is tested with and without a garrison. Some commands become unavailable based on ownership, officers present, troops and the active player. Mid-dialog choices and unfinished movement are absent from the records. |
| PLAY 1E0A:044F, 1E0A:1A3B, 207C:06DF and 207C:4E43 | Front and rear placements, different officers, defender strengths from 60 to 2,000, tactics, retreat and battle cards exercise deployment and combat. Further skill, hit, damage and status branches need particular live combat sequences. The game saves on the board and regenerates combatants after orders are issued. No battle resume point is available. |
| PLAY 28C0:00C8 and 2C92:011B | Targeted cards, computer turns, changes of controller and long runs through announcements exercise effects and computer decisions. The remaining paths depend on combinations of inventory, faction ownership, valid targets and transient events. Repeating waits at a modal prompt does not advance a turn. |
| PLAY 2E3F:007D, 2E3F:16BB | Three map starts, alternative rulers, credits, exit and all fourteen personal endings exercise the main loop. Other portraits and human player orders share the same dispatchers. |
| PLAY 30E3:0010, 30EA:000E, 31ED:0023, 3234:00EE and PSLOGO 64CC:00EE | The FM and DSP checks cover IRQ7 detection and nonzero audio. Alternative IRQ probes, DSP timeouts, unused commands and music stream conditions require different hardware or different source audio. |
| PLAY 32D0:0012, UNALIS 6455:0012, PSLOGO 6568:0012 and ABOUT 662F:0012 | Each Borland math library dispatches many operations and number formats. Fades and campaign arithmetic use only a subset. Unused operation classes and exceptional numeric inputs are covered by DOS paths. |
| Modules 1–4 at 6000:006D and 6000:0276 | Both interrupted and uninterrupted introductions, biographies and the return to PLAY were exercised. Much of each small-model program is a separate linked runtime. Its exit, environment, file and formatting alternatives cannot be selected from the board. |
| ACTCEL 6000:0024 and OVERCEL 6000:0026 | The prepared endings run both players through return to the menu. READY, END00, END13 and END use a limited set of animation commands. Failure exits and unused stream combinations would require a different command line or modified resources. |

Verification covers Windows x64 with the project launcher. Other platforms,
a full campaign from a fresh map to victory and subjective audio quality
remain untested. The linked Borland and CT-VOICE routines share table layouts within this game.
The translation uses existing discovery and lifting helpers. No pcrecomp changes
or pin updates were required.
