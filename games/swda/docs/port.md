# Playing and testing SWDA

[Game README](../README.md) · [Project build guide](../../../docs/build.md)

## Controls

Use the arrow keys and Enter to answer the three opening prompts. Wait for the pointer before confirming. At the title, press Enter, move up to start a new game or choose the lower option to continue. Escape leaves the name editor. On the map, use the arrow keys to move, Space to interact and Enter to open the menu. Select the book at the top to load or save. Ctrl cancels a menu selection. F11 or Alt+Enter toggles fullscreen.

Keep the DOS resources and the `BA`, `RX`, `VC` and `SAVE` directories beside the executable. The game uses `SETUP.SAV` for hardware settings. Five numbered save slots each have four components, `BOOK.ZA*`, `MAPZ.ZA*`, `NAME.DA*` and `SAVE.ZA*`. The Q suffix denotes working files, which can change during startup and battle. Back up the whole directory before sharing it between versions.

## Supported revision and loader

[The generator](../generate.py) pins SHA-256 digests for the four code images. [The MZ loader](../../../common/dos.py) uses the header size, page count, stack and relocation records. Each image enters at IP zero.

| Module | DOS image | Load segment | Role |
| --- | --- | --- | --- |
| 0 | SWDA.EXE | 0200h | Resident launcher, archive services on INT 61h |
| 1 | MEO.EXE | 0700h | Opening board and keyboard input |
| 2 | RPG.EXE | 0700h | Title, exploration, scripts and saves |
| 3 | FIG.EXE | 0700h | Combat and battle results |

The [port hooks](../src/port.h) restore the resident DOS context at child exit. The original launcher reads the word at 6000h:0000h to choose the next EXEC. MEO returns 544Dh for RPG, RPG returns 4649h for FIG and FIG returns 434Fh for RPG. The launcher uses its disk-backed archive path with XMS unavailable. Files such as MAPA.EXE, CHNA1.EXE and ORC.EXE are read as data. The native process never invokes these executables.

The port uses pcrecomp's `analyze.load_mz` to relocate each program and `blocks16.discover` to follow direct branches. Additional roots cover timer, keyboard and DSP interrupts, the resource service and near-pointer tables. The [shared generator](../../../common/translate.py) wraps the lifted blocks in a dispatcher. Unknown destinations report the active module and CS:IP. The [VGA host](../../../common/video.h) switches between linear mode 13h and unchained 256-color planes. Timing and sound hardware are approximate.

## Coverage

- `--test` starts with empty saves, fixes the sound configuration to `522000000`, checks six frames through the opening dialogue and requires OPL writes and PCM playback.
- `--verify` adds [save scenarios and DOS comparisons](testing.md). It starts from an empty save directory and needs no existing player saves. Open `index.html` under the printed verification directory to inspect the frames and logs.

On Windows x64, the [story checkpoints](testing.md#story-checkpoints) cover selected events in CHNA7, CHNA13 and CHNA15 and a continuous replay from the CHNA16 confrontation through the post-credits coda and exit. Full campaign progression, other sound configurations and non-Windows builds remain unverified. The launcher references DEMO.EXE, which was absent from the tested installation and has no native target.
