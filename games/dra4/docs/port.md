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
- One special replay withholds `SELWAKU.GP4` from a copy. A valid save cannot trigger a missing installation file. The test waits for the prompt, acknowledges it and checks both exits and the restored DOS vector. The desktop build uses a message box for the DOS text prompt.

## Coverage

Run the [coverage build](../../../docs/build.md#guest-block-coverage) on Windows x64 with the original directory and first notebook.

```powershell
$env:UV_PROJECT_ENVIRONMENT = ".work/venv-windows"
$game = Read-Host "Original DRA4 directory"
uv run --locked build.py dra4 --game "$game" --verify --coverage
```

The title and notebook baseline reached 1,256 blocks (36.84%). The first ten normal replays reached 2,238 (65.65%). Four more replays added town routes, a reload, continuous keyboard movement and player-initiated combat.

| Module | Gameplay | Special | DOS comparisons | Union | Eligible |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0 · DRA4.COM | 28 | 28 | 28 | 28 | 28 |
| 1 · DRA4.EXE | 2,532 | 1,057 | 3,381 | 3,381 | 3,381 |
| Total | 2,560 | 1,085 | 3,409 | 3,409 | 3,409 |

The 14 normal replays cover **75.10%**. The special replay adds five distinct file-error blocks at `8AC4:6BDB` through `8AC4:6BF5`. The compiled dispatchers match the DOS instructions over 1,381 short paths and 10,770 block visits. Counting each block once gives **100%** combined coverage with no exclusions. The path tests use controlled initial states and compare registers, defined flags and memory separately from gameplay.

The 849 blocks outside gameplay comprise 706 in `8AC4` (including other script commands, error handling and map branches), 46 in `9567` (palette effects selected through `8AC4:12E4`) and 97 in `95A3` (sound events and output modes). See `uncovered.md`, `summary.csv`, `blocks.tsv` and `paths.tsv` in the reported coverage directory for exact addresses and path evidence. Later campaign stages, all story branches, alternate sound configurations and other platforms have not been verified end to end.
