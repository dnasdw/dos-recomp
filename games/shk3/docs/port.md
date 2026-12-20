# SHK3 on Windows x64

## Automatic disc changes

The game closes its archives before requesting the disc in `00492557`.
The host mounts that image and its audio tracks, then resumes at
`00404E34` to check `SHK3.YIN` and reopen the archives. This skips only
the insert-disc message and Space wait. A failed media check reports
the rejected disc and stops the retry loop.

The [disc-change checks](../../../docs/adding-a-game.md#automatic-disc-changes)
use the title load, field-menu loads in both directions and the return
to disc one after defeat. The menu replays end input at the normal load
confirmation. They check the resulting maps, frames and actual mount.
Before the fix, omitting Space left the second-disc load waiting at
`00407AB9` through tick 3,000. The dialogue call at `00404E2F` ran in
153 of the original 199 replays. The coverage run now rejects any visit
to that call, including between captures.

The story replay follows the boat from the dock to map 104. The early
party cannot normally travel to map 12 yet, so the test clears the travel
restriction in a copy of the boat save. The game then enters map 12 and
saves there. The last replay enables one-shot event 87 in that save and
places the party at (130, 35) on disc one. A single Down press steps onto
row 36. The original `MAP012.TFO` script calls `00404D06` to switch to
disc two. No input follows the step. The replay checks the restored
scene, position and mounted disc. The scripts and map tiles are unchanged.

In a separate test copy, pointing the second CUE at the first ISO caused
the title load to exit with status 1 and report a failed `SHK3.YIN` check
on disc two.

## Sound buffer

The driver sets DMA channel 1 to mode `59h`. Its 896-byte buffer repeats
while the DSP processes a 65,536-byte request. The shared mixer reloads
the DMA address and count at the end of each lap. The game reads the
current count from port 3. Only finishing the DSP request raises IRQ7.

## Coverage

### Longer Windows x64 replays

The party crosses the gate, repeats the patrol through 65,800 retraces and reaches level 43 with 26,852 XP and 1,139,215 cash. The test checks the map and battle sequence as well as the character fields. The other two slots produced no additional hits. More encounters on the same route mostly reuse the stat and movement code.

The 204 normal replays reached **9,451 of 18,665 eligible blocks (50.63%)**, up 1 from 9,450. There were no special entries. The DOS comparisons covered all 18,665 eligible blocks. The union was 100%. No blocks were excluded.

Save-based verification is **Complete**. Both builds passed the [long replay survey](../../../docs/build.md#long-replay-survey) checks.

### Earlier results

Run these commands from the project root on the Simplified Chinese two-disc
release. [The generator](../generate.py) checks the executable and both ISO
images. [The replay suite](../tests/saves.py) checks SAVEHEAD.DAT and slots
0–4 against the supplied save set. Use the original SETUP.CFG. The suite
copies the media, configuration and saves into private replay directories.

```powershell
$game = Read-Host "Original SHK3 directory"
uv run --locked build.py shk3 --game "$game" --verify --coverage
uv run --locked build.py shk3 --game "$game" --verify
```

The Windows x64 runs use one flat LE module, `shk3`. Each row counts the
distinct blocks reached by normal launches and menu-loaded saves.

| Batch | Replays | Gameplay blocks | Share |
| --- | ---: | ---: | ---: |
| New game and the five original saves | 6 | 4,278 | 22.92% |
| Saving, transactions and first encounters | 40 | 7,439 | 39.86% |
| Reproduced checkpoint with long walks and school scenes | 97 | 8,724 | 46.74% |
| Regional travel, party variations and both endings | 185 | 9,421 | 50.47% |
| Full-party remedies, crafting quantities and smaller formations | 199 | 9,447 | 50.61% |
| Automatic disc changes and return to disc one | 200 | 9,443 | 50.59% |
| Boat crossing, arrival and scripted disc change on map 12 | 203 | 9,450 | 50.63% |

[Independent comparisons](../tests/paths.py) matched all 18,665 compiled
blocks against relocated DOS instructions in Unicorn. This includes a
second comparison of each of 137 sound calls after the driver changes
them. The union is **18,665 / 18,665 (100%)**, with zero special replays
and zero exclusions. A block reached by both methods counts once. The
comparison checks individual block results, including defined flags,
registers, memory writes and I/O requests. It does not validate every
possible input to each block.

The [coverage directory](../../../docs/build.md#guest-block-coverage)
contains `summary.csv`, `uncovered.md`, the block list, per-process bitmaps
and `probes.tsv`. The [frame list](../tests/frames.sha256) records one
SHA-256 digest per replay over its ordered BMP captures.

The coverage build and regular Release build each passed all 203 replays
on fresh copies. All 937 BMP captures, replay traces, saves, save headers
and configuration files matched byte for byte across builds. The four
blocks no longer reached in gameplay select and invoke the disc prompt
(`00404E1A`, `00404E23`, `00404E2A`, `00404E2F`). They remain in the
independent DOS comparisons. Removing the wait changed animation timing
on disc two. The party, west gate and ferry replays retime movement to
preserve their routes.

## What the replays check

- [The original routes](../tests/campaign.py) cover startup, disc changes,
  saving, a cold restart, inns, trading, equipment, skill and level thresholds,
  consecutive encounters and defeat. The school assembly and herb-drying
  sequence check the interrupt return fix. After a handler returns, the
  popped interrupt frame retains the interrupted guest PC.
- [The extended routes](../tests/extended.py) vary party size from one to
  six. Four or more opponents exercise reinforcements. At five the game
  starts checking the number of distinct enemy types. Other cases cover
  weapon effects, socket levels four and five, ailments, single and group
  remedies, crafting, buying and selling, and both columns of skills.
  The volume cases use sound settings 3 and 4 on private configuration
  copies and check both volume limits. They expect CD playback and zero
  PCM activity. The other cases require nonzero PCM and CD playback.
- The game writes eleven slot-four checkpoints across two generations.
  A later process loads each one through the title menu. Fixtures can
  change the party and inventory, coordinates, facing, movement mode,
  disc number and one-shot event flags. They keep the original script
  offsets, map tiles and event programs. All control after loading comes
  from ordinary key presses. The ferry needs disc two for its movie.
- The Wudang route uses the late party from the original `SHK3-4.SAV`.
  Both branches start from the same mountain save. Walking onto adjacent
  event rows leads to different conversations, battles, ending movies
  and credits. The first branch reaches level 43
  with 27,318 XP and exits at tick 30,125. The second reaches level 43
  with 27,526 XP and exits at tick 41,319. Both return 40 from DOS cleanup.
  The suite checks the exact exit tick and code.
- DOS can overwrite a long save with a shorter one without truncating
  the file. The reader uses the map-specific position offset and tile
  counts to find the 1,012-byte party and inventory record. It checks the
  checksum there before editing a private copy. For example the Wudang
  record ends at byte 380,925 in a 572,872-byte file. The old checksum
  at physical EOF could still pass even if the current record was damaged.

## Remaining gameplay gaps

Save-based verification is **Complete** for this Windows x64 release.
The following ranges group the remaining 9,215 blocks by linear EIP.
They include code without a known normal caller. All remain eligible.

| EIP range | Gameplay hits | Missing | Limits of normal input |
| --- | ---: | ---: | --- |
| 00400000–00413165 | 2,887 | 2,093 | Map, event and animation code includes editor menus, disc prompts, handlers without known callers, script-specific branches and resource errors. |
| 00413166–0041AED5 | 1,857 | 297 | Combat depends on enemy choices, status combinations, timing and transient targeting state. |
| 0041AED6–0041CFC7 | 10 | 571 | Enemy test and editing tools sit outside the normal campaign menus. |
| 0041CFC8–00424C51 | 1,731 | 290 | Inventory and save handling includes diagnostic shortcuts, invalid saves and unusual menu states. |
| 00424C52–0043E16F | 2,965 | 5,964 | Watcom library code, sound and graphics drivers, interrupt stubs, hardware probes and failure paths. |

A menu save cannot preserve a partly executed battle or change the installed
hardware. Of 144 Watcom procedure starts still missing, 54 have no direct
CALL in the discovered code. Indirect transfers may reach them. A separate
survey of 30 more combat replays varied partners, attack and guard sequences,
and skill choices without adding a block to the final suite. Those replays
do not enter the totals. The suite does not cover every story choice,
a continuous run from the opening through the credits, or other platforms.
The host still reports optional video BIOS and port 3CDh probes during
startup. The replay checks are specific to the tested video and audio setup.

## Toolchain

The pinned pcrecomp revision includes 32-bit AAD support. The port now
uses `blocks32.watcom_stack_checks` for Watcom procedure discovery. The
scanner identified the same 441 roots as the former local loop. All 21
generated files, including the ordered block inventory, matched byte for
byte. SHK3 retains the checker address, callback choices and live sound
driver patches. The driver overwrites a call and its overlapping return
jump, so the generator decodes the two forms separately. The PC ranges,
replacement encodings and branch targets are specific to this release.
The fork's LE parser and 32-bit lifting tests passed. A regular XYS build
using the same scanner passed its 127 campaign frame checks and cold
continuation test.
