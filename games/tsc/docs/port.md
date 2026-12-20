# The Supreme Corporation

## Original installation

`TSC.BAT` runs VESA_A, T-TIME, INTRO 0 and MAIN, in that order. The desktop port plays the publisher animation, runs the translated INTRO with argument `0`, then starts MAIN. The VESA utility, installer, DOS extender and alternate MAINX.EXE are outside the translated program.

The supplied Traditional Chinese MAIN.EXE reports version 2.16. It is 290,313 bytes with SHA-256 `a91ebac08baff916605fd8c9e174134f0590aa6f919b3e4c66c5e0545ecf163c`. The generator checks the digest before interpreting any offsets. Keep the original fonts, tables, sound driver, configuration, art, text and data files beside the executable. The supplied SCORP.INI selects VESA 101h and Sound Blaster audio.

## Controls and saves

- A key or mouse click dismisses the T-TIME animation. Let INTRO finish to reach the game.
- At the manual prompt use the number row to enter six digits. The menu accepts mouse clicks. Choose the first line for a new company, the second for a saved company or the third to return to DOS.
- The clock starts paused. Press P to toggle it. When running, the upper left corner shows the date and cash. Open the globe and select a city marker for local construction. Right-click inside a window to close it. C cancels site selection.
- Open the disk icon for the secretary. The second and third commands load and save. Choose a numbered row. Use the masks icon and the first choice to quit. F11 and Alt+Enter toggle full screen.
- The five 20-byte records in SAVE.LOG index seven files per slot. Keep CITYS, TOWERS, MAPS, NODES, DESIGNS, PLAYER and NPCS together with their matching numeric suffix. Unsuffixed files hold the active game. The .0 originals are read-only templates. The port also permits the game's ~Screen, ~Temp and ~Expr scratch files.
- The tests stage resources with a blank index. They create the saves through the menus and run every cold load in an isolated directory.

## Translation and host

The LE header is at file offset 2A50h. pcrecomp relocates the code to 00400000h and the data to 00440000h. Entry is 0042C0E0h and initial ESP is 004EC620h. The [generator](../generate.py) lifts 62,473 instructions from MAIN and 8,227 from INTRO. Compiled pages select the next block by linear guest address. An unknown destination stops with the address, caller and ESP.

Relocations, stores, callback immediates and the 256 INT/RET stubs at 0042F01Ch supply roots. The extra procedure list covers optimized routines and isolated tails. The gap audit through 0042748Eh (exclusive) accepts padding and checked switch tables. At 00434C4Bh a CALL supplies the address of a powers-of-ten table to POP EDI / RET. The table is data. The bank dialog needs the floating-point formatting callback at 004306A4h.

MAIN and INTRO program CRTC register 13h at 00427800h and 00501C60h respectively. The host mirrors the resulting 1,024-byte pitch through VBE function 4F06h for the 640 by 480 visible area. The original code reads the BIOS keyboard ring at 041Ah and 041Ch. INT 1Ch at 004274D0h drives palette changes and the INT 33h callback at 0042A1DCh handles mouse events. The shared audio mixer handles DSP and DMA commands. The INT 66h adapter plays the XMIDI data passed by the game's MUSDRV.386 wrappers. Output levels are applied immediately. Audio tests verify activity. Physical speaker output and exact hardware fade timing remain untested.

## Verification

Run `.\build.cmd tsc --game "D:\DOS\TSC" --verify --coverage` for the [replays](../tests/verify.py) and [x86 comparisons](../tests/paths.py). Repeat with `--verify` for the desktop binary without counters. The reference runner uses Unicorn only in tests. Each case starts the compiled block and x86 block with matching memory and registers, then compares the hit index, successor, general registers, defined flags, writes and interrupt and port events. Floating-point state is observed through its effects on those outputs. RETF fixtures use flat selectors. The logarithm in the formatter receives a positive operand. The overflow flag after ROL by 16 is undefined.

The [campaign](../tests/campaign.py) first opens the 1998/01 slot with 80,000,000 in capital. A blueprint with three machines and a factory in the selected city leaves 79,287,968. The suite saves this to the second slot and reopens its seven files in the first slot of separate copies. The unmodified empty factory and plot cost 673,632. Replays at one unit below, equal to and one above the price check the construction boundary.

Calendar variants edit the little-endian year and month at PLAYER offsets 6754 and 6758. The cash magnitude at 7002 and deficit counter at 7230 are independent. The slot label is kept in sync. The prepared loss starts just before a monthly check with a deficit counter of 13, paired with a counter of 12. For the prepared win, all three competitors have lost their research centers. The fixture clears the matching nine map tiles per center and updates each competitor's 60-city inventory and total at offset 252 in its 292-byte record. A companion save leaves a single center. These tests enter through the load menu, resume with P and check ending frames and normal exit. Neither route plays a whole campaign from scratch.

## Coverage

### Longer Windows x64 replays

The equipped factory save, research orders and December loan each run beyond their previous calendar checkpoints. Four additional frames per run sample the reports and economic changes. Extending the ordinary June route to the same limit added no blocks. The original balance, loan and menu checks remain in place.

The 76 normal replays reached **8,701 of 17,024 eligible blocks (51.11%)**, up 33 from 8,668. There were no special entries. The DOS comparisons covered all 17,024 eligible blocks. The union was 100%. No blocks were excluded.

Save-based verification is **Complete**. Both builds passed the [long replay survey](../../../docs/build.md#long-replay-survey) checks.

### Windows x64 follow-up

The host follows T-TIME.EXE’s five rotations and sliding captions with the original GSV palette and 32 ISV sprites. The delay loop uses an approximate millisecond schedule. T-TIME is a native presentation, outside the guest inventory. The translated INTRO starts at 00505DC4h and runs its palette interrupt at 00501930h. The suite checks the publisher picture, two illustrated scenes, music and the handoff after 2,748 retraces. INTRO reaches 1,149 of 2,220 blocks. MAIN reaches 7,519 of 14,804, up from 7,511 with the earlier direct launch. INTRO's unused routines and interrupt stubs, including 00500000h and 00507DB3h, remain eligible. Campaign saves load after the introduction, so they cannot change its arguments, sound driver or video mode.

Starting MAIN after INTRO changes mouse polling. The suite waits eight more retraces before opening the equipment and investment menus. It checks the same screen hashes as the earlier direct launch. Five more cold loads exercise research selections, factory size, the supply list and repayment of an active loan. Selecting the empty row leaves the loan outstanding. Selecting the first row and repaying clears it. The 69 campaign loads check 95 frames in addition to the startup, menu and file checks.

The 73 normal replays reached **8,668 of 17,024 eligible blocks (50.92%)**. There were no special entries. The suite compared all 17,024 eligible blocks using individual x86 reference fixtures. The union was 100%. No blocks were excluded.

Save-based verification is **Complete** for this revision. The [verification runs](../../../docs/build.md#startup-and-save-survey) used fresh copies with and without counters.

### Previous results

Save-based verification is **Complete** on Windows x64 for MAIN.EXE 2.16 at DOS Ports base revision `aab2e23dacad1e955a00335ba02755ae9b2e5252` with the unchanged pcrecomp pin `49c23867de677a25996ab5f921de4f1bc70ea10e`.

The 68 replays cover 7,511 of 14,804 eligible blocks (50.74%). There are no special entries or exclusions. The compiled-vs-x86 suite covers all 14,804, so the union is 14,804/14,804 (100%). Both the coverage and regular Release builds passed the same frame, audio, file and exit checks. The 159 captured frames, 66 final process traces and 38 save or index files matched byte for byte. The local comparison is recorded in `.work/tsc/baseline-vs-desktop.json`. The ordered inventory, per-run bitmaps, probes.tsv, summary.csv and uncovered.md are in `.work/tsc/coverage-ct4ktddl/` on the verification host. The last two additions check a negative balance written as -0 in slot two and the effect of running through June 1998. The final suite reproduced the union of the exploratory runs against this block inventory.

### Gameplay gaps in the earlier MAIN-only survey

The table uses half-open address ranges. It counts every block missing from normal starts and menu loads, including blocks covered separately by the reference tests.

| Range | Unvisited | Survey and remaining conditions |
| --- | ---: | --- |
| 400000–407000 | 834 | Startup, production data and initial economy. Title and in-game exits, new games, empty plots, factory designs, loans and equipment changes were tried. Several additional optimized entries such as 4004B8 have no direct caller or relocated reference. Saves resume after initialization. |
| 407000–40B800 | 712 | City processing and production. The equipped save ran into March and the starter company ran through June. Removing, replacing and reselling equipment covered changes in capacity and cash. The remaining paths depend on matching input, output, labor, technology and competing suppliers across multiple cities at a monthly update. Editing individual totals would leave the linked inventories inconsistent. |
| 40B800–40DB00 | 285 | Time, credit and endings. Year rollover, interest payments, near-zero capital and the 12/13 month deficit pair exercised the active schedule. The similar routine at 40C694 has no direct caller or relocated reference. Other branches require simultaneous loan maturities, events and market conditions. |
| 40DB00–412C00 | 746 | Serialization, ranking and competitor decisions. The survey varied the year up to 2034, treasury around three billion, rival funds from 1 to 200,000,001 and the last research center. The remaining decisions depend on the selected rival, city, random draws and outstanding negotiations. The files do not preserve the random sequence or an open offer dialog. |
| 412C00–41DC00 | 1063 | Event handlers. The survey opened map layers, factories, research, accounting reports, routing, arbitration and commodity pages. It changed equipment, accepted and cancelled transactions, and checked the site cost at three adjacent balances. More complex transfers require a particular live network, inventory and destination. Saves do not preserve an in-progress selection, mouse capture or window stack. |
| 41DC00–422900 | 453 | Window callbacks, moving, scrolling and drawing. Construction, factory lists, equipment details, reports and right-click dismissal exercised ordinary window stacking. Remaining branches depend on exact clipping, drag edges, focus order and callback timing, none of which is in a slot. |
| 422900–427490 | 908 | Control, text entry and alternate startup routines. The supplied image goes from 423F62 to 423FE0. The other prompt implementation at 424734 and text helpers such as 42643C have no direct caller or relocated reference. The supplied directory also lacks PHONETIC.TAB and CHANGJEI.TAB. |
| 427490–42BBF6 | 129 | VESA, mouse and audio wrappers. SCORP.INI selects the BIOS VESA path, Sound Blaster and MUSDRV.386. Alternate SVGA drivers, probe failures and exceptional file and device paths require another hardware configuration or deliberately missing resources. |
| 42BBF6–434D71 | 2163 | Watcom runtime and interrupt stubs. Finance dialogs exercise floating-point formatting. Other conversions, exception dispatch, unrequested interrupts and host failures depend on library arguments or faults outside the saved company data. |

The survey does not establish every possible trading network, random event, full-length campaign, alternate sound card or other platform. No block was removed from the denominator on the basis of missing references.
