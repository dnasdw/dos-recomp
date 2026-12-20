# JXQY port notes

## Input and translation

PLAY.BAT uses LOADFIX for TITLE.EXE and MAIN.EXE. SETUP.EXE is a separate configuration tool.
The generator checks both executable hashes before using revision-specific addresses.
The tested inputs are

| Program | SHA-256 |
| --- | --- |
| TITLE.EXE | `57d03143786c9efb28bbce38d78c82a2007402f74e3cea7873cb2747935d2649` |
| MAIN.EXE | `8e8bd812cc6abdad0b2a60e570daa3e1f616c37884b2319022a39619f19e4141` |

The installed GAME.CFG selects port 220h, IRQ 7 and DMA 1. The CD directory holds a
23-track audio-only CUE and stereo Ogg Vorbis files.

TITLE uses the Microsoft C runtime at 1100:038C. MAIN has a startup loader before
the Microsoft LINK overlay manager. NASM 3.02 assembles a DOS observer that captures the
resident image at the manager's DOS version query, before the CRT clears BSS.
DOSBox Staging 0.83.1 runs the original loader twice with LOADFIX allocations of 64 and 65 KiB
inside a private directory containing only the checked program and observer.
The generator checks all 2,407 segment fixups and a digest after relocating to 1100h.
Only the build needs DOSBox. The executable dispatches compiled blocks, including
86 LINK entry stubs, and starts MAIN at 1100:0010. Both programs use their linked
MSEM87 software floating-point library.

## Controls

Use the arrow keys to move or choose a menu item, Enter to confirm or open the
character menu, and Esc to open the system menu or cancel. Use Space to talk
or advance dialogue. Press Enter during the mountain sequence to leave the opening.
The third and fourth system menu items are Load and Save. Advance the WPS97 screen with Enter when quitting.

## Coverage

### Longer Windows x64 replays

A new path alternates ten more walks with battle commands after the two initial encounters. The replay checks nine battle and victory music pairs and three frames through 572 seconds. A second route produced ten victories but no additional distinct hits beyond the retained route. More repeated encounters use the same battle logic.

The 42 normal replays reached **7,437 of 19,064 eligible blocks (39.01%)**, up 6 from 7,431. There were no special entries. The DOS comparisons covered all 19,064 eligible blocks. The union was 100%. Exclusions remained at 32.

Save-based verification is **Complete**. Both builds passed the [long replay survey](../../../docs/build.md#long-replay-survey) checks.
JXQY also uses `bx_switch_targets`. The [pcrecomp switch update](../../../docs/build.md#reusable-code-review)
preserved the ordered block inventory, all 42 replay bitmaps, 57 retained
frames and the DOS comparison results.

### Windows x64 follow-up

Load the road save with both companion slots set and walk east twice. Three routes then vary the directions through the forest. Each checks five battle music requests, five victory requests and the character panel at 278 seconds. This adds 41 blocks. Other story-gated encounters still require their own event history.

The 41 normal replays reached **7,431 of 19,064 eligible blocks (38.98%)**. There were no special entries. The suite compared all 19,064 eligible blocks using 8,347 DOS paths. The union was 100%. The inventory excludes 32 hardware-only blocks.

Save-based verification is **Complete** for this revision. The [verification runs](../../../docs/build.md#startup-and-save-survey) used fresh copies with and without counters.

### Previous results

Save-based verification is **Complete** on Windows x64 with pcrecomp
`49c23867de677a25996ab5f921de4f1bc70ea10e`.
The first save and cold reload batch reached 4,604 of 19,064 eligible blocks (24.15%).
DOS comparisons reached all 19,064 in 8,347 paths. No special entries were used.
The 32 excluded blocks require a hardware coprocessor. The probe selects software
arithmetic in each program.

The two passes through slot 1 check a change in character coordinates, the save menu,
exit, a fresh process, the same scene after reload and the hero's status screen.
The 31-replay batch added all five original slots, the full title, a new game,
prepared map and encounter saves, and combat. It reached 7,293 blocks (38.26%).
DOS comparison and exclusion counts were unchanged. The final batch adds the eastern boundary,
the market, the smith, a gambler, the main hall, allied attacks and in-battle status.

| 38 replays | Gameplay | Special entries | DOS comparisons | Union | Eligible |
| --- | ---: | ---: | ---: | ---: | ---: |
| TITLE | 1,704 | 0 | 4,097 | 4,097 | 4,097 |
| MAIN | 5,686 | 0 | 14,967 | 14,967 | 14,967 |
| Total | 7,390 (38.76%) | 0 | 19,064 | 19,064 (100%) | 19,064 |

The local baseline in `.work/jxqy/coverage-rp2y95be/` includes the ordered
block list, 38 bitmaps, paths.tsv, blocks.tsv, summary.csv and uncovered.md.
Run `.\build.cmd jxqy --game "D:\DOS\JXQY" --verify --coverage` to produce
a new set of reports and omit `--coverage` to check the release build.
The two fresh runs produced identical bytes for all 53 retained frame files
and five final saves. The separate release smoke check also passed.
The original five slots and GAME.CFG stayed unchanged outside the replay folders.

## Replay scope

All five supplied 17,266-byte slots start in the first chapter with the party at
(37,85). The differences are in the final NPC records. The tests use isolated
copies and build additional saves, then launch both programs and load the slot
through the menu. No live process state or quest script is injected. The room
transition also writes a new fifth slot and checks the destination map and trail.

The cases in [campaign.py](../tests/campaign.py) vary the map, the party trail,
money, inventory, health, internal energy and party members. The 30 NPC positions
come from the corresponding PLACE.BIN record. The tests cover an inn with
and without money, a dice round, a blocked exit, a cave, healing, a weapon change,
a field encounter, party attacks, defeat and victory. The first technique costs
five points. Replays use four, five and six points and try all six learned techniques.
Frame checks include the dialogue, menu selection, combat effects and restored scene.
The audio checks exercise CD track changes, Sound Blaster DMA and IRQ delivery.

## Remaining gameplay gaps

| Group and representative addresses | Attempts and remaining conditions |
| --- | --- |
| TITLE and MAIN CRT at 1100:0081 and 1100:0018, MSEM87 at 1C3D:004E and 1662:004E | Both startups, valid reads and writes, normal termination and combat math use a subset of the linked libraries. Disk faults, allocation failures, unusual numeric inputs and coprocessor exceptions require conditions outside these saves. |
| TITLE at 151E:0018, 156D:0016, 15A6:01BF, 162D:0025, 16A9:0112, 18BD:0051, 199E:0C86 and 1B56:0025 | Both early input and an unattended run to the final title exercise animation, timing and CD playback. The fixed movie data and installed audio configuration constrain decoder branches, alternate sound sources and interrupt timing. |
| MAIN video at 1931:3051, 1931:48BE and 1931:5022 | Both launches, palette fades and map changes use VGA. Alternate displays, mode queries, banking and failed probes depend on adapter configuration. |
| MAIN at 2029:300B, 2029:9000, 2029:B048, 3027:7006 and 3027:9052 | Different party sizes, item use, skill costs, combat outcomes and multiple maps cover the opening party. Later equipment, enemies and encounter patterns need coherent quest, character and location state. Changing only the map does not advance the story. |
| Script dispatch at 2029:E00C, 3027:2BAA, 18D1:0006 and LINK overlays from 6000:0000 | Tried the opening, master, assassin, gate guard, inn, market, tavern, casino and cave. The Go board requires the script to install the callback at 3027:2B08. The starting chapter and its event flags do not supply that state. The remaining numbered stubs depend on specific script commands. |
| Story sequences at 1612:000C, 66B1:0000 and 6746:0000 | Tried new game through the first playable scene and extended dialogue. The later cutscenes and endings need matching chapter data and earlier branching decisions. No ending was staged. |

The suite uses the supplied Chinese release on Windows x64. Other platforms,
other revisions, a full playthrough and the individual endings are untested.
Coverage counts discovered compiled blocks. DOS comparisons exercise short paths
from matching states and do not demonstrate that a whole story branch is playable.
