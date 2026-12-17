# Romance of the Three Kingdoms IV with Power Up Kit (三国志 IV 威力加强版)

## Description

This [DOS Ports](../../README.md) desktop port statically recompiles the Traditional Chinese DOS release of 三國志 IV 威力加強版. It follows the 800×600 startup path selected by `PLAY.BAT`. See the [changelog](CHANGELOG.md) and [controls, supported release and tests](docs/port.md).

## Build

Follow the [project prerequisites](../../README.md#build). Run from the repository root in PowerShell.

```powershell
$env:UV_PROJECT_ENVIRONMENT = ".work/venv-windows"
$game = Read-Host "Original SAN4PK directory"
uv run --locked build.py san4pk --game "$game" --verify --package-assets
```

Copy `San4pkNative.exe` and both [audio DLLs](../../docs/build.md#audio-and-midi) from `.work/san4pk/win-amd64/release/bin/` into a writable directory. Add the contents of `.work/san4pk/generated/assets/` and copies of `NBDATA.S4`, `SAVEDAT.S4` and `SWAPFILE.S4` from the game. See [build options](../../docs/build.md) for testing and installation.

## CREDIT

- Original game by KOEI.
- pcrecomp provides the DOS loader, decoder, lifter and CPU helpers. SDL3 handles desktop input and video. Nuked-OPL3 synthesizes FM audio. The DOS reference tests use Unicorn.

## LICENSE

The port code uses the project [MIT License](../../LICENSE). Original game content belongs to its rights holders. Run `San4pkNative.exe --licenses` to view dependency notices.
