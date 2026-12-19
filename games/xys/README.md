# Xuan Yuan Sheng Zhan Lu (轩辕圣战录)

## Description

This [DOS Ports](../../README.md) target translates the 32-bit game in MAP.EXE into native code. It uses the original Chinese resources, CD image and audio tracks. See the [port notes](docs/port.md) and [changelog](CHANGELOG.md).

## Build

From the repository root on Windows, run

```powershell
.\build.cmd xys --game "D:\DOS\xys" --test
```

Keep the CD directory and the installed data files together. See [Build and test](../../docs/build.md) for installation and verification. Run `XysPort.exe --licenses` to view third-party notices.

## CREDIT

The original game and artwork belong to their respective owners. The port uses pcrecomp, SDL3, stb_vorbis and the [shared dependencies](../../README.md#credit).

## LICENSE

The port code uses the [MIT License](../../LICENSE). Game data and generated code are excluded from the repository.
