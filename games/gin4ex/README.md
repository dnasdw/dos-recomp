# Legend of the Galactic Heroes IV EX (银河英雄传说 IV EX)

## Description

This [DOS Ports](../../README.md) desktop port statically recompiles the Traditional Chinese DOS CD release. The native executable reads `G4X.iso` directly and uses the original mouse callbacks, FM drivers and save format. See the [changelog](CHANGELOG.md) and [controls, supported revision and test coverage](docs/port.md).

## Build

Follow the [project prerequisites](../../README.md#build). From the repository root in PowerShell, run

```powershell
$env:UV_PROJECT_ENVIRONMENT = ".work/venv-windows"
$game = Read-Host "Original GIN4EX directory"
uv run --locked build.py gin4ex --game "$game" --package-assets --verify
```

Copy `.work/gin4ex/win-amd64/release/bin/Gin4exNative.exe`, its two [audio DLLs](../../docs/build.md#audio-and-midi) and the contents of `.work/gin4ex/generated/assets/` into the same writable folder. Launch the executable there and select FM. Keep this folder separate from build output to preserve your saves. See [build options](../../docs/build.md).

## CREDIT

- Original game by Bothtec, based on Yoshiki Tanaka's novels.
- pcrecomp translates the DOS code. SDL3 provides input, graphics and audio. Nuked-OPL3 synthesizes FM music. The regression tests use Unicorn for DOS comparisons.

## LICENSE

The port code uses the [project MIT license](../../LICENSE). Original game content belongs to its respective rights holders. Run `Gin4exNative.exe --licenses` for dependency notices.
