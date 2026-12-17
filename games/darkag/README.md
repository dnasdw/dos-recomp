# Dark Seraphim (黑暗天使)

## Description

This [DOS Ports](../../README.md) desktop port statically recompiles the Traditional Chinese DOS edition of Dark Seraphim. The native executable starts at the original game menu. See the [changelog](CHANGELOG.md) and [controls, supported revision and tests](docs/port.md).

## Build

Follow the [project prerequisites](../../README.md#build). Run these commands in PowerShell from the repository root.

```powershell
$env:UV_PROJECT_ENVIRONMENT = ".work/venv-windows"
$game = Read-Host "Dark Seraphim game directory"
uv run --locked build.py darkag --game "$game" --verify
```

Copy `.work/darkag/win-amd64/release/bin/DarkagNative.exe` and its two [audio DLLs](../../docs/build.md#audio-and-midi) into a writable copy of the original game directory. Keep the resources and save files beside the executable. See [build options](../../docs/build.md) for testing and installation.

## CREDIT

- Original game by Kure Software Koubou.
- pcrecomp translates the DOS instructions. SDL3 handles the window, input and audio. Nuked-OPL3 synthesizes FM music. Unicorn runs the original unpackers and reference routines.

## LICENSE

The port code uses the [project MIT license](../../LICENSE). The original game and its data belong to their rights holders. Run `DarkagNative.exe --licenses` to view the dependency notices.
