# Hiōden II port notes

## Runtime

The generator checks the SHA-256 digests of five executables. HIOSYS starts at
0200:0000. Its INT 8Eh handler loads HIO at 06B1:0000 and both OP_E and ED_E
at 0551:0000. The active image selects the static dispatcher for those
overlapping addresses. The resident interrupt handlers stay in memory.
HIO reads VIS separately and calls it at 5020:0000. Keep all five original
files with the data. The loader still reads their headers, tables and data.

The port uses the guest timer, keyboard and mouse handlers and the shared
EMS implementation. The renderer writes the displacement of the
near call at 06B1:4D1E. Its nine possible targets come from the table at 06B1:4D3B.
A separate DOS comparison changes only that operand and follows the call
into the drawing routine.

The tested installation uses `N13` in SET.TXT. The battle replays also use
`Y13` on private copies. HIOSYS installs its Sound Blaster detection and
playback handlers at `0200:0E12` and `0200:0E30`. The IRQ number is stored
at `0200:0F18`. The handlers remain below the game overlays in memory.
The host reports no MSCDEX driver. The installation supplied no CD audio tracks.
The clock uses local time for play and 1996-01-01 for deterministic replays.

## Coverage

Windows x64, Traditional Chinese DOS release. No exclusions or special entries.

| Verified batch | Gameplay | All tests |
| --- | ---: | ---: |
| Title, new game and first map | 2,681 / 12,945 (20.71%) | 20.71% |
| All maps, movies, save and reload, combat and defeat | 6,877 / 12,945 (53.12%) | 100% |
| Windows, items, floor objects, formation and the underworld | 9,386 / 12,945 (72.51%) | 100% |
| Spell costs, final-floor save, summons and boss battles | 9,695 / 12,945 (74.89%) | 100% |
| Story clicks and uninterrupted credits | 9,796 / 12,945 (75.67%) | 100% |
| Resident Sound Blaster interrupts and battle effects | 9,865 / 12,954 (76.15%) | 100% |

Save-based verification is **Complete** on this host. Across 66 replays,
3,089 blocks remain outside gameplay. The separate DOS comparison pass
covered all 12,954 blocks in 5,596 paths and 52,721 visits. The union
counts each block once. No entry bypasses the launcher and no block
was removed from the inventory.

| Image | Gameplay | Gameplay gaps | Special entries | DOS comparisons | Eligible |
| --- | ---: | ---: | ---: | ---: | ---: |
| HIOSYS | 943 | 254 | 0 | 1,197 | 1,197 |
| HIO | 6,951 | 2,674 | 0 | 9,625 | 9,625 |
| OP_E | 853 | 62 | 0 | 915 | 915 |
| ED_E | 645 | 42 | 0 | 687 | 687 |
| VIS | 473 | 57 | 0 | 530 | 530 |

### Reproduction

Run `uv run --locked build.py hio2 --game "D:\DOS\HIO2" --verify --coverage`.
The report in `.work/hio2/coverage-*/` contains the per-module counts in
`summary.csv` and remaining addresses in `uncovered.md`. Run again without
`--coverage` for a regular build. Use an unmodified copy of the release
with its original configuration, save index and first-slot files. Only the
full suite requires this checkpoint. The game revision is identified by
the five SHA-256 values in [generate.py](../generate.py), including
`44c1fc1b77a0bceb3b76f3bd06c41461b394e79d7650754cb021a76807e37a76` for HIO.EXE.
The [suite](../tests/verify.py) checks MAP1.HIO and WIND1.HIO before using
their offsets. Each independent route starts from a private copy.

### Replay evidence

- Start at PLAY.BAT's HIOSYS entry, compare the title and first map frames,
  play the opening through OP32, skip it with Escape and exit with Ctrl+Q.
- Select **Continue** and load slot 1. Save to slot 6, verify the date and
  restart images, then load that slot in a new process. The HIO pair holds
  the live state. The INI pair holds the map-start snapshot from the TMP files.
- Exercise window dragging, settings, map orders, unit details, party
  changes, inventory, a loose item and keys. Compare the raw display with
  the [frame hashes](../tests/gameplay.py). Each map unit occupies 256 bytes.
  A move updates the old and new tiles, underlying terrain, coordinates,
  tile pointer and goal together. No checksum field needs repair.
- Place enemies by the party and compare a normal encounter with a one-HP
  party, one-HP opponents and exhausted MP. Vary healing MP from 9 to 10
  with all other inputs fixed. Use the portal to inspect and rearrange units.
- Require a single one-byte detection probe followed by actual effects.
  Four failed probes previously accounted for all 32 PCM frames. In the
  three combat replays, 28 DMA buffers matched the ADPCM payload of
  `B_06.VOC` and three matched the PCM payload of `B_03.VOC` byte for byte.
  The exhausted-MP frame at 83 seconds reflects the timing of the restored
  interrupts, including the party sprites and status values.
- Use the game's Ctrl+S+F shortcut while unpaused. Check the ordered reads
  of MP01 through MP21, all 20 transitions, nine VIS loads, ED14 and the
  return to the title. Separate runs exercise story clicks and Escape,
  and let the credits finish without a keypress.
- Save floor 21 through the menu and load it again. Move four summoned
  allies into two squads, save and verify the six occupied map tiles.
  Repeat the boss ambush with two and six party members. Compare the
  combat and level-up frames and check the defeat transition.

### Remaining gameplay gaps

The test route uses prepared saves, an in-game stage shortcut and normal
input. It does not win each floor through battle. The first and last floor
saves cover the largest accessible variations. Additional roster, monster,
item, trigger and tile variants were surveyed against the accumulated hits.
The remaining gaps include the following groups.

- HIOSYS 0200:05EC, 0BC3 and 1CCF are in resident timers and device service
  paths. Save changes cannot supply a different audio device or disc.
- HIO 06B1:6318, 9B29 and A9CE include exact window, drag destination,
  target, spell and item conditions. The input routes vary both panel
  state and unit positions. Some require simultaneous modal or cursor states
  that don't survive a save.
- HIO 06B1:C910 and 16B1:796E–7E30 include combat decisions and map-event
  handlers. Enemy substitutions, weakened units and positions near trigger
  tiles still leave decisions tied to live AI, movement timing and chains
  of map-specific events. Teleporting a unit onto a switch does not
  reconstruct the entry event. No event scripts were replaced.
- The opening, ending and VIS have remaining animation, script and input
  branches. These programs have no loadable saves. Neither a complete
  script playthrough nor all timing combinations are implied by the tests.

No other platform, CD music, installer, setup tool or alternate game
revision was tested. DOS comparisons verify translated instruction paths
and guest state. They do not establish that every story choice or device
works in a playthrough.
