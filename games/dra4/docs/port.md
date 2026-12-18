# Dragon Knight 4 port notes

## Revision and launch

The tested installation is the March 1996 Traditional Chinese DOS release. The generator checks the SHA-256 digests before interpreting any addresses.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `DRA4.COM` | 535 | `beba2061eaaa0934712f911d2ebc1565009e3ba2691f9c3811424298de0004db` |
| `DRA4.EXE` | 40,410 | `882f50aa773a21a9faeb4d9496b60cb4fac106823783200011faf101bb32737a` |

`PLAY.BAT` runs `dra4 start.mes H x C`. The two preceding commands are commented out. DOS selects the COM file, which prepares the argument string, attempts to start the absent optional logo program and runs the EXE. The port follows this path, including the launcher's wait for a key or BIOS ticks. The resources are read beside the native executable. Only the five pairs of `FLAG0` through `FLAG4` and `UNIT0.DAT` through `UNIT4.DAT` are writable.

The two modules contain 13,292 translated instructions. The COM starts at `0200:0100`. The EXEPACK image loads at segment `0300` and starts at `8AC4:0000` with stack `0300:0800`. The reference test runs the DOS unpacker and compares the entry, stack and all 606,416 relocated bytes with pcrecomp's output.

The resident launcher intercepts the first DOS query for INT 1Ch. For discovery, the generator runs the handler at `0200:01C6` on a scratch image and discards the artificial interrupt frame. At runtime the compiled handler makes the changes itself and chains to the saved DOS vector. Both modules execute as native code. The game interprets its own MES resources. Unicorn runs only during generation and reference tests.

## Dispatch and host services

The generator supplies the MES, expression, unit, movement and sound tables as well as the installed interrupt handlers. The twelfth movement pointer is null. The following nonzero pointer is a separate root. The linked TCSND1 timer drives music through the game's own FM event handler. The host supplies EMS and one 240 KiB XMS allocation for the font engine. INT 10h with AX set to 1800h enters the game's font handler.

The direction dispatch at `8AC4:A194` compares AX with 7 using a sign-extended byte operand. The [pcrecomp change](https://github.com/soarqin/pcrecomp/commit/8261438e09fcf775f829ce8d4b27631728bb4b76) extends `ax_switch_count` to recognize this form before a doubled index. The port now obtains all eight targets from `bx_switch_targets`. The block inventory matched the initial explicit table byte for byte. The synthetic tests cover both guard branches, bounds 0 and 127, negative operands, the wrong register, a truncated guard and an invalid default destination.

The launcher hook, interrupt locations, XMS call sites and unguarded data tables depend on this release. They stay in the game directory. The shared host lets a port handle a guest interrupt before its built-in services. Only this port opts into that hook.

## Saves and replays

Every test starts from a private copy. The five notebook slots use a 3,072-byte flag record and a 14,000-byte unit file. A zero-terminated script name occupies the first 32 bytes of the flag record. Packed four-bit flags start at `0020h`, and little-endian script variables start at `0420h`. The two files have no additional checksum field. The tests identify the supplied first notebook by the two digests in [verify.py](../tests/verify.py). A different or missing pair skips the notebook cases and changes the coverage figures.

- The opening test starts a new game and advances to Sonia. The first notebook loads Yuri. Tests click either side of the system menu boundary at x = 247 and 248, reload from the menu, navigate inside and outside the inn, and check the interrupt vectors after quitting.
- The inn tests change only byte 43 of the first unit file before loading. Using two strength seeds with starting values 252, 253 and 254 must produce 254, 255 and 255. The tests compare the full saved unit file, the seed inventory and the selected slot against DOS results, then reopen the fourth notebook in a fresh process.
- The DOS interpreter leaves ES pointing at the unit buffer after printing the new stat. The following text clear can briefly blank the display. At the cap, its width is `FF4Ah` bytes. The reference test checks the original command sequence and compares the clear dimensions with the native trace. The port preserves that behaviour.
- The second battle fixture follows the transition in `YURI.MES` at `7345h` through `7541h`. It selects `STAGE02.MES`, sets flag 125, clears flags 10 through 99 and the town resume flag, and sets A to 1 and N to 0. The game loads the notebook through its usual menu. Replays check automatic deployment, a cavalry attack across the bridge, three enemy encounters, the return to the map and surrender.
- Three more battle notebooks retain the same party and battle flags. The stage and map pairs come from `RON.MES` at `9275h`, `DIN.MES` at `8F13h` and `LYM_BR.MES` at `39B8h`. Stage 6 returns to map 5 after four encounters. Stage 13 loads map 12 and plays `M12.M`. Stage 31 returns to map 15 after one encounter. The tests check frame hashes, music files and the number of battle and map script loads.
- Separate notebooks follow the transitions at `STAGE10N.MES:0615h` and `STAGE31N.MES:0DC1h`. The first checks both loads of `DRG.MAP`. The second advances from `LYM_CR.MES` through `END1.MES`, `END2.MES` and `END3.MES` to the final `TOBE.GP4` frame. These cases start after the battle and do not verify the preceding victory.
- One keyboard sequence presses Up, Down, Left, Right, Escape and Enter. In Yuri it follows a walk south from the inn. In stage 2 it exercises the four direction handlers at `8AC4:07F1` through `8AC4:088A` after deployment.
- [Nine walks](../tests/routes.py) combine mouse buttons, direction changes and diagonal movement. Five start in the original Yuri notebook. Four load the post-battle maps for stages 10, 11, 18 and 26. Each checks the map load and final frame.
- Three notebooks follow calls from `BRE.MES:8722h`, `RABI.MES:75E4h` and `LYM_AR.MES:3039h`. The Bre test checks the return from `BRE_H1.MES` to the town map and its movement file. The other tests check the return to Rabi and the transition into stage 31.
- For stage 2, unit 33 has order 2 at (1, 6) or (1, 7). [The DOS reference](../tests/reference.py) runs the map conversion at `8AC4:8F3B` and target search at `8AC4:9870`. Both find the fort at (1, 7). Only the second starts on the fort and switches to a new search. The native replays check the two branches, the final frame and three versus four encounters.
- Flag 114 recruits unit 18 at `STAGE04N.MES:68CBh` and `STAGE05N.MES:6D25h`. Clearing flags 123, 125 and 136 puts the original unit in the fourth deployment slot. Selecting its own cell without attacking calls `8AC4:9BE9`. Stage 4 finds no eligible terrain next to (3, 3). Stage 5 finds terrain 12 at (6, 3) next to (5, 3) and takes `8AC4:9C65`. Both tests check the frames before and after the command.
- Four stage 2 notebooks change attack at byte 43 of one unit record. Raising unit 7 from 40 to 41 takes the low-strength branch at `8AC4:988F` with four encounters in both runs. Raising unit 33 from 67 to 68 caps an odd-numbered flag at 15 at `8AC4:0555`. The last two frames match, so the coverage build also checks the hit bit on each side of both thresholds.
- One special replay withholds `SELWAKU.GP4` from a copy. A valid save cannot trigger a missing installation file. The test waits for the prompt, acknowledges it and checks both exits and the restored DOS vector. The desktop build uses a message box for the DOS text prompt.

## Coverage

Run the [coverage build](../../../docs/build.md#guest-block-coverage) on Windows x64 with the original directory and first notebook.

```powershell
$env:UV_PROJECT_ENVIRONMENT = ".work/venv-windows"
$game = Read-Host "Original DRA4 directory"
uv run --locked build.py dra4 --game "$game" --verify --coverage
```

The title and notebook baseline reached 1,256 blocks (36.84%). The first ten normal replays reached 2,238 (65.65%). Four more replays added town routes, a reload, continuous keyboard movement and player-initiated combat, bringing the total to 2,560 (75.10%).

An exploratory pass loaded all 31 stage scripts and their post-battle destinations through the notebook menu. Five retained replays added 62 blocks, bringing the total to 2,622 (76.91%). The stage 6 replay exercises the map search at `8AC4:968C`. The two keyboard routes added another 33 blocks, including ten in the town movement routines.

The next survey varied routes through all 31 post-battle destinations, dialogue inputs, unit orders, attack and defence, deployment and map commands. Of 1,439 trials, one requested a missing resource and was discarded. The 20 retained menu replays reproduce all 88 new blocks found across the other 1,438 trials. The nine walks add 35, the three story transitions add 22, the two fort orders add 12, the two terrain searches add 17 and the four attack cases add two. Only the retained cases count toward gameplay.

| Module | Gameplay | Special | DOS comparisons | Union | Eligible |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0 · DRA4.COM | 28 | 28 | 28 | 28 | 28 |
| 1 · DRA4.EXE | 2,715 | 1,057 | 3,381 | 3,381 | 3,381 |
| Total | 2,743 | 1,085 | 3,409 | 3,409 | 3,409 |

The 41 normal replays cover **80.46%**. The special replay adds five distinct file-error blocks at `8AC4:6BDB` through `8AC4:6BF5`. The compiled dispatchers match the DOS instructions over 1,381 short paths and 10,770 block visits. Counting each block once gives **100%** combined coverage with no exclusions. The path tests use controlled initial states and compare registers, defined flags and memory separately from gameplay.

### Remaining gameplay gaps

The 666 blocks outside gameplay comprise 530 in `8AC4`, 46 in `9567` and 90 in `95A3`. The following checks found no further practical notebook routes for this release.

- **Launch and sound.** The stock command line fixes the sound configuration and disables the End-key handler at `8AC4:6EC0` before the notebook menu. Changing the notebook cannot select the other output drivers. The remaining `95A3` blocks also include sound events whose triggers are unknown.
- **Script commands and palette.** A byte scan of all 183 MES files found no literal `04 1A`, `04 20` or `04 25` command. The literal effect requests for command `19` use 0, 1 and 6. None selects 2 (`19 32 03`), which leads to the `9567` palette routines through `8AC4:12E4`.
- **Town movement.** The call at `YURI.MES:2574h` requires N to equal FFFFh to reach `8AC4:889B`. The script first sets N to 0 or 2 according to flag 127. For each flag setting, starting N at 0, 1, 2 or FFFFh gave identical frames and no new blocks. The fallback at `8AC4:A466` needs a bit that the mouse route clears. Its setters at `8182h` and `8B92h` belong to scripted movement and map operation 30. The 68 C5 movement tables contain no motion codes 8 through 13, and the scripts contain no literal request for operation 30.
- **Battles.** Every one of the 16 map files has one fort of each type, leaving the failed search at `8AC4:9A02` untested. All 31 battle scripts clear flags 1001 and 1003 during setup. Changing those flags before loading stages 2, 6, 13 and 31 did not enable the map operations at `8AC4:8E89` and `8AC4:8EDF`. The AI searches at `8AC4:98E0` and `8AC4:995D` require the player side to use automatic targeting. In the tested battles only the opposing side used it.

The scans cannot rule out computed arguments or untested event sequences. All uncertain blocks remain eligible. See `uncovered.md`, `summary.csv`, `blocks.tsv` and `paths.tsv` in the reported coverage directory for exact addresses and path evidence. The notebooks skip intervening campaign play. Other story branches, alternate sound configurations and other platforms remain unverified.
