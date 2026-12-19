# Hiōden II (绯王传2)

## Description

This [DOS Ports](../../README.md) port statically recompiles the Traditional Chinese DOS edition. The resident launcher loads the game, story sequences, opening and ending. The desktop build uses SDL3 for display, mouse, keyboard and audio. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md).

## Build

Follow the [build prerequisites](../../README.md#build). From the repository root, run

```powershell
.\build.cmd hio2 --game "D:\DOS\HIO2" --test
```

For Windows x64, copy `Hio2Native.exe`, `SDL3.dll` and `nuked_opl3.dll` from `.work/hio2/win-amd64/x86_64-windows-gnu/release/bin/` into a fresh, writable copy of the full game directory. Keep the DOS executables there. Start `Hio2Native.exe`. The game updates its saves and temporary files in that copy.

See [verification requirements and coverage](docs/port.md#coverage) for the full suite.

## CREDIT

- The original game and Traditional Chinese localization belong to their respective creators.
- pcrecomp supplies the DOS loader and 16-bit static translation. Unicorn runs the DOS reference comparisons.
- See [project credits](../../README.md#credit) for SDL3 and the audio dependencies.

## LICENSE

The port code uses the [project MIT license](../../LICENSE). The original game data and executables are required separately. Run `Hio2Native.exe --licenses` for dependency notices.
