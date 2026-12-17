# First Queen IV (魔域传说 IV)

## Description

This [DOS Ports](../../README.md) desktop port statically recompiles the Traditional Chinese DOS release of First Queen IV. One native executable runs the splash screens, opening, game and closing logo in the order defined by `PLAY.BAT`. See the [changelog](CHANGELOG.md) and [controls, supported revision and tests](docs/port.md).

## Build

Follow the [project prerequisites](../../README.md#build). From the repository root in PowerShell, run

```powershell
$env:UV_PROJECT_ENVIRONMENT = ".work/venv-windows"
$game = Read-Host "FQ4 game directory"
uv run --locked build.py fq4 --game "$game" --verify
```

Copy `.work/fq4/win-amd64/release/bin/Fq4Native.exe` and its two [audio DLLs](../../docs/build.md#audio-and-midi) into a writable copy of the game directory. Keep the four save slots beside the executable. See [build options](../../docs/build.md) for installation and testing.

## CREDIT

- Original game by Kure Software Koubou. Traditional Chinese release by Hwaei International.
- pcrecomp translates the DOS code. SDL3 provides desktop input, graphics and audio. Nuked-OPL3 synthesizes FM music. Tests use Unicorn to run original DOS routines.

## LICENSE

The port code uses the [project MIT license](../../LICENSE). Original game content belongs to its rights holders. Run `Fq4Native.exe --licenses` to view the dependency notices.
