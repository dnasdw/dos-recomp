# LUNA2 verification

## Scope

The input is the Traditional Chinese DOS game launched by LUNA2.EXE, SHA-256
`a0d63f7a5a47c05058c42b8a58baf97bcfcff6ab62d62632f2bc0cdd741b4723`.
The generator checks this revision before translating the resident program
and all thirteen Microsoft LINK overlays. It resolves inline selectors with
the table from that installation. The native program uses static dispatch
and the game's software floating-point routines. Installation, configuration,
manual and save editor utilities are outside this port.

The desktop host supplies DOS services, EMS, keyboard, mouse and VGA. It
handles the sound driver interface with XMIDI and mono sample playback.
SNDSET.CFG controls sound. The verification suite tests both silence and
enabled music and effects on separate launches. It checks a nonzero output
peak and MIDI activity. Exact audio timing against physical DOS devices
remains unverified.

## Saves

Run the game in a writable copy. USER0 through USER9 are the ten slots.
Each slot contains thirteen interdependent files. The game restores six MDL
working files for items, history and world state. Its other temporary files
include TEMPFILE and the battle scratch file. Keep those writes local.

## Coverage

### Longer Windows x64 replays

A fresh copy of the starting party follows the east route for 35 additional travel commands separated by 6.5 seconds. The replay checks the resulting location. The armed and defending parties continued fighting for several minutes without adding blocks. Other travel branches depend on the destination and encounters.

The 96 normal replays reached **15,550 of 30,016 eligible blocks (51.81%)**, up 6 from 15,544. There were no special entries. The DOS comparisons covered all 30,016 eligible blocks. The union was 100%. Exclusions remained at 16.

Save-based verification is **Complete**. Both builds passed the [long replay survey](../../../docs/build.md#long-replay-survey) checks.

### Earlier results

Reproduce on Windows x64 from the repository root with

```powershell
uv run --locked build.py luna2 --game "$game" --verify --coverage
```

| Batch | Normal replays | Gameplay | DOS comparisons | Special entries | Union |
| --- | ---: | ---: | ---: | ---: | ---: |
| Create, save and cold load | 2 | 4,528 (15.09%) | 30,012 | 0 | 30,012 |
| Town, travel and two dungeons | 67 | 14,643 (48.79%) | 30,012 | 0 | 30,012 |
| Companions, spells and lock picking | 94 | 15,408 (51.34%) | 30,012 | 0 | 30,012 |
| Return to DOS and final CRT callback | 95 | 15,544 (51.79%) | 30,016 | 0 | 30,016 |

The initial discovery pass counted 4,531 of 30,020 gameplay blocks. Correcting
the linked MSEM87 vector offsets produced the first three rows. A subsequent
menu exit reached the callback immediately after the original discovery
range. Extending the termination table added four blocks. The shutdown replay
checks for exit code zero and adds 136 gameplay hits.
The no-coprocessor probe selects software arithmetic. The 16 hardware-only
blocks behind that flag are the only exclusions from 30,032 discovered blocks.
The final denominator is 30,016. The union counts each eligible block once.

The independent DOS comparisons cover 13,893 paths and 131,500 visits.
The reference runs DOS instructions in Unicorn. At an inline LINK interrupt
it reads the original selector and offset and builds the far return frame
for the statically placed target. Tests model the sound service boundary,
the failed hardware probe and staged software math interrupts. A matched block
does not imply that every input or every campaign outcome was played.

### Save-based checks

- Start from the title screen, spend the character points, save, restart and
  load through the menu. Check character values, money, loaded frame and audio.
- Vary money by one gold at the sword, lesson, coach and property thresholds.
  Check the saved weapon record, equipment slot, purchase costs, recruitment
  and two days of food consumption. A stale item description exposed missing
  write access to the MDL files. The equipped save is reused in combat.
- Try different training and temple services, accept a delivery, check the
  task list, travel by coach, reorganize a party, sell equipment and camp.
  Compare one, two and three rations on the same eastbound route.
- Walk to the ruins and the laboratory. Check the same locked door with low
  and high skill and walk into the next room. Follow the trap route to a
  skeleton encounter. Test movement, blocked escape, empty commands,
  defence, unarmed and armed defeat, and spell selection in four schools.
  A stalled enemy turn exposed the need for the battle scratch file.
- All replays start at the normal title sequence. Variants change fixed-width
  fields in a copy of the game-written slot and leave unrelated records intact.
  The mage variant changes the corresponding proficiency and learned masks
  together. Assertions use save records or prefixes of SHA-256 frame digests.
  The longest replay spans more than four minutes of guest time.

### Remaining gameplay gaps

Save-based verification is **Complete** for this revision on Windows x64.
The 14,472 blocks below remain in the denominator. Only the independent
comparisons cover them. The ranges identify areas for future campaigns.

| Area and segment | Misses | Limits of the normal replays |
| --- | ---: | --- |
| Combat, 79C5 / 7CF2 / 8CDA | 4,246 | The slot cannot resume an individual battle turn. Reaching a specific effect requires compatible targets, formation, AI choices and turn order after the walk. The suite exercises four magic schools and defeat. It does not establish every enemy ability, victory reward or battle outcome. |
| Town and buildings, 5DA3 / 6040 / 6B1D | 2,441 | Purchase, service and construction eligibility were tested. The building command appears at 100 and rejects occupied plots. Attempts across the visible town did not produce a valid site. Ownership, town development, special shops and long quest chains need coherent campaign history. |
| Field and dungeon, 578A / 7037 | 1,822 | The ruins and laboratory routes include traps, unlocking a door and entering the next room. Changing travel skills altered entry timing and subsequent encounters. Deeper floors, rare maps and scripted encounters lack reproducible pre-event saves. |
| Character and party, 5200 | 1,144 | Tests cover solo and hired parties, orders, item distribution, equipment and dismissal. Long-term relationships, advanced skills and status combinations are incomplete. |
| Resident and world logic, 0200 / 118B / 6CF5 | 2,648 | Linked world events, character histories and calendar effects need consistent records across the slot. No complete campaign or all-endings run was performed. |
| Runtime and math, 2151 | 1,839 | Error recovery, hardware branches and unusual numeric inputs have no reliable save trigger on the tested host. |
| Slots, title and presentation, 5CC1 / 8FC7 / 933A | 332 | The intro, save/load and return to title are covered. Uncommon failures and alternate sequences remain untested. |

The tests use ordinary mouse input after loading. They do not inject a battle
state, replace event scripts or count DOS reference states as play. Other
operating systems and real sound cards have not been tested.

## Toolchain

pcrecomp places the page-aligned MZ modules and handles a nonzero origin
for overlay relocation sites. Its guarded jump-table analysis recognizes a
register copied to AX and added back after the bounds test. The game retains
its revision check, layout constants, interrupt roots, inline selector mapping
and service adapters. Comparing the resident image source, translated code
and block list before and after extraction gave byte-identical files. The
subsequent CRT callback fix changed only the game-specific discovery bound
and its tests.
