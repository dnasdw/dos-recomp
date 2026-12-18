# Wo Long Zhuan port notes

## Revision and execution

The tested Traditional Chinese installation runs PLAY.BAT, START.BAT and then YNVSHELL.COM. The 67,099-byte KI.EXE has SHA-256 `fffeba985231cda4d636e93d10f598470b1f691d00275e4aa38e285893d43868`. [The generator](../generate.py) checks all nine programs before using version-specific tables. INSTALL.EXE is a separate installer. SHOW.O is read by LOGO.EXE.

Module 0 is the shell. Modules 1 through 4 are YNFONT, STR, YNSOUND and LOGO. Modules 5 through 8 are D7OPEN, KI, D7END and D7OVER. The shell branches on child exit codes. STR serves INT 15h using glyphs from END_S13.DAT and END_S14.DAT. YNSOUND takes INT 61h and programs IRQ0 with a 256-count divisor. The host checks interrupts ten times per millisecond. The game writes new targets into the resident timer chain and the two font calls in each presentation program. Its sort and battle code switches individual byte and word operations and short branches. The lifter selects among statically compiled variants, with the addresses and allowed encodings specified here.

## Controls and saves

Click the rightmost confirmation button on the first prompt. Right-click to skip the introduction. Choose YES, click a chapter date, select a ruler twice, then confirm. NO opens the load menu. Use the disk icon in the top bar for save and exit. The strategic map uses a moving 640 by 400 viewport starting 40 rows down in VGA mode 12h. Replays use DOS mouse coordinates.

Only SAVE.DAT is writable. Each of its four slots spans 56C0h bytes. The game writes the 3Bh-byte header, description, 5240h-byte world state and 400h-byte tail at offsets 0, 40h, 80h and 52C0h. KI at 1400:8CFF writes these regions without a checksum. Tests save in slot one and check the chapter label, date, remaining slots and a cold restart. A paired fixture varies the surviving faction counter at offset 3Ah between two and one. It isolates the daily check at 1400:1D0B and does not simulate a full conquest.

## Coverage

Windows x64, from fresh copies with `--verify --coverage`. The initial run through the first chapter hit 2,608 of 9,744 blocks (26.77%). The second batch added the other three chapters, saving and loading through the game menus, a longer campaign replay, the end sequence and normal exit. Gameplay reached 4,124 blocks (42.32%). No special entries or exclusions. Compiled DOS comparisons visited 9,744 blocks in 4,125 paths. The union covers 9,744 of 9,744 blocks (100%).

Save-based verification remains open. Remaining gaps include alternate CRT and file errors, opening scenes, campaign actions, tactical orders, other ending sequences and the defeat program. The failure transition can follow loss of the player's faction at 1400:4FE5. The reference paths check individual blocks and their successors, not a complete playthrough. Interactive hardware, other game revisions and other platforms remain untested.
