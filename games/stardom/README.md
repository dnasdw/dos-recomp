# Stardom (明星志願)

## Description

This [DOS Ports](../../README.md) port builds one desktop executable from the Traditional Chinese DOS release of Stardom. It includes the opening, management game and weekly events. See the [changelog](CHANGELOG.md) and [controls, supported release and tests](docs/port.md).

## Build

Follow the [project prerequisites](../../README.md#build). From the repository root in PowerShell, run

```powershell
$game = Read-Host "Original STARDOM directory"
.\build.cmd stardom --game "$game" --test --package-assets
```

Copy the contents of `.work/stardom/generated/assets/` into a writable directory with `StardomNative.exe` and its [runtime libraries](../../docs/build.md#audio-and-midi) from the printed build directory. To keep existing saves, copy the original `.SSS` files there too. Launch `StardomNative.exe`.

## CREDIT

Softstar Entertainment developed the original game. The port uses pcrecomp, SDL3 and Nuked-OPL3. Unicorn runs the DOS reference tests.

## LICENSE

The port uses the project [MIT License](../../LICENSE). Game content belongs to its rights holders. Run `StardomNative.exe --licenses` for dependency notices.
