# Amaranth KH

## Playing

Click **GO** on the initial display panel to start the opening film. The title screen starts with New Game selected. Use Left and Right to choose New Game, Continue or Exit and Enter to confirm. For Continue, click the number of a populated slot. Keyboard movement and relative mouse movement also change the selection. Moving the mouse over a label does not necessarily select that label.

Use the arrow keys and Enter on the map. Shift changes the step size. Right-click or press Esc to open the system menu. Left-click entries to view the map and objectives, change settings, save, end the current turn or return to the title. To move a panel, click the title strip and click again to place it. Select Exit at the title and acknowledge the final screen to close the game.

Desktop saves are the six original `GAME1.DAT` through `GAME6.DAT` files beside the executable. Use a separate copy for playing if you want to keep the originals. The host accepts only these six names for writes. The original game supplies the save dialog and overwrites the selected slot. The menu uses local modification dates during play and a fixed date during tests.

## Original installation

`PLAY.COM` launches `KH.EXE`. The latter sets up the resident table and audio driver, runs the display setup, delegates interludes to `SAD.EXE`, runs `AMYA.EXE` and calls `KH_TERM.EXE`. The desktop host handles this sequence directly. It starts the translated SAD player after KH_INIT and again after a victorious return from AMYA. Normal quits and aborts go straight to KH_TERM. Standalone DOS setup tools remain external.

The generator checks SHA-256 before applying offsets. It uses these files from the supplied edition.

| File | SHA-256 |
| --- | --- |
| SFMDRV.COM | `a83797b8a186f747ee9b79c0987c4f498f3dfd7313b529fb5bee92d8a72e5d4a` |
| SETTCB.EXE | `965d14bf449e69b6c78fe1ee376f77b2b38eef9873f026758e4c31c6d9b48b88` |
| KH_INIT.EXE | `3aadd9107eeb60f1295c7f62f0113c7b8b106b86d04d4f38b1b09394ad44b870` |
| AMYA.EXE | `140b1039005b671a794cfb4978f7226c0c01c4d52f537b2ebb10d14fe7947fde` |
| SAD.EXE | `ad48b503cafa3983f11e32b166aa676725ec7d27231cb4643d9cdaebdf432850` |
| KH_TERM.EXE | `504bf44ca9e507244e37c5fe361c0d556633211dced95f28be61de5304b80836` |

The .JSN files are different revisions and are unused. Keep KHOPEN.CMD and KHEND.CMD with the game. The remaining runtime data come from the CGA images, BND archives, CFONT.FNT and DAT files. Keep the original installation intact for rebuilding. The tests use the supplied first-turn GAME1, the populated slots and CHEC02OK through CHEC22OK plus CHECEND. If these saves change, restore the test copies before reproducing frame hashes.

## Translation and host

- Image 0 runs SFMDRV.COM at 0200:0100. The host seeds the table from SETTCB's template at image offset 0222h and publishes it at 0170:0000 via vector 52h. DOS function 55h lets the driver split off the temporary PSP at 0637h. The resident interrupt, timer and DSP entry points are 010Ah, 0158h and 1AA1h.
- Images 1 through 3 share a load segment of 0700h and enter at 0859:1B9C, 1DF1:4197 and 0826:1205. The loader relocates each MZ image once. The generator follows direct transfers and switch tables, includes registered callbacks, and recognizes Borland's BP-saving interrupt thunk. The executable dispatches compiled C blocks and has no instruction interpreter.
- The setup processor query at 0C58:0012 reports a real-mode 386. In the supplied main image both title selections at 0700:031D and 0700:035E leave an unmatched PUSH CS. Each shifts the return frame by a word on exit. The generated copy replaces each push with NOP. The DOS comparisons use the prepared images, including these three substitutions.
- The host supplies a 640 × 400 planar display, BIOS clock and keyboard, mouse motion and buttons. The font loader maps four EMS pages at a time, so the host rounds its 26-page allocation up to 28. INT 2Fh exposes XMS for the twelve 20 KiB SPCM samples. The driver plays FM through OPL and streams unsigned mono through DMA channel 1 and IRQ 7. The local adapter translates SB16 C6h requests into successive 256-byte DMA transfers. The guest interrupt handler refills the other half.
- Tests check FM activity, alternating DMA addresses and PCM output counts. They do not measure waveform fidelity or physical speaker output. Desktop timing uses the shared host clock, including a 70 Hz retrace and a simulated refresh bit on port 61h.

## Reproducing the checks

Run the following from the repository root on Windows x64. Each command uses fresh resource copies.

```powershell
.\build.cmd amakh --game "D:\DOS\AMAKH" --test
.\build.cmd amakh --game "D:\DOS\AMAKH" --verify --coverage
.\build.cmd amakh --game "D:\DOS\AMAKH" --verify
```

The smoke replay loads the first turn, saves into slot 6, leaves through the title and termination screens, then reopens slot 6 in a new process. Verification also tests creating a missing slot, cancelling an overwrite, moving windows and using Ctrl and Shift. All prepared saves enter via Continue. The 3,692-byte layout has episode and turn words at 0 and 2, a Troop marker at 006Ch and a PCmdr marker at 0CA2h. Records begin at 0072h. A troop has a 20-byte header and five 22-byte unit records. The fixtures preserve the other fields. The game accepts these records without a checksum.

The episode survey opens stages 2 through 22, checks the title cards and deployment or early events, and varies the episode 17 choice. A first-stage win uses turn 7 and three defeated troops from the following checkpoint. It checks the result panel, the new stage 2 save and the next title card. Reversing the HP advantage checks defeat. The prepared ending begins on **turn 11 of episode 22** in CHECEND, with the rider moved to (24, 3) and the boss reduced to one HP. The replay attacks east, advances the dialogue and checks AMYA exit code 128, TERM.CGA and normal termination. This survey does not play the whole campaign continuously.

## Coverage

### Longer Windows x64 replays

Five episode saves (2, 6, 14, 18 and 21) continued from the 176-second checkpoints to 390 seconds of campaign time, excluding KHOPEN. Two other runs started near an enemy in episode 1, varied the counterattack reply and repeated end-turn orders to 246 seconds. The continued orders eventually left the battle waiting for a selection. None of the seven runs added blocks. The retained suite and its previous Windows checks are unchanged.

The 72 normal replays reached **11,900 of 16,930 eligible blocks (70.29%)**. The count was unchanged. There were no special entries. The DOS comparisons covered all 16,930 eligible blocks. The union was 100%. No blocks were excluded.

Save-based verification is **Complete**. Both builds passed the [long replay survey](../../../docs/build.md#long-replay-survey) checks.

### Windows x64 follow-up

The generator expands SAD.EXE at build time and checks its entry at 0701:0000. Module 4 executes the original 93-command dispatch table, graphics, music and credits. The setup click starts KHOPEN, which plays for about 65 seconds. Campaign replays wait for the title before sending the next command. KH.EXE at 0128h tests the word at offset 2 in resident record 10 to decide whether to play KHEND. The host reads the same word at 0170:00B2. The ending test loads CHECEND with the rider moved next to the weakened boss, plays the fight, checks AMYA status 128 and follows KHEND into KH_TERM. It checks the court, credits, staff portraits and exit. Ordinary quits and the abort test bypass KHEND. The port uses the supplied sound setup. SAD reaches 1,472 of 2,738 blocks. The additional driver call at 0701:0036 and character handling at 0701:2112 remain untested with the supplied hardware settings and the two CMD files. Campaign saves cannot supply other script commands. Compared with the earlier sequence, SFMDRV reaches eight more blocks and KH_TERM reaches 21 fewer. Setup and AMYA retain their previous counts.

The 72 normal replays reached **11,900 of 16,930 eligible blocks (70.29%)**. There were no special entries. The suite compared all 16,930 eligible blocks using 6,658 DOS paths. The union was 100%. No blocks were excluded.

Save-based verification is **Complete** for this revision. The [verification runs](../../../docs/build.md#startup-and-save-survey) used fresh copies with and without counters.

### Previous results

Save-based verification is **Complete** on Windows x64 for the installation above. The baseline uses DOS Ports aab2e23dacad1e955a00335ba02755ae9b2e5252 with this port and unmodified pcrecomp 49c23867de677a25996ab5f921de4f1bc70ea10e. The final Release suites ran with and without counters in fresh directories. All 100 retained raw frames in 32 run directories per suite matched by SHA-256, including the first load, battle, results and ending. The local baseline is under `.work/amakh/coverage-6ts_fqyz/` with both logs, ordered inventory, replay bitmaps and DOS comparison reports.

| Image | Gameplay | DOS comparisons | Eligible |
| --- | ---: | ---: | ---: |
| SFMDRV | 696 | 1,196 | 1,196 |
| KH_INIT | 653 | 1,108 | 1,108 |
| AMYA | 8,315 | 10,774 | 10,774 |
| KH_TERM | 777 | 1,114 | 1,114 |
| Total | 10,441 | 14,192 | 14,192 |

The 71 normal launches covered 73.57% of generated blocks, with zero special entries and zero exclusions. The shared DOS checker visited 46,173 blocks over 5,586 paths. The union was 14,192 of 14,192 (100%). This denominator covers the four translated images only. Earlier surveys guided the added cases, including 0AAF combat, 10C0 menus, 17E9 enemy decisions, 147E scripts, 1682 episodes and 0200 sound.

### Remaining gameplay gaps

Addresses below use the loaded segments in this build. The retained `uncovered.md` lists individual misses. A path comparison checks a short sequence with controlled inputs. It cannot demonstrate that an entire unplayed scenario works.

| Area and examples | What the replays exercise and why gaps remain |
| --- | --- |
| SFMDRV, 0200:0214, 0F4D, 17A1, 1DF0, 4664 | The suite plays the score, sample effects and ending under a fixed BLASTER environment. Driver removal, alternate synthesis or sample formats, missing hardware and unused track commands require different hardware, command tails or music data. A save cannot select them. |
| Setup, 0700:0145, 0823:0059, 0859:0267 and 2D60 in image 1 | GO, CRT/LCD selection and the mouse use the supplied disk layout. Other paths cover missing resources, nonstandard driver or adapter state, alternate media and library errors. These occur before loading a save. |
| Startup, files and memory, 0700:04B3, 1466:0029, 1600:01F6, 1D7B:0033, 1DF1:38B7, 40ED and 2586:017F in image 2 | Empty slots, creation, overwrite, cancellation and a new process exercise normal file access. The installed files select the local disk branch. The EMS font allocation and XMS sample allocation succeed. Disk rotation, fallback memory managers, bad fonts, I/O failures and low-memory cleanup require another environment. |
| Shared Borland code and rendering, 0859:1749, 1DF1:2956, 343A, 4F2F, 6B2F and 0826:2CBA | The original art, text, menus and end screens exercise only some blit alignments and formatting conversions. A save cannot supply new bitmap formats, call signatures, runtime exceptions or stream modes. For instance, the floating-point formatting fallback has no matching campaign strings. |
| Input and windows, 0915:020F, 10C0:10BA, 1C4F:0061, 1C9C:03CD | The suite changes the display, battle options and window positions, inspects both armies, scrolls, and exercises modifiers, cancel, empty slots and user abort. The abort does not return to 0915:020F. Other paths depend on inactive controls, specific simultaneous button and focus states or control codes embedded in text. Repeating drags, alternate slot clicks and right-clicks largely revisited the same blocks. These transient states do not persist in a save. |
| Orders and battles, 09E6:07FB, 0AAF:1456, 374D, 42DE, 1040:056C and 1B76:0387 | One-point versus empty WP, injured units, recovery, deployment changes, targeting, spells, both counterattack answers, a loss and a win were exercised. Remaining decisions combine attack rolls, terrain, equipment, subordinate positions, damage and animation phase. Moving late opponents, changing boss HP and WP and varying the counterattack produced few additional paths. Saves precede the calculations and cannot resume within combat. |
| Enemy choices, 17E9:011D, 1194, 15FA, 2140 and 236C | The survey changes the distance to melee and ranged opponents, runs both early and final enemy turns and extends deployment into enemy phases on different maps. These searches depend on which candidates survive earlier filters and tie breaks. The temporary search lists and random draws are not serialized. Additional first-turn sweeps over the other maps largely repeated the same decisions. |
| Events and campaign, 147E:063E, 0F16, 1184 and 1682:0377 | All 22 numbered stages, both episode 17 choices, the stage 1 result and the prepared final victory are represented. Some event commands and alternate exits require past objective order, losses, trigger locations or script data absent from the supplied saves. Covering every combination would require reconstructing play histories or changing event scripts. Other endings and a continuous campaign remain unverified. |
| Termination, 0700:0074, 075A:0159, 07B6:0071 and 0826:169F in image 3 | Returning to the title, normal exit, user abort and successful completion reach the two shipped termination screens. Missing driver, alternate transient mouse states, runtime failure and unavailable media paths do not have separate save entry points. |

Only Windows x64 was tested. The suite uses deterministic desktop replays. Interactive timing, every possible battle outcome and other platforms remain unverified.
