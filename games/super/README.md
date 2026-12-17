# Super (超时空英雄传说)

## Description

This [DOS Ports](../../README.md) desktop port statically recompiles the Traditional Chinese DOS/4GW CD release of *Super* (version 1.70). It runs the original 32-bit game code with SDL3 video, mouse and keyboard input, digital effects, MIDI and CD audio. See the [changelog](CHANGELOG.md) and [port notes and test coverage](docs/port.md).

## Build

Follow the [project prerequisites](../../README.md#build). From the repository root in PowerShell, select the original game directory containing `SUPER.EXE`, `DRV` and `CD`.

```powershell
$env:UV_PROJECT_ENVIRONMENT = ".work/venv-windows"
$game = Read-Host "Original SUPER directory"
uv run --locked build.py super --game "$game" --package-assets --verify
```

Verification runs the opening, save round trips and a [campaign suite](docs/port.md#campaign-replays) in isolated directories. Allow several minutes for the replays.

Copy the contents of `.work/super/generated/assets/` into a new writable play directory. Add `SuperPort.exe` and `nuked_opl3.dll` from `.work/super/win-amd64/release/bin/`. Start `SuperPort.exe`. The packaged directory starts with empty save slots. Keep it separate from existing saves. See [build options](../../docs/build.md).

## CREDIT

- Original game by U&J Technology.
- pcrecomp provides the LE loader, x86 translation and DOS32 runtime. Capstone decodes instructions and Unicorn runs the x86 reference tests.
- SDL3 supplies the desktop platform. See [DOS Ports credits](../../README.md#credit) for MIDI, FM and CD audio dependencies.

## LICENSE

The port code uses the [project MIT license](../../LICENSE). The original game, artwork and music belong to their respective rights holders. Run `SuperPort.exe --licenses` for dependency notices.
