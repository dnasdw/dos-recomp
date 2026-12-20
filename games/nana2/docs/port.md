# 七英雄物語 II port notes

## Supported release

The Windows x64 port targets the installed Traditional Chinese DOS game with the supplied Sound Blaster configuration. [Build instructions](../README.md#build) use a separate writable directory. The generator checks the following SHA-256 digests and the hashes of `GAME.INI` and the four DL1 archives in [generate.py](../generate.py).

| Input | SHA-256 |
| --- | --- |
| `NANA2.EXE` | `e96e392e2ab7deb620a5694470e7e92f49379e6b160f081d12a54f6afb3d583c` |
| `SB220.COM` | `c4da0fe6cd67715a4bb21c112a7359d87c9655587905c7f5cf164442fda1e2e7` |

`PLAY.BAT` invokes `JASON.COM`, `SB220.COM`, `NANA2.EXE` and `SB220.COM /R`. The first is a separate DOS file utility. The port starts with the installed data and translates both executable images used during play. It does not run the utility, setup, installer or alternate sound drivers. The asset package includes the four DL1 files, configuration, `GAME.FNT`, `CHFONT.BIN`, `JAN8.16`, the external EFC samples and an empty save index.

## Runtime

- The COM driver starts at `0300:0100`. It hooks IRQ0 and software interrupts 60h and 61h, programs the PIT and stays resident through DOS function 31h. The game starts at `1000:0000`. The driver still runs from timer and sound callbacks. On normal menu quit the host reloads the COM program with `/R` at the discarded game PSP. The quit test checks both exit statuses, the restored vectors and PIT divisor.
- The main image contains packed graphics and audio code. Analysis extracts it with the original decoder at `1306:49C0` into a private image at segment `6097`. At runtime the compiled startup executes the decompression again. The native executable uses statically lifted code throughout. Unicorn is used only by the build and tests.
- The DOS mouse callback is at `1DF3:02DA`. The list selector resets the DOS cursor to the centre on each poll. The desktop hook converts SDL positions to movement deltas while that selector is active. The board uses absolute coordinates. The supplied configuration uses Sound Blaster port 220h and IRQ7. Headless runs fix the save date at 1996-05-25. Desktop saves use local time.

## Save files

The program reads `N2TMR.DAT` before the first menu. Its 202 bytes hold eight Big5 labels and the slot and completion flags. A packaged game starts with empty labels. To continue an existing game, copy the index and its matching `N2UNT0.DAT` through `N2UNT7.DAT` files together into the writable game directory. Back up any saves already there first.

Each 16,446-byte slot holds two 8,192-byte rosters of 64 units followed by 62 bytes of state. The second roster is the restart snapshot. The state includes camera coordinates, dimensions, stage, turn, script position, AB name and music. The DOS writer at `1A42:051A` copies these fields directly. There is no separate slot checksum.

The [fixture builder](../tests/saves.py) starts from a slot written by the compiled game through its battle menu. It reads the original MPD, BIN and AB resources and runs the placement part of each DOS map initializer in private memory. The reconstructed first battle must match the real save byte for byte. Stage 38 uses reproducible random positions on unoccupied walkable tiles. Prepared saves are checked for size, bounds, overlapping units and moved units on blocked terrain. No fixture changes the input installation, replaces an event script or enters a running game by setting CPU registers.

## Coverage

### Longer Windows x64 replays

The stage 3, 9 and 28 rescue saves ran to 345 seconds with continued clicks after the civilian left. Nine additional stages (1, 3, 9, 14, 20, 24, 28, 33 and 39) used eight rounds of end-turn commands through 342 seconds. No new blocks appeared. The unused decoder alone accounts for 1,617 gaps in segment 6097. All supplied graphics use the other format. The original tests remain in place.

The 204 normal replays reached **4,425 of 6,501 eligible blocks (68.07%)**. The count was unchanged. There were no special entries. The DOS comparisons covered all 6,501 eligible blocks. The union was 100%. No blocks were excluded.

Save-based verification is **Complete**. Both builds passed the [long replay survey](../../../docs/build.md#long-replay-survey) checks.

### Earlier results

Run both commands from the repository root with the matching installation.

```powershell
uv run --locked build.py nana2 --game "$game" --verify --coverage
uv run --locked build.py nana2 --game "$game" --verify --package-assets
```

The first command writes [coverage reports](../../../docs/build.md#guest-block-coverage) under `.work/nana2/coverage-*/`. The second builds a regular executable and repeats the normal replays. Every case runs on an isolated copy. The campaign save and its cold reload share one copy. The credits and subsequent gallery and music menu checks share another.

**Windows x64, 2026-12-19.** Save-based verification is **Complete** for the release above. The 204 gameplay replays used normal startup, with no special entries and no excluded blocks. Each address counts once in the union. The DOS comparisons covered the entire inventory, including all 2,076 blocks missed during gameplay.

| Module | Gameplay | Special | DOS comparisons | Union | Eligible |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0 · SB220 | 250 (82.51%) | 0 | 303 | 303 | 303 |
| 1 · NANA2 and its resident code | 4,175 (67.36%) | 0 | 6,198 | 6,198 | 6,198 |
| Total | 4,425 (68.07%) | 0 | 6,501 | 6,501 (100%) | 6,501 |

### Replay evidence

The [routes](../tests/routes.py) use timed mouse motion, button presses and releases from the normal DOS startup. The suite checks frame SHA-256 values, file activity, audio output and the resulting save data. The [frame list](../tests/frames.txt) stores hashes only. It checks for visual regressions in the native port. The independent DOS comparison tests instruction behaviour.

| Batch | Replays | Gameplay blocks out of 6,501 | Gameplay |
| --- | ---: | ---: | ---: |
| Display mode, new campaign, first save and cold reload | 3 | 1,714 | 26.37% |
| All battle maps, menus, outcomes, credits and bonus modes | 126 | 4,057 | 62.41% |
| Skills, escorts, traps, decoys, bridge controls, defeat and retry | 180 | 4,350 | 66.91% |
| Map scrolling, cancelled moves, reinforcements and stage transitions | 198 | 4,416 | 67.93% |
| Healing, in-battle reload, lateral mouse input and objective boundaries | 204 | 4,426 | 68.08% |
| Same saves with DMA terminal count enforced | 204 | 4,425 | 68.07% |

The title replay plays `EFFECT/079.EFC` at 8 kHz. The routine at
`6097:048C` reads the DMA count from `CS:021A` and the DSP length from
`DS:021A`. The DSP asks for 38,014 bytes, but the DMA channel supplies
only 1,601. Both bytes after DSP command 48h belong to the block size.
Treating the low byte as command 40h changed the sample rate. The replay
now checks 9,950 mixed PCM frames. Reaching the DMA limit before the DSP
block ends no longer triggers a false completion interrupt. The IRQ7
handler at `6097:03B1` remains covered by DOS comparison path 2,314.

The following checkpoints exercise conditions visible to the player.

| Scenario | What the test exercises |
| --- | --- |
| Startup and storage | Three display modes, title menu bounds, a locked bonus menu, an unused slot, save, overwrite, cancel and a second load from the battle menu. The first real slot and the reloaded battlefield have fixed hashes. |
| Turns and combat | Load all 43 stages, end a turn, run enemy AI, move, cancel, inspect units, attack, use both special attack types, heal at 1 and 19 HP, and heal after moving. The game runs an extra AI pass below five enemies on stage 24 at `1017:17EA`. |
| Timed events | Stage 11 turns 5/6 at `1A42:23B4`, stage 17 turns 14/15 at `1017:17B7`, stage 36 turns 15/16 at `1A42:2CE3`, and stage 42 turns 60/61 at `1A42:2E72`. |
| Mission objectives | A blocked exit and a successful forest escape, pursuit and civilian rescues, the second enemy wave on stage 14, six allies on stage 20, escort success and loss, one and both bridge controls on stage 33 and the throne on stage 39. |
| Mistakes and recovery | Hit the three real targets and a decoy on stage 38. Check both a retry and declining the retry through the defeat screen. |
| Endings | Win stage 42 on turns 59 and 60. Compare the different scenes selected at `1306:03E9`. Continue stage 43 through the credits, observe the two completion bytes change, then restart and open the gallery and music player. |

The [DOS path tests](../tests/path_cases.py) compare the compiled dispatchers with the relocated original instructions, including the expanded code. They use 2,314 paths and 20,078 block visits. Initial conditions for the BIOS tick divider, MIDI timing, SysEx termination, dictionary boundaries and map dimensions apply only to these comparisons. Repeated visits count once in coverage.

An additional Windows test used SDL's dummy video and audio drivers with the desktop event handler. Relative menu motion selected the first save. Its battlefield matched the cold-load frame byte for byte. Absolute mouse motion then selected the requested board coordinates. This separate check is outside the coverage counts.

### Remaining gameplay gaps

The inventory retains every discovered block. The following counts are from the gameplay section of `uncovered.md`.

| Segment | Missed | Why further save-based testing is limited |
| --- | ---: | --- |
| `6097` | 1,714 | At `0639` the graphics driver tests bit 4000h in the word at header offset 14. All 132 DA1 and 278 DAA entries in the four archives have this bit set. The other decoder's seven unrolled loops account for 1,617 distinct unhit entry points. The remaining 97 include other graphics commands and device branches. Changing a battle save cannot change those asset headers. |
| `1306` | 162 | Includes the script failure tones at `0074–0338`, uncommon stream and display operations and optional startup controls. Horizontal minimap panning at `51DE` requires at least 39 columns. The 43 maps are 19 or 38 columns wide. Vertical panning and its boundaries were exercised. |
| `1017` | 61 | Includes unused AI dispatch routines, fallback targets, damage extremes and failed selections. None of the active non-party records in the 43 deployments selects AI 4, 5, 7 or 10–12 at `19DA`. Forcing arbitrary behaviour codes would create artificial units. |
| `0300` | 53 | Other driver service requests, MIDI stream types, timing and installation conditions, including a SysEx path at `0D8C`. Music selection is constrained by this release's tracks. |
| `1DAB` | 46 | File errors and the alert sequence beginning at `0018`. These would require invalid media, failed I/O or changing the installed data. |
| `1A42` | 22 | Includes load-error returns, unusual unit adjacency, event ordering and terrain-dependent losses. Initializers and ordinary callbacks were revisited after the map sweep using victory, escort and retry saves. |
| `1000` | 14 | Command-tail parsing beginning at `002A` and a startup alternative. The original launcher passes no argument to the game. |
| `1DF3` | 4 | Missing mouse driver and error handling after the reset at `0225`. |

The remaining uncertain branches stay in the denominator. These tests exercise prepared positions and long sequences across stage transitions. They do not establish a single uninterrupted campaign, every random outcome, physical mouse and audio hardware behaviour, alternate DOS configurations or other platforms.

## Generator review

The pinned pcrecomp revision was `bce56759567cd9904135129eba4f79828a750f73`. Its `analyze.load_dos` handles COM layout and MZ relocation. `blocks16.near_table`, `near_tables` and `discover` handle pointer widths, record strides and control flow. The shared DOS Ports generator already handles movable driver dispatch and calls pcrecomp's instruction lifter.

The local analysis supplies the packed code's register setup, the AB and AI tables, per-map callbacks, interrupt roots and seven sets of DA1 loop end addresses, entry counts and instruction widths. Those values describe this specific binary. The calculation of the entry addresses enumerates the known layout and performs no instruction decoding. The review found no additional reusable loader, decoder, discovery or CPU operation to move into pcrecomp. The fork and revision pin are unchanged.
