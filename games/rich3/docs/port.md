# Running Richman 3

## Controls and files

Use the mouse to choose a mode, select a character and confirm with **OK**. In local multiplayer, choose a map first and select the human players in turn order. On the board, click **GO** to roll. The **PC** menu at the upper right includes computer control, save, load, audio settings, speed and exit. F11 or Alt+Enter toggles full screen.

Keep the resources beside the executable. The game can write `SETUP.DAT` and `1.SAV` through `6.SAV` there. Each save in this revision is 21,786 bytes. Asset staging omits saved games. Back up any existing saves before using a slot.

## Supported revision

The generator checks the SHA-256 digest of `RICH3.DAT` against `be14be5baba6123922952e5f1b649491cd544fc1a3a03b38a25bb881e41d189e`. Other releases can have different code addresses and file layouts.

The supplied `PLAY.BAT` sets up drive A:, starts the mouse driver, runs `SS.EXE` and invokes `RICH3.EXE`. The launcher starts `CDROM.SIM` and `RICH3.DAT`. The desktop executable starts at the unpacked game's entry point. The host maps A: to the asset folder and supplies the launcher's MSCDEX responses. The separate splash program and DOS utilities are omitted.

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
turn. Together these twelve routes add 166 gameplay blocks, 86 at CS
0500h. Later loan repayments and sales of the new holding remain open.

These tests cover selected paths. Full matches, every card and event, all combinations of players, audio fidelity and platforms beyond Windows x64 remain unverified.

### Extended replay coverage

With `--verify --coverage`, the suite also loads eight road positions and
runs three 12-minute computer-controlled matches. The reference assets have
`DATE.BLK` SHA-256 `71e82558769cd1004fca8b0c77de45c190be71d524d2da2582d3411603df1b3c`.
The tests check the precise missing PVS probes and the resulting board frames.
A second resource set with the same executable produces different events.

The 52 Windows x64 gameplay replays reached 8,814 of 14,508 blocks (60.75%).
Another 6,888 DOS comparison paths brought the union to 14,508 (100%).
The count excludes 15 x87-only entries in MSEM87 because the BIOS reports
no coprocessor. The comparisons exercise the linked MSEM87 interrupt handlers
and check that bit 1 of the saved FLAGS word stays set after arithmetic.
The [coverage report](../../../docs/build.md#guest-block-coverage) lists
individual addresses for this build.
