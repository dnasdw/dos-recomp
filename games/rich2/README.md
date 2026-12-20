# Richman 2 (大富翁 2)

## Description

This [DOS Ports](../../README.md) desktop port statically recompiles the Traditional Chinese DOS release. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md).

## Build

Run from the project root on Windows with the original game directory.

```powershell
.\build.cmd rich2 --game "D:\DOS\RICH2" --test
```

The Windows x64 output is `.work/rich2/win-amd64/x86_64-windows-gnu/release/bin/`. Copy `Rich2Native.exe`, `SDL3.dll`, `nuked_opl3.dll` and `dosports.ini` to a writable copy of the game and launch `Rich2Native.exe`. See [runtime libraries](../../docs/build.md#audio-and-midi) and [verification](docs/port.md#reproduction-and-baseline).

## CREDIT

Softstar created the original game. The port uses pcrecomp, SDL3 and Nuked-OPL3. Unicorn runs the outer unpackers during generation and provides the DOS reference for tests.

## LICENSE

The port uses the [MIT License](../../LICENSE). Original game content belongs to its rights holders. Run `Rich2Native.exe --licenses` for third-party notices.
