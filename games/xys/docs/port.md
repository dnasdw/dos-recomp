# Xys on Windows x64

## Revision and build

This port uses the Chinese CD release. PLAY.BAT copies the UniVBE files and launches MAP.EXE. The port takes the executable from the installation and reads cd/SHENWEN.CUE, its ISO and tracks 02–23. The release declares the Vorbis files as MP3. The data track's two-second postgap and the next track's pregap both contribute to the start of track 2, sector 116976.

| Input | SHA-256 |
| --- | --- |
| MAP.EXE | 2715beb87647a9eb1dde4ae419563e40da4da117236d8e8c620cd2956e19a6ee |
| cd/SHENWEN.iso | 4ddc4e2fea1108c232dba0aa23df0b7b077a0fc18c76c7b94dde956912a5d447 |

From the repository root on Windows, run

~~~powershell
uv run --locked build.py xys --game "D:\DOS\xys" --verify --coverage
uv run --locked build.py xys --game "D:\DOS\xys" --verify
~~~

The full suite also requires the original FINDGOD.SAV and TEST1.SAV. Their hashes are in [verify.py](../tests/verify.py). Each test session stages a new copy without user saves. For manual play, keep the release executable and the libraries in audio-libraries.txt beside the original resources in a writable copy of the installation. Keep your existing saves backed up. The game writes chapter checkpoints and three temporary slots there.

## Controls

Move the mouse to select a title menu option and click to confirm. The DOS game restricts the pointer range while a menu is open. Left-click a unit and destination to move. Right-click to cancel. Press Escape on the map to open the command menu. Its last item opens system settings, including save and reload. The third title option continues a temporary save. Use the arrow keys to choose actions in the duel. F11 or Alt+Enter switches fullscreen mode.

## Translation and host

The outer DOS/4G loader contains three DOS/16M BW modules. The inner MZ starts at file offset 39024h and points to the LE at 3BCA4h. The pcrecomp loader walks the recorded lengths. It maps the code at 00400000h and the data at 00470000h. The entry is 00445A74h, with ESP at 00751070h. The generated pages contain 107,004 instructions. The loader, DOS drivers and setup utilities are outside this inventory.

The generator follows relocated code pointers, interrupt handlers and interrupt stubs. It finds Watcom prologues calling 00444550h, adds assembly entries and audits gaps up to the first library function. The resource names, event IDs at 004130A8h and keyboard tables at 0043510Eh are data. The stack-check discovery and DOS/4G loader live in pcrecomp. Their synthetic tests cover truncated inputs, signed call displacements, page sizes and nested images. The block list was identical before and after extraction.

The host clears the original ignoreVBE setting at 00473C58h to select the runtime's VBE BIOS. It supplies the 640 × 480 indexed mode, plays CD music and mixes four Miles WAV handles from guest memory. It does not install UniVBE, run SETSOUND or load a DOS sound driver. The runtime logs writes to PIT channel 2 at 00445F14h during the duel. The PC speaker tone is not reproduced. Non-CD XMIDI playback and other sound card configurations are untested. Interactive graphics and sound hardware have not been checked manually.

## Coverage

### Longer Windows x64 replays

Alternating each direction with keypad 5 continues the duel for 69,900 retraces. It writes HitBack.SAV, which affects the next menu load. The test uses a fresh directory, checks four frames and verifies the 81,377 bytes consumed by the loader. The rest of the 85,000-byte file is padding. Alternating left and keypad 5 produced no new blocks.

The 49 normal replays reached **8,663 of 26,907 eligible blocks (32.20%)**, up 88 from 8,575. There were no special entries. The DOS comparisons covered all 26,907 eligible blocks. The union was 100%. No blocks were excluded.

Save-based verification is **Complete**. Both builds passed the [long replay survey](../../../docs/build.md#long-replay-survey) checks.

### Windows x64 follow-up

The new replays keep the chapter transition and the original Gamble checkpoint. One alternates right and keypad 5, one rotates through all four directions and keypad 5, and one repeats keypad 5. The longest follows the duel through 44,000 retraces. A separate adjacent enemy run continues to 18,500. These four runs add 36 blocks. The return to the map does not establish victory or a later campaign clear.

The 48 normal replays reached **8,575 of 26,907 eligible blocks (31.87%)**. There were no special entries. The suite compared all 26,907 eligible blocks using individual x86 reference fixtures. The union was 100%. No blocks were excluded.

Save-based verification is **Complete** for this revision. The [verification runs](../../../docs/build.md#startup-and-save-survey) used fresh copies with and without counters.

### Previous results

The Windows x64 title baseline reached 1,643 of 26,907 blocks (6.11%). The first 16 replays reached 7,081 (26.32%). The expanded set of 38 replays reached 8,464 (31.46%) with menu choices, equipment, map movement, more unit classes and chapter transitions. The last six add the opposite ownership outcome, a unit command and four duel inputs. See [frame hashes](../tests/frames.txt) for the 127 campaign frames. The smoke test separately checks the title frame, PCM playback and CD play request.

The loader at 00429441h reads eight map arrays, then the scenario and unit data. The game saves 85,000 bytes. Only the first 81,377 are restored, so the save regression checks the file size, the hash of the restored portion and the screen after a cold restart. Scratch data beyond the payload can differ. No checksum is stored over that padding.

- The first map stores 64 × 64 little-endian occupant IDs. FFFFh denotes empty ground. The paired battle cases move one enemy into an empty adjacent square and vary its current HP in a 79-byte record starting at byte 59236. The turn cases vary the turn at byte 57355 between 39 and 40. Both load through the second title option.
- The objective checks starting at 0041BABCh use 25-byte building records at byte 75641. The tests change ownership at offset 16, and the third stage also needs the flag checked at 0041BC4Eh. They reload game-written Green, Night, DeadKeep and Gamble checkpoints through the same menu, with the current checkpoint copied into the first slot. No replay replaces an event script or enters a routine directly.
- The scripted duel at 0041BCBDh waits for command input at 0040E5D7h. The right-arrow case drives the combat animation and retry path. Separate direction trials also returned to the same checkpoint or stayed in combat.

Each compiled dispatcher case runs independently against the relocated DOS instructions under Unicorn. [The comparison](../tests/paths.py) checks the case index, next EIP, general registers, defined flags, memory writes and service events. It uses valid return frames, selectors and divisors. These synthetic states contribute only to DOS comparisons. They do not verify every possible branch or the internal state of external hardware.

### Final results and limits

The final Windows x64 run used 44 replays and verified 127 campaign frames plus the title. The regular and coverage builds agreed. The longest replay ran for 13,803 ticks. The block inventory is the same for both builds.

| Measure | Blocks | Share |
| --- | ---: | ---: |
| Menu and gameplay | 8,539 | 31.74% |
| Special entries | 0 | 0% |
| Independent DOS comparisons | 26,907 | 100% |
| Union with no exclusions | 26,907 | 100% |

The 18,368 gameplay gaps fall into the following linear address ranges. The end of each range is exclusive.

| Range | Missing | Examples of remaining conditions |
| --- | ---: | --- |
| 00400000–004134C6 | 2,535 | Setup errors, unit commands, combat choices and rendering variants |
| 004134C6–0041BABC | 1,850 | Event dispatch and chapter-specific story branches |
| 0041BABC–0042D1B8 | 2,389 | Later objective checks, AI decisions, combat and save branches |
| 0042D1B8–00444550 | 4,165 | Menus, inventory, resource handling, graphics and sound paths |
| 00444550–00466895 | 7,429 | Watcom library, driver installation, Miles and hardware services |

Save-based verification is marked **Complete** for the tested release. The supplied saves cover the tutorial and first chapter. The extended suite also exercises four chapter transitions, both outcomes of fort ownership, turn limits, retries and all five keypad commands in the scripted duel. The survey varied defenders, battle positions, inventory entries, spell choices and map scrolling. Additional examples mostly retraced existing paths. The game creates the duel participants on entry. Editing the incoming checkpoint does not preserve a position between duel commands. Later missions and endings would require further successful play or later checkpoints with consistent party, map and event state. No completion of the full campaign is claimed. Unvisited library, hardware and error paths stay in the denominator. No other operating system or architecture was tested.
