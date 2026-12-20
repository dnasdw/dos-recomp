# Running Richman 3

## Controls and files

Press Enter at the city skyline to leave the Softstar splash. Use the mouse to choose a mode, select a character and confirm with **OK**. In local multiplayer, choose a map first and select the human players in turn order. On the board, click **GO** to roll. The **PC** menu at the upper right includes computer control, save, load, audio settings, speed and exit. F11 or Alt+Enter toggles full screen.

Keep the resources beside the executable. The game can write `SETUP.DAT` and `1.SAV` through `6.SAV` there. Each save in this revision is 21,786 bytes. Asset staging omits saved games. Back up any existing saves before using a slot.

## Supported revision

The generator checks the SHA-256 digest of `RICH3.DAT` against `be14be5baba6123922952e5f1b649491cd544fc1a3a03b38a25bb881e41d189e`. Other releases can have different code addresses and file layouts.

The supplied `PLAY.BAT` sets up drive A:, starts the mouse driver, runs `SS.EXE` and invokes `RICH3.EXE`. The launcher starts `CDROM.SIM` and `RICH3.DAT`. The desktop executable runs the unpacked SS first. Its BASIC RUN statement reads the original RICH3.EXE header, so asset staging includes that file and SS.PCX. The host maps A: to the asset folder and supplies the launcher's MSCDEX responses. The original mouse and virtual CD utilities are unnecessary.

During generation, Unicorn runs the PKLITE stub at load segment `0500h`. The generator reads its relocation groups and stops before the QuickBASIC entry at `2E15:042C`. pcrecomp translates the six BASIC modules, runtime, MSEM87 software floating-point routines and drivers into C. At runtime the original interrupt handlers execute as compiled blocks. The host supplies an 8 MiB XMS arena and supports DMA from the locked speech buffer. The game programs VGA mode 0Eh for 400 lines and alternates between two 32,000-byte pages in each plane.

The generator passes the unpacker's relocation sites to pcrecomp to find DGROUP callbacks and direct far calls in the six BASIC modules. It supplies the module boundaries, the inline `ON ... GOTO` table layout and the interrupt roots. With `emu87_ints=True`, pcrecomp leaves the saved IP at the first operand byte for the linked MSEM87 handler. The next compiled block begins after the operands.

## Verification

- `--test` stages assets in a new directory, sets FM and Sound Blaster options in that copy, checks the title, player selection and Taipei board frames, then replays Alt+Tab press and release scan codes before saving with the mouse.
- `--verify` also compares the signed long comparison routine at `2A7E:0095` with the DOS instructions in Unicorn for 100 pairs. It checks the returned flags and stack pointer.
- The purchase replay buys land for 1,600, advances through the computer turns, and checks January 2, cash of 98,400 and savings of 100,700. A fresh process reloads slot two and must reproduce the same board frame. Paired copies of slot one check the purchase prompt at 1,599 and 1,600 cash.
- Reload copies of the Sunday and Monday saves at road position 30. The quote screen shows the closure on January 1 and prices on January 2. Other checks open holdings, the balance sheet, the card and item list, the remote die selector and the robot animation.
- On Monday choose 1 or 4 on the remote die before rolling. Check the property prompt on the first route. On the second, buy a Stop card, verify the drop from 100 points to 80 and leave the shop. Both replays preserve the source slot.
- The card shop test saves the next turn in slot four. Eleven variants exchange the Stop card with a card in the deck. Each replay checks the first card in the menu and the resulting board or stock panel. The slot must stay unchanged.
- Further replays open the Taiwan and mainland boards with two local players, check DMA playback under computer control and verify clean exit from the title.

Nine replays load Monday in slot three and roll one with the remote die.
Each checks the unchanged input and Tuesday's result in slot four.

- At the bank, withdraw or deposit the full balance. After depositing,
  borrow 0, 7 or 100,000. Check cash, deposits and outstanding debt.
- Subscribe to 1,000 shares at 13 and verify the holding, unit price and
  cash balance of 85,400.
- Select Taipei, Gongguan or Wanhua at the station and check the resulting
  road ID of 24, 28 or 8 respectively.

Three more card replays continue through target selection and the next
turn. The [checkpoint tests](../tests/checkpoints.py) reuse the saves
made by the purchase, bank, stock and card replays. Each worker stages a
separate copy, loads slot three through the title menu and checks that
the game leaves the input unchanged. It archives the writable files
before starting another process.

- Repay 0, 7 or 100,000 from cash or deposits. Check the next day's balances
  and principal. Sell 7 or all 1,000 shares, buy more or select an empty
  holding. Selling all the shares raises cash from 85,400 to 102,300 and
  clears the quantity and cost in the live portfolio at save offset `2A74h`.
- Exchange cash and points, edit amounts on the keypad and try all eight
  shop purchases. At 149 points the car purchase fails. At 150 it leaves
  zero points and raises the dice count from one to three. Reload the six
  equipment purchases and check the inventory and subsequent board frames.
- Use the map, cancel menus with the right mouse button, select card
  targets, open a land auction and follow a court case to January 5.
  Sixteen chance replays swap two complete records in the saved draw pile
  at `538Ah`, then use a remote die to land on the same square.

#### Credit statements and the DOS calendar

Apply for a card at the bank. Keep the sum of available credit and debt
at 100,000 in each prepared save. With 1,600 outstanding, the statement
shows 800 due. After the 4,000 payment on the road, deposits of 799, 800
and 801 leave debts of 801, 800 and 800 respectively. Check the statement
frame and the next save. On January 3 the same turn leaves the debt intact.

The DOS date routine at `1AC5:0033` calls `1AC5:EEE5` to set the length
of February. In 1995 the local day count stays zero, so January 31 advances
directly to March 1. The suite checks six date transitions against the
original instructions in Unicorn and checks the same dates and weekdays
in native saves. The cases include New Year's Eve, January 31 in both
1995 and 1996, February 28 and leap day in 1996.

### Extended replay coverage

#### Longer Windows x64 replays

All four players start with 100,000 each in cash and deposits. The tests retain the 1,080-second checkpoint, compare the final board and verify 106, 114 and 115 date-file reads respectively. Expected optional movie probes remain in order. The installation still has no PVS streams to exercise the movie paths.

The 187 normal replays reached **12,615 of 18,490 eligible blocks (68.23%)**, up 108 from 12,507. There were no special entries. The DOS comparisons covered all 18,490 eligible blocks. The union was 100%. Exclusions remained at 30.

Save-based verification is **Complete**. Both builds passed the [long replay survey](../../../docs/build.md#long-replay-survey) checks.

#### Windows x64 follow-up

SS.EXE expands with pcrecomp’s EXEPACK loader and enters at 05CA:032C. The VGA probe selects SCREEN 8. The supplied copy has no SS16.PVS or MARK.PVS, so the game takes its own SS.PCX and MUSIC.MKF path. The replay checks the skyline, presses Enter and verifies RUN of RICH3.EXE before the title, board and save checks. The host clears XMS allocations between programs. SS contributes 1,782 of 3,982 eligible blocks, while RICH3.DAT retains 10,725 of 14,508. Unvisited SS blocks include 0500:0137 and 0744:2C5B. Missing video streams, unused screen modes and hardware arithmetic have no normal route in this installation.

The 187 normal replays reached **12,507 of 18,490 eligible blocks (67.64%)**. There were no special entries. The suite compared all 18,490 eligible blocks using 8,381 DOS paths. The union was 100%. The inventory excludes 15 hardware-only x87 blocks in each program.

Save-based verification is **Complete** for this revision. The [verification runs](../../../docs/build.md#startup-and-save-survey) used fresh copies with and without counters.

#### Previous results

With `--verify --coverage`, the suite also loads eight road positions and
runs three 12-minute computer-controlled matches. The reference assets have
`DATE.BLK` SHA-256 `71e82558769cd1004fca8b0c77de45c190be71d524d2da2582d3411603df1b3c`.
A second resource set with the same executable produces different events.

Another 22 computer-controlled games run for up to 18 minutes of game
time each. Seven start from unedited character saves and one from Monday's
purchase save. The others use local games saved on the Taipei, Taiwan
and mainland boards. Change the second controller to computer control,
vary starting cash and deposits, then set speed and computer control
through the board menu. Check the number of `DATE.BLK` reads, the exact
sequence of missing optional PVS files and the final frame. Victories
probe `PASS1-1.PVS`, `PASS2-1.PVS` and `PASS3-1.PVS` on the three boards.
The Taipei and Taiwan loss cases return to the title. Regular `--verify`
keeps one Taiwan victory alongside the shorter checkpoint tests. With
coverage disabled, the input scripts, captured frames and save files
from all 107 shared checkpoint cases matched byte for byte.

The Windows x64 suite reached 10,725 of 14,508 eligible blocks (73.92%)
in 187 gameplay replays. The 135 added replays retained all 8,814 baseline
hits and added 1,911 blocks. No replay uses a special entry. Separately,
6,888 DOS comparison paths covered all 14,508 blocks in 65,092 visits.
The union is 14,508 of 14,508 (100%). The only exclusions are the same
15 x87-only MSEM87 entries because the BIOS reports no coprocessor.
The comparisons exercise the linked MSEM87 interrupt handlers and check
that bit 1 of the saved FLAGS word stays set after arithmetic. Both the
game and the compiled path tests enter these vectors through pcrecomp's
`cpu_interrupt16`. The DOS reference builds the frame independently.

**Save-based verification is complete for this revision.** The retained
tests cover every additional block observed in 661 exploratory runs.
These included both directions at 95 road squares, 40 distinct chance
records, all 26 card IDs, low balances, different player lineups and
extended computer turns. The exploratory runs do not count toward the
published replay total.

The [coverage report](../../../docs/build.md#guest-block-coverage) still
lists 3,783 gameplay gaps in module 0. Of these, 2,070 are in the runtime
and drivers, including 887 at `2A7E` and 550 at `3013`. The six BASIC
segments account for 1,713. The largest groups are `0500` (666), `1AC5`
(631) and `14A6` (272). For example, the calls to `0500:1661` and
`0500:68DA` depend on an active selection and the result of a target
lookup. The saved board alone cannot restore those transient states.
The tested positions, targets and event orders exhausted the repeatable
routes found in this pass. The remaining blocks stay in the denominator.

Untested scenarios include other combinations of player decisions and
event chains, playback of the absent PVS movies, other resource sets,
audio fidelity and platforms beyond Windows x64. Frame hashes check for
native regressions. The DOS routine comparisons are independent checks
of specific behavior.
