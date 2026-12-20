# Dune (沙丘魔堡)

## Description

A static recompilation of the Chinese DOS floppy release for [DOS Ports](../../README.md). See the [changelog](CHANGELOG.md) and [port notes](docs/port.md) for the supported revision, controls, prepared saves and test results.

## Build

From the repository root on Windows, run

```powershell
.\build.cmd dune --game "D:\DOS\DUNE" --test
```

Keep `DuneNative.exe`, the [runtime libraries](../../docs/build.md#audio-and-midi) and the original resources together in a writable copy of the game directory. Launch `DuneNative.exe` directly. Back up the saves before playing. The game writes automatic checkpoints.

## CREDIT

Cryo Interactive developed Dune. See [DOS Ports credits](../../README.md#credit) for the translation and runtime dependencies.

## LICENSE

The port code uses the [MIT license](../../LICENSE). Run `DuneNative.exe --licenses` to see the bundled notices. The original game and resources belong to their respective rights holders.
