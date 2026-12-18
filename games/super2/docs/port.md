# Super 2 desktop port

## Input and controls

`PLAY.BAT` starts `SUPER2.EXE` without arguments. The supported edition identifies itself as The Super2 Game V1.7, U&J Technology, 1997. Generation checks the executable and data track against SHA-256 digests in [generate.py](../generate.py). Keep `SUPER2.CFG`, the BIN, CEL and PAL resources, the DRV files and the 15-track disc together. The CUE names one ISO 9660 image and fourteen Ogg Vorbis tracks.

Use the original mouse and keyboard controls. Escape skips the introductions. Right-click opens the command menu in battle. F11 or Alt+Enter toggles fullscreen. For a fixed initial window size, use `--scale 2` for 1280 by 960.

The game reads resources relative to the executable. It can write its configuration, `SAVE/FILE.IND` and `SAVE/UJ01.SAV` through `UJ10.SAV`. To continue a campaign, copy the complete save directory into a fresh play directory before starting the port. Keep the original files as backups.

## Static translation

The LE image loads at `00400000` with EIP `004710C8` and ESP `004E2180`. Execution uses compiled pages. An unexpected target stops with its address and caller. The generator uses LE fixups, installed callbacks, Watcom frames, assembly entry points and two validated interrupt tables. MGL builds additional callback tables with relocated immediate stores. The generator selects targets in the library code range.

Through `004693C4` the generator checks gaps for padding, switch data and the byte-key table read at `00440D81`. It verifies switch destinations and retains compiler tails after unconditional jumps. The rest of the executable object uses reachable control flow and library callback roots. Block totals describe the discovered inventory.

The host supplies a VBE 2.0 linear framebuffer for 640 by 480 video. At `00472580` it clears UVBELib's request to ignore the BIOS so the game can use this framebuffer without installing the UniVBE TSR. The host also handles mouse and timer return frames, DOS file access, disc lookup and INT 66h audio services. The generated page dispatcher is shared with [Super](../../super/README.md). The interrupt tables, video adjustment and callback addresses belong to Super 2.

## Coverage

On Windows x64, version 1.7 produced 44,828 basic blocks and 199,767 instructions. The 18 gameplay replays reached 15,002 blocks (33.47%). The DOS comparisons covered 44,828 blocks. The union reached 44,828 of 44,828 (100%). There were no special entries or exclusions.

| Linear EIP range (inclusive) | Gameplay | Eligible | Gameplay gaps |
| --- | ---: | ---: | ---: |
| 00400000–0041FFFF | 3,404 | 8,466 | 5,062 |
| 00420000–0043FFFF | 4,535 | 8,656 | 4,121 |
| 00440000–0045FFFF | 4,004 | 9,491 | 5,487 |
| 00460000–004693C3 | 477 | 2,683 | 2,206 |
| 004693C4–004775E7 | 1,336 | 3,128 | 1,792 |
| 004775E8–004A6194 | 1,246 | 12,404 | 11,158 |
| Total | 15,002 | 44,828 | 29,826 |

The report under `.work/super2/coverage-*/` contains the per-run bitmaps, `summary.csv` and `uncovered.md`. The single LE module uses linear addresses. The last two ranges include graphics and runtime library paths that depend on driver and hardware selection.

From the repository root, with `$game` set to the original directory, run

```powershell
uv run --locked build.py super2 --game "$game" --verify --coverage
uv run --locked build.py super2 --game "$game" --verify
```

The title smoke test starts with a blank index. The full suite also checks the SHA-256 digests of the supplied `FILE.IND`, `UJ09.SAV` and `UJ10.SAV`. See [verify.py](../tests/verify.py). These files are private inputs. Each replay group gets a fresh copy. The save round trip intentionally starts a second process on the copy that just wrote slot one.

### Gameplay

The initial slot-nine run reached 5,626 of 44,725 blocks. Discovery then picked up more callbacks and compiler tails. Thirteen replays reached 12,176 of 44,828 blocks after the final gap audit. Adding the two healing cases raised the count to 12,350.

- Start a campaign, select difficulty, enter the prologue, load the palace dialogue from slot nine and the first battle from slot ten. Check reviewed frames, MIDI events, CD tracks 2 and 3, and digital effects.
- Follow the menu at `00456C52` through the slot path at `00457217` and loader at `00457709`. Check the 11,755-byte save, all ten 50-byte index records and a cold reload. The game selects the index record at `0045726F`.
- Exercise the unit list, equipment, options, movement, targeting and skill selection. Around `00443547` and `00443E2D`, test the second unit with 4 and 5 ST. The first attempt reports insufficient ST. The second reaches the range check.
- Unit records start at file offset `CEh` with stride `127h`. Change only the current stat in a copy of slot ten. The second unit's ST starts at `2FAh`. The leader's HP starts at `1CFh`. Use a healing herb at 1 and 80 HP, save through the menu and read back 80 HP in both cases.
- End a turn and use automatic combat through the third turn. Run the same inputs with the leader, the entire party or the opponents at 1 HP. The replays check attacks, spell effects, combat panels and the return to command selection. Follow turn processing near `0042175B` to the automatic saves at `00457370` and `0045742E`. The third-turn index points to a 12,050-byte slot with an extra unit. The leader has 22 HP in the first two cases and 80 HP in the last.

### DOS comparisons

[paths.py](../tests/paths.py) compares the same compiled pages used for play with the relocated x86 instructions in Unicorn. Each block has a valid input state. Alternatives provide selectors, denominators, pointers or interrupt frames if the reference faults. A comparison mismatch fails immediately. The test checks the actual block number, general registers, next EIP, masked flags, interrupt and port events, and memory written by the reference. It restores the dirty ranges and checks both memory images at the end.

The reference models software INT 6 explicitly because Unicorn reports it as an invalid instruction. Device requests use deterministic stubs. The checks do not establish every branch outcome, exact x87 exception state, non-flat selectors, paging behavior or hardware timing. See `probes.tsv` for the chosen fixture, instruction count and next EIP per block.

### Limits

The DOS32 startup log reports unhandled INT 21h/AH=63h, INT 2Fh/AX=160Ah and VBE 4F08h requests. The tested release continues through these probes to the title and battles. DBCS table lookup, Windows detection and selectable DAC width are unverified.

Save-based verification remains open. The supplied slots cover the first palace scenario. Later chapters, branch choices, other skill combinations, endings and long campaign transitions still need gameplay runs. The alternate two-player launcher, DOS setup utilities, other sound configurations and other host platforms were not tested.
