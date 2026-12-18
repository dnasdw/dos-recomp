# The Legend of Heroes IV: A Tear of Vermilion (英雄传说 IV 朱红血)

## Description

This [DOS Ports](../../README.md) desktop port statically recompiles the Traditional Chinese DOS CD release. It runs the publisher logo, resident drivers, menu, opening, field and battle program, and ending. See the [changelog](CHANGELOG.md) and [disc layout, controls and coverage](docs/port.md).

## Build

Run from the repository root after following the [build instructions](../../README.md#build).

```powershell
.\build.cmd ed4 --game "D:\DOS\ED4" --package-assets --verify
```

Copy the contents of `.work/ed4/generated/assets/` to a writable play directory. Add `Ed4Native.exe`, `SDL3.dll` and `nuked_opl3.dll` from `.work/ed4/win-amd64/x86_64-windows-gnu/release/bin/` and launch `Ed4Native.exe`. The package includes the sound configuration and leaves existing DOS saves in place.

## CREDIT

- Original game by Nihon Falcom.
- pcrecomp translates DOS code. SDL3 provides the desktop window, input and audio. [stb_vorbis](https://github.com/nothings/stb) by Sean Barrett decodes CD music. Unicorn runs the original unpacker during generation and DOS code during reference tests.

## LICENSE

Port code uses the [project MIT license](../../LICENSE). The original game, data and music belong to their respective rights holders. Run `Ed4Native.exe --licenses` for dependency notices.
