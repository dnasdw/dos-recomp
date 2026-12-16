# Playing Empire of the Angel II

[Game README](../README.md) · [Build instructions](../../../docs/build.md)

Put the Release build of `Angel2.exe` (Windows) or `Angel2` (Linux and macOS) in the original directory alongside `PLAY.COM` and the SWF files. Double-click it to start. It resolves files relative to its own location, so a shortcut can use any working directory.

| Control | Action |
| --- | --- |
| Left mouse button | Choose a menu option, unit or destination. |
| Right mouse button | Inspect a unit or cancel a selection. |
| Esc | Skip the intro or open the battle menu. |
| F11 or Alt+Enter | Toggle fullscreen. |

On touchscreens, tap to select, hold for at least half a second and release for a right-click, or touch with two fingers for Esc. Android Back also sends Esc.

The desktop window opens at up to 3× the original 640 × 350 resolution by default. Run `Angel2.exe --scale 2` for a 1280 × 700 window. See [desktop window size](../../../docs/build.md#desktop-window-size) for other scales. Resizing the window or switching to fullscreen preserves the image proportions and may add black bars. The game uses the original sound configuration in `SET.TXT`.

## Saves

Back up `JUST.TST` and `WAR0.TST` through `WAR4.TST` before starting a new game or overwriting a slot. Desktop and DOS versions share these files. Desktop play needs write access to the game directory. See [platform storage](platforms.md) for the browser and mobile builds.

Use the [isolated tests](testing.md) to try special saves. Running `--replay` directly in an installation can overwrite progress.
