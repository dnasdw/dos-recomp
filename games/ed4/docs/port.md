# ED4 desktop port

## Supported revision

Use the Traditional Chinese DOS CD installation containing `PLAY.BAT`, the game archives, fonts, `EFFECT`, `SAVE/ED4_98.CFG` and `CD/ED4.CUE`. The disc has 333,219 sectors. Track 1 is a MODE1/2048 ISO and tracks 2 through 58 are Ogg Vorbis audio. Keep the relative filenames in the cue sheet.

The generator checks SHA-256 for the launch programs, code-bearing archives and ISO. Two identifiers for this revision are

| File | SHA-256 |
| --- | --- |
| ED4.EXE | `92f3f178a5d542df11d6f59d55a178e7e9b925efbe91335f563db00286af0bdf` |
| DATA11.DAT | `259c9f7dafb90255b45e8c31e1e3a166a467ad877f12afbcd4de556dfeefa5fa` |

## Playing and saving

Use the arrow keys to move or select, Enter to confirm or advance text, and Esc to open the field menu or cancel. Choose Other, then Exit and confirm to suspend the game. Continue consumes `SAVE/ED4_S99_.DAT`. If absent, the game checks `SAVE/ED4_S00_.DAT`. The Other menu can also load or delete numbered records. Use a writable copy and back up existing records before continuing. The asset package copies the configuration without importing progress.

## Launch sequence

The process follows `PLAY.BAT` through the exit of the game. The native process owns the guest vectors and disc driver, so exiting releases both resident programs. The DOS shell's two final `/R` commands are unnecessary.

| Module | Source and role |
| --- | --- |
| 8 | TITLE.EXE publisher animation at 0400h |
| 0, 1 | NONE.COM timer and CDDRV.COM CD services at 0200h and 0240h |
| 2 | ED4.EXE starts at 0400:0000 and resumes its relocated copy at 8E00:002A |
| 3 | DATA10.DAT member 0 takes over 0400h and provides resident interrupt services |
| 4, 5 | DATA10.DAT member 1 and DATA11.DAT member 0 provide the menu and main game at 1E6Ah |
| 6, 7 | DATA_H.DAT and DATA_I.DAT member 0 provide the opening and ending at 1E6Ah |
| 5, 9 | Nine map routines at 38E0h, selected by map number |

INT 65h service 81h selects the menu or ending. Service 11h stages the opening or game for service 01h. The guest still loads its own resources. Map opcode 50h calls into the loaded map at DS:B310. Maps 0000h and 4019h share code addresses with other maps, so their instructions use dispatcher 9. For example, the prologue calls 38E0:1820 and the two credits routes use 38E0:17CC and 38E0:20AA.

## Coverage

Run from the repository root on Windows x64.

```powershell
uv run --locked build.py ed4 --game "D:\DOS\ED4" --verify --coverage
```

The [coverage report](../../../docs/build.md#guest-block-coverage) includes `summary.csv`, `uncovered.md` and the separate DOS comparison paths under `.work/ed4/coverage-*/`. Each row reports the gameplay total after a verified batch. The checks use the native Windows x64 executable on fresh copies of the CD installation above.

| Gameplay checks | Replays | Blocks out of 11,948 | Gameplay |
| --- | ---: | ---: | ---: |
| New game through the prologue and grave | 1 | 3,565 | 29.84% |
| Suspend, movement, party menus, numbered load, guardian outcomes and credits | 10 | 6,298 | 52.71% |
| Tactics, numbered deletion, title settings and pre-credits state | 14 | 6,444 | 53.93% |
| Spell cost boundary and fallback Continue | 17 | 6,685 | 55.95% |
| Library commission, shops, guilds, road, recruitment, party and combat orders | 47 | 8,321 | 69.64% |
| Inn, exchange, chapter events, origins, field and battle items, title options and movie errors | 87 | 9,132 | 76.43% |
| Longer combat commands, two road parties and 18 more map stages | 107 | 9,277 | 77.64% |
| Commission withdrawal, stack capacity and full inventory equipment changes | 114 | 9,307 | 77.90% |
| Shop menus, inn and guild cancellation, three-person battle and two more items | 124 | 9,351 | 78.26% |

### Save and input evidence

The game writes the first suspend through its own menu. The suite decodes the 0xB00-byte record, checks the ED4-98 signature, sum and XOR, and rebuilds checksums and the byte sequence for each variant. Later checkpoints reconstruct the entrance and actor list from the original map. Every replay starts the original launcher. Prepared saves enter through Continue. The longer groups use separate asset copies so the game can write its own configuration and saves. Headless replays use a fixed DOS timestamp for the numbered slot screen.

- Map 0033h at stage 25 exercises the guardian with 1 and 64 HP, then a stronger character wins and receives 49 Pisc. At 5 MP the first spell is disabled and the second leaves 1 MP. At 6 MP the first spell leaves 0 MP.
- Map 0000h changes only local flag 7 to exercise the credits callback. On map 6080h the stage changes from 99 to 100. The suite checks the music transitions, credits frames and return to DOS.
- The original installation lacks `EFFECT/100.EFC`. The battle can request it and continue with subsequent effects. The tests check CD commands, nonzero PCM and selected frames. Individual tracks and sound effects have not all been auditioned.
- The library commission uses five linked game-written suspends. Between stops the tests rebuild the map entrance and local actors while keeping the job state and inventory. After accepting job 1, the party collects item B7h, returns the book at the library, speaks to the client and collects 30 Rose at the desk. The shop checks use 109 and 110 Rose for a 110-Rose sword and follow two restoratives from purchase through resale and healing. The road case walks south, wins a battle, suspends on map 902Ch and returns to town on foot after a cold start.
- At the inn, 39 Rose leaves the four-person party injured. Paying 40 restores the leader from 13 to 64 HP and creates matching progress in the permanent and numbered slots. A cold restart reads the permanent slot. Another branch dismisses the middle companion. The tent also creates both records, which the test decodes before cleanup.
- At the exchange counter, 0 and 100 Pisc leave the party with 200 and 700 Rose respectively. Guild checks vary level and training points. The field menu checks equipment, formation, inventory, healing, tent use and scrolling the world map in four directions.
- Four sets of answers before stage 95 on map 0006h produce four distinct seven-byte attribute results after more than a minute of play. Stage 35 at entrance 8 of 4019h reaches the recruitment transfer at `38E0:0E5D`. Map 3022h uses a third traveler for the boat farewell. The final battle on 6042h includes an equipped weapon 10h and alternative four-person parties.
- Road encounters check the defeat and new game route, the return trip after a win, and the HP and MP left after fighting with different companions. One combat replay runs for 183 seconds of game time. The three-person road party earns 2 Pisc. The guardian checks verify effect file reads for eleven consumables.
- Reopening the desk before delivering the book exercises both responses to withdrawal. The shop sells a tenth restorative but refuses another at the cap or with no free slot. With the bag full, equipping the last copy of sword 1 frees room for sword 2. Equipping from a stack of two does not free space and the inventory stays unchanged.

Two launcher tests remove or truncate `TANDON.TTN` on the isolated copy, check the fallback title frame and restore the file. They exercise normal startup error handling. Excluding these two cases, 122 replays with intact assets reach 9,267 blocks (77.56%). All 84 blocks unique to the error cases belong to module 8.

### DOS comparisons

The shared path runner compared 5,127 paths (37,880 block visits) against the original DOS instructions using Unicorn. It checks registers, defined flags, memory and I/O events. Test setup supplies stack returns and operands for isolated paths. These comparisons cover 11,948 blocks, including all 2,597 outside gameplay. There were zero special-entry replays and zero exclusions. The union covers **11,948 of 11,948 eligible blocks (100%)**.

### Remaining gameplay gaps

| Module | Hits / total | Examples outside the retained replays |
| --- | ---: | --- |
| 0, 1 | 37 / 65 and 133 / 196 | Resident driver branches at 0200:01DD and 0240:0165, including services outside the launcher sequence |
| 2, 3 | 11 / 14 and 384 / 475 | Loader I/O error at 8E00:007B and resident paths from 0400:001E |
| 4 | 547 / 1,067 | Alternate title and display paths from 1E6A:00FB, user disk handling at 1E6A:1827 |
| 5 | 6,683 / 7,588 | Failed resident service check at 1E6A:0032, combat, party and conditional script paths including 1E6A:C8A7 and 1E6A:CC97 |
| 6, 7 | 444 / 629 and 455 / 503 | Opening drive selection and retry at 1E6A:0152, alternate ending data at 1E6A:0180 |
| 8 | 652 / 1,405 | Publisher initialization and stream branches including 0400:006D |
| 9 | 5 / 6 | Loop at 38E0:17DE after transferring control to the credits |

**Save-based verification is Complete for this revision on Windows x64.** The review followed the two map script dispatch tables at DS:3388 and DS:3444 and the per-map stage selectors. An exploratory pass tried 641 map and stage combinations on 173 maps using the original entrances, a four-person party and repeated Enter input. The suite retains 18 additional stages with distinct coverage and a reproducible frame. The final suite reaches every block observed in that screen. Only the retained tests count toward the totals.

Of the 2,597 remaining blocks, 1,692 lie outside the main gameplay module. The only missing map routine blocks are the loops at `38E0:20BC` (module 5) and `38E0:17DE` (module 9). The successful INT 65h service 81h transfer never resumes there. Both remain in the inventory. Most gaps outside module 5 depend on startup, hardware, disc streams or overlay data that a save cannot select.

Inside module 5, the 905 remaining blocks (out of 7,588) include transient battle targeting and status combinations, commission states and conditional script commands. A field save does not preserve an active battle turn or an executing script's call stack. Changing the stage alone does not reconstruct the preceding party, event flags and actions. Separate exploratory runs outside the stage screen logged 57 more candidate blocks, including combat and dialogue branches. Those runs lack a validated starting state or a reproducible check of the result. They are leads for future testing and receive no gameplay credit. Unknown paths stay in the denominator.

The ordinary build also passed the extended save checks, including all 18 additional stages, the linked commission, inventory limits, guild and inn menus, road encounters, battle commands and field items. The tests do not establish a continuous start-to-finish playthrough, every side quest, all battle outcomes, every indirect target, other game revisions or other host platforms.

## Generator review

The pinned pcrecomp already supplies COM loading, MZ relocation, near-pointer tables, independent code regions and instruction lifting through `analyze.load_com`, `analyze.load_mz`, `blocks16.near_tables`, `blocks16.discover_parts` and `step16.lift_blocks`. The DOS Ports host emits dispatchers with `common.translate.generate_images`.

The 32-byte archive units also occur in ED3. They describe a resource format. The member layout, decompressor registers and stack, relocated launcher entry, table offsets, interrupt roots and map identities all depend on the game data. They stay in the port. Unicorn runs the resident decompressor during extraction and reference instructions in tests. The desktop program executes compiled code. This port required no new instruction semantics or generic discovery algorithm and leaves the pcrecomp revision unchanged.
