# Uncharted Waters II: New Horizons (大航海时代 II)

## Description

This [DOS Ports](../../README.md) desktop port statically recompiles the Traditional Chinese DOS release launched by `KOUKAI2.COM`. The native executable uses the original game resources and ten-slot save file. See the [changelog](CHANGELOG.md) and [controls, revision and verification notes](docs/port.md).

## Build

Follow the [project prerequisites](../../README.md#build). From the repository root in PowerShell, run

```powershell
$env:UV_PROJECT_ENVIRONMENT = ".work/venv-windows"
$game = Read-Host "KOUKAI2 game directory"
uv run --locked build.py koukai2 --game "$game" --verify
```

Windows builds produce `.work/koukai2/win-amd64/release/bin/Koukai2Native.exe` and its two [audio DLLs](../../docs/build.md#audio-and-midi). Keep all three files beside the original resources in a writable copy of the game directory. The [build options](../../docs/build.md) include an explicit installation step.

## CREDIT

- Original game by KOEI.
- [pcrecomp](https://github.com/sp00nznet/pcrecomp) supplies the 16-bit decoder, lifter and CPU helpers. SDL3 handles desktop input and output. Nuked-OPL3 synthesizes AdLib audio. Unicorn runs the DOS reference routine in tests.

## LICENSE

The port code uses the project [MIT License](../../LICENSE). Original game content belongs to its rights holders. Run `Koukai2Native.exe --licenses` to view the dependency notices.
