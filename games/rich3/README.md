# Richman 3 (大富翁 3)

## Description

This [DOS Ports](../../README.md) desktop port statically recompiles the Traditional Chinese DOS game in `RICH3.DAT`. It plays the original SS.EXE splash before the board game and uses the original graphics, music, speech and save files. See the [changelog](CHANGELOG.md) and [controls, revision and test coverage](docs/port.md).

## Build

Follow the [project prerequisites](../../README.md#build). In PowerShell at the repository root, run

```powershell
$game = Read-Host "RICH3 game directory"
.\build.cmd rich3 --game "$game" --package-assets --verify
```

Copy the contents of `.work/rich3/generated/assets/`, `.work/rich3/win-amd64/x86_64-windows-gnu/release/bin/Rich3Native.exe` and its [runtime DLLs](../../docs/build.md#audio-and-midi) into the same writable folder. Launch `Rich3Native.exe` there. See [build options](../../docs/build.md) for installation into an existing game directory.

## CREDIT

- Original game by Softstar Entertainment.
- pcrecomp translates 16-bit code. SDL3 provides the desktop interface and Nuked-OPL3 synthesizes FM audio. Unicorn runs the unpacker and DOS reference tests.

## LICENSE

The port uses the project [MIT License](../../LICENSE). Original game content belongs to its rights holders. Run `Rich3Native.exe --licenses` for dependency notices.
