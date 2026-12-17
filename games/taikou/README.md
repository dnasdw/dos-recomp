# Taikou Risshiden (太阁立志传)

## Description

This [DOS Ports](../../README.md) desktop port statically recompiles the Traditional Chinese DOS edition of 太閤立志傳. It runs the KOEI launcher, FM driver, opening, main game and ending using the original data files. See the [changelog](CHANGELOG.md) and [controls, supported release and test coverage](docs/port.md).

## Build

Follow the [project prerequisites](../../README.md#build). Run these commands from the repository root in PowerShell.

```powershell
$env:UV_PROJECT_ENVIRONMENT = ".work/venv-windows"
$game = Read-Host "Taikou game directory"
uv run --locked build.py taikou --game "$game" --verify --package-assets
```

Copy `.work/taikou/win-amd64/release/bin/TaikouNative.exe`, its two [audio DLLs](../../docs/build.md#audio-and-midi) and the contents of `.work/taikou/generated/assets/` into a writable directory. To resume a DOS campaign, add a copy of `SAVE.DAT`. See [build options](../../docs/build.md) for testing and installation.

## CREDIT

- Original game by KOEI.
- [pcrecomp](https://github.com/sp00nznet/pcrecomp) supplies the decoder, lifter and CPU helpers. SDL3 handles desktop input and output. Nuked-OPL3 synthesizes FM audio. The DOS reference tests use Unicorn.

## LICENSE

The port code uses the project [MIT License](../../LICENSE). Original game content belongs to its rights holders. Run `TaikouNative.exe --licenses` to view dependency notices.
