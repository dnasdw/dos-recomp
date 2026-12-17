# Sangokushi Eiketsuden (三国志英杰传)

## Description

This [DOS Ports](../../README.md) desktop port statically recompiles the Traditional Chinese DOS release of 三國志英傑傳 launched by `REKO3.COM`. It uses the original data files and five pairs of save files. See the [changelog](CHANGELOG.md) and [controls, revision and verification notes](docs/port.md).

## Build

Follow the [project prerequisites](../../README.md#build). Run these commands from the repository root in PowerShell.

```powershell
$env:UV_PROJECT_ENVIRONMENT = ".work/venv-windows"
$game = Read-Host "REKO3 game directory"
uv run --locked build.py reko3 --game "$game" --verify
```

Windows builds produce `.work/reko3/win-amd64/release/bin/Reko3Native.exe` and its two [audio DLLs](../../docs/build.md#audio-and-midi). Keep all three files in a writable copy of the game directory with the original `*.R3` files and `ZIKU.16P`. See [build options](../../docs/build.md) for testing and installation.

## CREDIT

- Original game by KOEI.
- [pcrecomp](https://github.com/sp00nznet/pcrecomp) supplies the decoder, lifter and CPU helpers. SDL3 provides desktop input and output. Nuked-OPL3 synthesizes FM audio. The reference tests use Unicorn.

## LICENSE

The port code uses the project [MIT License](../../LICENSE). Original game content belongs to its rights holders. Run `Reko3Native.exe --licenses` to view the dependency notices.
