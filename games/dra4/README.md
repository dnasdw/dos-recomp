# Dragon Knight 4 (龙骑士4)

## Description

This [DOS Ports](../../README.md) desktop port statically recompiles the Traditional Chinese DOS release of *Dragon Knight 4*. It runs the original launcher, story scripts and tactical battles with SDL3 graphics, mouse and keyboard input and AdLib music. See the [changelog](CHANGELOG.md) and [port notes and coverage](docs/port.md).

## Build

Follow the [project prerequisites](../../README.md#build). From the repository root in PowerShell, select the directory containing `DRA4.COM`, `DRA4.EXE`, `START.MES` and the original assets.

```powershell
$env:UV_PROJECT_ENVIRONMENT = ".work/venv-windows"
$game = Read-Host "Original DRA4 directory"
uv run --locked build.py dra4 --game "$game" --verify
```

On Windows, copy `Dra4Native.exe` and `nuked_opl3.dll` from `.work/dra4/win-amd64/release/bin/` into a separate writable copy of the game. Run `Dra4Native.exe` there. Press Enter to advance the title, then choose a notebook or start a new game. The five notebooks use the original save files. See [build options](../../docs/build.md).

## CREDIT

- Original game by ELF Corporation.
- pcrecomp supplies the DOS loaders, decoder, lifter and CPU helpers. Unicorn runs the launcher hook during generation and the DOS reference tests.
- SDL3 handles desktop input and output. Nuked-OPL3 synthesizes the game's FM music. See the [project credits](../../README.md#credit).

## LICENSE

The port code uses the [project MIT license](../../LICENSE). The game, artwork and music belong to their respective rights holders. Run `Dra4Native.exe --licenses` for dependency notices.
