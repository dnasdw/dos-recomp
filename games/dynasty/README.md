# Magic Dynasty (风雪江山)

## Description

This [DOS Ports](../../README.md) desktop port statically recompiles the August 1996 Chinese release of Magic Dynasty, version 1.0. It runs the original twelve missions with VGA graphics, keyboard and mouse input, digital effects and music. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md).

## Build

Use the [project prerequisites](../../README.md#build) and a complete original installation. From the repository root in PowerShell, run

```powershell
.\build.cmd dynasty --game "D:\DOS\DYNASTY" --package-assets --test
```

Copy the contents of `.work/dynasty/generated/assets/` to a private, writable game folder. Add `DynastyPort.exe`, `SDL3.dll` and `nuked_opl3.dll` from `.work/dynasty/win-amd64/x86_64-windows-gnu/release/bin/`. Launch `DynastyPort.exe` there. Keep the original directory separate. See [build and test](../../docs/build.md) for more options.

## CREDIT

- Original game by 元康國際.
- pcrecomp loads the DOS/4GW image and translates it to C. Capstone decodes instructions and Unicorn runs the x86 reference tests.
- SDL3 handles display, input and sound. See the [shared credits](../../README.md#credit) for the audio libraries.

## LICENSE

The port uses the [project MIT license](../../LICENSE). Original game files belong to their respective rights holders. Do not distribute the game files or generated binaries. Run `DynastyPort.exe --licenses` for dependency notices.
