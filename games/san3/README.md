# Romance of the Three Kingdoms III (三国志 III)

## Description

This [DOS Ports](../../README.md) port recompiles the Traditional Chinese DOS release started by `PLAY.BAT`. It uses the original KOEI shell, resident sound driver, intro, campaign and ending. See the [changelog](CHANGELOG.md) and [revision, controls and test notes](docs/port.md).

## Build

Follow the [project prerequisites](../../README.md#build). Run this from the repository root in PowerShell.

```powershell
$game = Read-Host "Original SAN3 directory"
.\build.cmd san3 --game "$game" --verify
```

On Windows x64, the [build](../../docs/build.md) puts `San3Native.exe` and its runtime libraries in `.work/san3/win-amd64/x86_64-windows-gnu/release/bin/`. Place the executable and the libraries listed in `audio-libraries.txt` alongside the original resources in a writable game copy. Back up `SANGOKU3.SAV` before playing.

## CREDIT

KOEI developed the original game. [pcrecomp](https://github.com/soarqin/pcrecomp) provides DOS image analysis, translation and CPU helpers. SDL3 handles input and display. Nuked-OPL3 supplies FM audio. Unicorn runs the original unpacker and DOS reference paths.

## LICENSE

The port code uses the project [MIT License](../../LICENSE). Original game content belongs to its rights holders. Run `San3Native.exe --licenses` for dependency notices.
