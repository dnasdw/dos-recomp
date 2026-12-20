# GIN4EX desktop port

## Files and controls

Build from the Traditional Chinese DOS CD installation. The [generator](../generate.py) checks the SHA-256 digests of `G4X.EXE`, `SYNUPS.COM`, `SYNPLAY.EXE` and the 20,516,864-byte `G4X.iso`. Keep the original `STARTG4X.BAT` with its D drive selection. The launcher reads this file even though the host starts the programs directly.

The desktop release needs only the executable, the ISO, the batch file and `G4XFDAT0.DAT` through `G4XFDAT3.DAT`. The original initializer creates missing `G4X.ENV`, `$TRANSIT.TMP` and `$SAVESTR.TMP` files. The local save slots are `G4XUSR00.DAT` through `G4XUSR13.DAT`. Use a writable directory and back up existing saves before copying them.

Click FM at the sound prompt. The opening starts with several seconds of black screen. Click to skip it. Select the lower-left button to start a campaign or click a populated slot to resume. Use the system menu on the strategy map to save to HDD. The port supports the two mouse buttons. SDL maps the window to the 640 × 400 game area, excluding the 40 blank scanlines above and below it. The game draws its own cursor. Use `--scale 2` for a 1280 × 800 initial window.

## Translation

The translated `LOGO.EXE` reads `MICRO.LOG` and `MICRO.MTV` on D: before returning to C: for the two resident audio programs. The host then starts `G4X.EXE`, which uses DOS EXEC and child exit codes to switch between nine programs from the disc. The text-only `G4XVER.EXE` reports the DOS version after exit and remains external. The [shared CD reader](../../../docs/adding-a-game.md#cd-rom-games) keeps disc reads separate from the local writable files.

The [generator](../generate.py) uses pcrecomp to load the page-aligned MZ overlays and find candidate callbacks in relocated pointer tables and instruction pairs. The port filters data pointers near DGROUP and resolves 569 Microsoft LINK stubs in `G4XSTR.EXE` and 458 in `G4XTAC.EXE`. Each overlay gets a distinct code segment starting at 4800h. The port redirects the six-byte INT 3Fh stubs using the two programs' overlay number and entry bias tables.

Only the resident image occupies conventional memory. For overlay code, `static_bx_jump` embeds immutable CS-relative jump tables in the generated C. The Microsoft floating-point emulator reads inline operands through its interrupt return address. The port uses `staged_emu87` to copy each such instruction into guest memory immediately before a compiled far return at D000:0008.

## Verification and limits

- `--test` starts from six read-only assets, checks FM output and compares frames at sound selection and the saved game menu.
- The longer opening replay checks the credits and a later animation frame before clicking through to the menu.
- `--verify` also checks MSCDEX drive detection, independent ISO stream positions, end-of-file reads and write rejection. It compares five mouse events with the unmodified DOS callback in `G4XSELSD.EXE` at 09D1:02FF under Unicorn.
- In scenario 4 the replay checks the cursor against the map at 32 consecutive 16 ms intervals. It saves in the first slot, starts a new process and reloads the save. Scenario 1 exercises tactical resolution and the return to the strategy map.
- [Checkpoint replays](checkpoints.md) cover three scripted events, seven strategy menu paths, five tactical operations, three more encounters and both outcomes for each faction.
- A separate DOSBox Staging 0.83.1 check confirmed the D drive response and INT 33h coordinate round trips for the 640 × 400 range. The replay measures guest-visible motion. It does not measure real display latency or diagnose DOSBox-X.

The Windows build has reached the strategy map in all ten scenarios. Full campaigns, all command variants, the last two save slots and other platforms remain unverified. External MIDI devices and floppy saves are unsupported.
