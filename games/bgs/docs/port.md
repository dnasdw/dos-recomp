# BGS port notes

## Coverage

### Longer Windows x64 replays

The replay uses the same party and movement commands on both maps. Four frames distinguish the return to the menu in chapter 4 from the active chapter 11 battle. Similar trials in chapters 6, 9 and 13 added no blocks. Additional combat branches depend on where the units finish their turns.

The 84 normal replays reached **14,614 of 32,343 eligible blocks (45.18%)**, up 6 from 14,608. 1 special entry reached 7,967 blocks. The DOS comparisons covered all 32,343 eligible blocks. The union was 100%. No blocks were excluded.

Save-based verification is **Complete**. Both builds passed the [long replay survey](../../../docs/build.md#long-replay-survey) checks.

### Windows x64 follow-up

The same veteran record edits and deployment are used on three maps. The suite samples four points through 277 seconds, including the battle map and the defeat menu where reached. These three routes add 79 blocks. Trials in chapters 1, 3 and 12 repeated existing coverage. The separate shell ending fixture remains a special entry.

The 82 normal replays reached **14,608 of 32,343 eligible blocks (45.17%)**. The separate special replay reached 7,967 blocks. The suite compared all 32,343 eligible blocks using 12,808 DOS paths. The union was 100%. No blocks were excluded.

Save-based verification is **Complete** for this revision. The [verification runs](../../../docs/build.md#startup-and-save-survey) used fresh copies with and without counters.

### Previous results

Windows x64, Traditional Chinese DOS release identified by the executable and
driver hashes in `generate.py`. The initial launcher, first save, departure and
first battle reached 7,658 of 32,343 blocks (23.68%). The largest untouched
groups were the ending interpreter and battle code in MEND at 2000, battle and
scenario handlers in MAIN at 2000, and the camp menus in MENU at 2000.

The first extended run added the prologue, all four character starts, camp
and village services, chapter saves, victory in individual encounters, spells,
defeat, retreat and a cold reload. It reached 13,932 (43.08%) through play in
60 replays. The separate ending replay reached 7,967. The DOS comparisons
reached all 32,343 in 12,808 paths (114,172 visits), with zero exclusions.

The next pass reached 14,352 blocks (44.37%) in 74 normal replays. It added
the other three starting campaigns, commissions, both reward decisions at the
ruins, the arena, treasure, holding position and forging. The victory branch
returns from MAIN with code 2 and writes 44,960 gold back to SAVEUSER.TMP.
The ending check added 1,968 unique blocks before the DOS comparisons.

The final pass followed the remaining field equipment, antidote, armour and
research branches. Reproduce on Windows x64 from the project root with
`uv run --locked build.py bgs --game "D:\DOS\BGS" --verify --coverage`.
The builder prints the isolated coverage directory under `.work/bgs/`.
The module totals are in `summary.csv`, gameplay gaps in `uncovered.md` and
the DOS comparison paths in `paths.tsv` and `blocks.tsv`.

| Measure | Distinct blocks | Share of 32,343 |
| --- | ---: | ---: |
| 79 normal replays | 14,529 | 44.92% |
| One special ending replay | 7,967 | 24.63% |
| Normal and special combined | 16,497 | 51.01% |
| DOS comparisons | 32,343 | 100% |
| Union of all tests | 32,343 | 100% |

There are no exclusions. The counts overlap. The comparison runner uses the
original DOS instructions and the compiled blocks with matched initial states.
It checks 12,808 paths and 114,172 visits. The special run contributes 1,968
additional blocks to the replays. The frame digests in `tests/frames.txt`
are regression checks for the native display. The comparisons against the
DOS program are separate from those frame checks.

The departure replay starts the DSP before programming the DMA channel.
It checks all 155 starts of the 523-byte effect at `480BEh` and 362,855
mixed PCM frames. Cancelling a pending command on every address change
left only 25 frames, which passed the previous nonzero audio check.

### Save-based verification

**Complete** under the project's prepared-save criterion. The final campaign
was entered, but a normal clear of the final dungeon and an uninterrupted
playthrough from new game to credits remain untested. No other platform was
tested.

- The tests derive 6,664-byte user slots from the four KING templates.
  The first slot's initial stats and timestamp reproduce the supplied save
  and its SHA-256. The word at offset 2 selects a chapter within the original
  scenario list. Offset 0xA6 holds gold. Party records start at 0xFE and
  occupy 171 bytes each. Save through the camp menu, remove the temporary
  interchange file, restart, and check that the second slot is restored
  byte for byte through the normal load screen.
- The replays include the prologue, all four leaders, trading, training,
  research, dismissal, promotion at levels 9 and 10, spell purchases, forging,
  deployment, enemy turns, attacks, levelling up, field equipment, poison,
  village services, commissions, ship combat, retreat and defeat. The
  longest defeat replay runs for 217 seconds of game time. Confirmed amounts
  include 29,940 after buying and 30,300 after selling from 30,000.
- A spell can spend the last 100 gold, and a sword master can spend the
  last 12,000. The temple requires more than 100, the doctor more than
  200 for poison, and the tested recruit more than 1,900. The paired slots
  exercise these differences without modifying the price tables.
- The menu save captures the party before departure. It cannot resume
  inside a battle, restore the current enemy turn, or jump to an arbitrary
  scenario command. Later encounter choices, AI positioning, status effects
  and uncommon item combinations still leave gaps in MAIN, including
  2000:6B46–6CCA, 9909–9AB4 and ABF1–AEE7. MENU still has untested trade,
  research and failure outcomes, including 2000:5E4A–5F87 and 6B4C–6DAF.
  MAIN reaches 6,241 of 8,597 blocks and MENU reaches 2,943 of 4,123.
- GSEND and MEND account for 9,820 of the 17,814 gameplay gaps. The final
  scenario requires fighting through the forest and several temple floors.
  For a separate shell regression, the isolated `GSSRC214.SCC` starts with
  its own final four-byte return command. Only this replay uses
  `special=True`. MAIN exits with status 4, SHL launches GSEND and MEND,
  and MEND executes the original `GSSRCLST.SCC` through the last credit.
  The DOS code then waits at 2000:378B. MEND also contains much of the
  battle engine, which the credits script does not exercise.
- Other gaps include unselected driver functions (919 in segment 6000),
  CRT and file error paths, device probes and alternative graphics paths.
  All remain in the denominator.

## Revision and runtime

`PLAY.BAT` starts the DOS mouse driver and runs `BGS.COM`. SDL provides the
mouse. The launcher runs FLI, MUSIC, SPIC and SHL. The shell runs ICATCH,
SELL, GSOP, MENU, MAIN, GSEND and MEND. `generate.py` checks the SHA-256 of
each program and of CTMIDI16.DRV. The tested SCEENTRY.TBL digest is
`84c789bad65a73973057a63919d3a76f9863a88ad2da572c5de8d613a717fa9a`.
Keep the supplied CONFIG.INI for the Creative MIDI driver. Other driver
binaries and revisions have not been verified.

MUSIC's nested packing layers run only at build time. Extraction stops
before the outer text banner and checks the unpacked image. The host runs
the translated payload, preserving guest interrupt chains and the segment
allocated by each child for the single-segment driver. The DOS date is fixed
at 1 January 1995 for reproducible save timestamps. Writes are limited to
the three USER slots, SAVEUSER.TMP and CONFIG.INI.

Use the mouse to select the swords on the opening screen. Escape advances
past ICATCH. Left-click to choose a command, advance dialogue or select a
unit. Right-click on the tactical map for the turn and retreat menu.
The default audio path uses MIDI and sampled effects. The muted MIDI option
`--no-midi` also reached the initial battle with the same frame digest.

## Generator audit

[pcrecomp eafc025](https://github.com/soarqin/pcrecomp/commit/eafc025bf235bc304764002f97e480046dc8c91a)
recognizes a bounded index in BX before a shift and a jump through a table
in CS. The three guard forms use JA, JBE over a near jump or JBE over a
padded short jump. All 22 sites in this release now go through
`blocks16.bx_switch_hook`. The synthetic tests include wrong registers,
signed immediates, short skips, a default inside the table and segment limits.
The pre-extraction and post-extraction files matched byte for byte, including
the block list with SHA-256
`0706b32eeeda956316100f044147c0c5f33dc588e91def7fed7e75a3b723b39c`.

The MUSIC extraction boundary, interrupt roots, scenario handler tables,
XMS vectors and Creative entry points depend on these binaries. They stay
in the game generator. The shared DOS Ports dispatcher selects a page for
a movable single-segment image without changing the guest CS. The host's
MPU handling keeps the guest UART available when audio is muted. Regression
runs on Windows x64 also passed for Angel II, SWDA and SAN3.
