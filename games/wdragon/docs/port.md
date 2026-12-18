# Wo Long Zhuan port notes

## Revision and execution

The tested Traditional Chinese installation runs PLAY.BAT, START.BAT and then YNVSHELL.COM. The 67,099-byte KI.EXE has SHA-256 `fffeba985231cda4d636e93d10f598470b1f691d00275e4aa38e285893d43868`. [The generator](../generate.py) checks all nine programs before using version-specific tables. INSTALL.EXE is a separate installer. SHOW.O is read by LOGO.EXE.

Module 0 is the shell. Modules 1 through 4 are YNFONT, STR, YNSOUND and LOGO. Modules 5 through 8 are D7OPEN, KI, D7END and D7OVER. The shell branches on child exit codes. STR serves INT 15h using glyphs from END_S13.DAT and END_S14.DAT. YNSOUND takes INT 61h and programs IRQ0 with a 256-count divisor. The host checks interrupts ten times per millisecond. The game writes new targets into the resident timer chain and the two font calls in each presentation program. Its sort and battle code switches individual byte and word operations and short branches. The lifter selects among statically compiled variants, with the addresses and allowed encodings specified here.

## Controls and saves

Click the rightmost confirmation button on the first prompt. Right-click to skip the introduction. Choose YES, click a chapter date, select a ruler twice, then confirm. NO opens the load menu. Use the disk icon in the top bar for save and exit. The strategic map uses a moving 640 by 400 viewport starting 40 rows down in VGA mode 12h. Replays use DOS mouse coordinates.

Only SAVE.DAT is writable. Each of its four slots spans 56C0h bytes. The game writes the 3Bh-byte header, description, 5240h-byte world state and 400h-byte tail at offsets 0, 40h, 80h and 52C0h. KI at 1400:8CFF writes these regions without a checksum. Tests save in slot one and check the chapter label, date, remaining slots and a cold restart. A paired fixture varies the surviving faction counter at offset 3Ah between two and one. It isolates the daily check at 1400:1D0B and does not simulate a full conquest.

## Coverage

Save-based verification is **Complete** on Windows x64 for the revision above. The final `--verify --coverage` run used 58 replays on isolated copies. Gameplay reached **7,846 of 9,750 blocks (80.47%)**, including 5,848 of 6,807 in KI (85.91%). There were no special entries or exclusions. The 4,128 DOS comparison paths covered all 9,750 blocks. The union counts each block once and reached **100%**.

| Verified batch | Gameplay | All tests |
| --- | ---: | ---: |
| First chapter | 2,608 / 9,744 (26.77%) | 100% |
| Four chapters, save, reload, ending and normal exit | 4,124 / 9,744 (42.32%) | 100% |
| Long campaigns, diplomacy, field battles and both outcomes | 7,760 / 9,750 (79.59%) | 100% |
| Map orders, city inspection, recentering and list navigation | 7,846 / 9,750 (80.47%) | 100% |

The faction list exposed a callback at `1400:7944` that added six blocks to the inventory. Letting the opening play to completion exposed a wait for INT 1Ch after YNSOUND restored BIOS IRQ0. The presentation programs also need DOS to reuse freed allocations. The suite checks all six opening files, the ending through END_S12.DAT and the loss transition through GAMEOVER.DAT back to the opening and KI.

The regular Release build also passed `--verify`. The recorded frame hashes for all 48 extended scenarios matched the coverage build.

### Reproducing the campaign cases

[The campaign tests](../tests/campaigns.py) start from a first-chapter Cao Cao save written by KI. A 720-second replay reaches January 197 and a second campaign runs for 600 seconds in chapter four. A shorter run saves on May 19, 196 with opposing armies near Yi. All prepared variants load through NO and slot one. The tests preserve the other three slots and check that loading and playing do not rewrite the file.

- Faction records begin at 0080h, cities at 08C0h, armies at 22C0h and officers at 42C0h. The selected faction's record offset and index are at 0Dh and 0Fh. The diplomacy cases vary envoy assignments, directional relations and pending orders in the save tail. They exercise both answers to incoming proposals.
- The siege cases change the movement countdown and the manual command flag tested at `1400:4ED7`. Moving Zhang He's garrison one row north with its corresponding occupancy pointer produces a field encounter. Changing the two commanders' attributes used by `1400:A34F` exercises the duel from both sides. A separate replay selects the garrison on the map and directs it toward Zhuo.
- The loss fixture leaves faction 11 with one city and a weak garrison. KI exits with code 1 after the check at `1400:4FE5`. The tests compare frame hashes for defeat, a duel, tactical play, map orders, lists and a custom ruler. The victory case uses the paired counter fixture described above.

### Remaining limits

Of the 1,904 blocks missed in gameplay, 833 belong to YNFONT and LOGO. Their runtime, device and error branches run before a save can be loaded. Another 112 belong to the shell, resident services and presentation programs. Save data cannot directly select the interrupt timing, file failures or presentation branches in these modules.

The remaining 959 KI blocks include scripted event conditions around `1400:3220`, menu and order combinations near `1400:5AA2` and `1400:67E6`, tactical decisions and drawing variants such as `1400:EDFE`. The save stores the strategic state. It does not capture active menus, individual battle frames or the exact sequence of AI and random decisions. The long runs and paired saves did not yield reliable inputs for those remaining combinations. All remain in the denominator. DOS comparisons check individual blocks and successors. A full uninterrupted conquest, every branch of diplomacy and combat, physical input and sound hardware, other revisions and other platforms remain untested.
