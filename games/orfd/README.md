# 天晴傳 (ORFD)

## Description

This [DOS Ports](../../README.md) desktop port statically recompiles the Traditional Chinese CD edition of *天晴傳*. It runs the original launcher, title, field, battles, two minigames and both movie programs with SDL3 video, keyboard input, Sound Blaster effects and CD music. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md).

## Build

Follow the [project prerequisites](../../README.md#build). Keep the installed files, single BIN image and CUE sheet together in the original directory. From the repository root, run

```powershell
.\build.cmd orfd --game "D:\DOS\ORFD" --package-assets --test
```

Create a separate writable play folder. Copy `OR.DAT` and `ORFD.BIN` from `.work/orfd/generated/assets/` and `OrfdNative.exe`, `SDL3.dll` and `nuked_opl3.dll` from `.work/orfd/win-amd64/x86_64-windows-gnu/release/bin/` into it. Run `OrfdNative.exe`. Copy existing `APPARE01.SAV` through `APPARE08.SAV` into that folder to continue a game.

The [full regression suite](docs/port.md#coverage) requires the matching original first save. See [build options](../../docs/build.md).

## CREDIT

- Original game and Chinese edition by TGL and Unalis.
- pcrecomp supplies DOS loading, static translation and CPU support. Unicorn executes DOS reference paths.
- SDL3 provides desktop video, input and audio. See [DOS Ports credits](../../README.md#credit).

## LICENSE

The port code uses the [project MIT license](../../LICENSE). Original game files and media belong to their respective rights holders. Run `OrfdNative.exe --licenses` for dependency notices.
