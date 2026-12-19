# Emperor (皇帝)

## Description

This [DOS Ports](../../README.md) desktop port statically recompiles the Chinese DOS/4GW game from your copy of `SKING.EXE`. It runs the original game logic with 640 × 480 planar VGA graphics, mouse input, digital effects and five save slots. See the [changelog](CHANGELOG.md) and [controls and verification notes](docs/port.md).

## Build

From the repository root, follow the [build guide](../../docs/build.md) and supply the original installation.

```powershell
.\build.cmd emperor --game "D:\DOS\EMPEROR" --package-assets --verify
```

Copy the contents of `.work/emperor/generated/assets/` into a separate writable folder. Add `EmperorPort.exe`, `SDL3.dll`, `nuked_opl3.dll` and `dosports.ini` from `.work/emperor/win-amd64/x86_64-windows-gnu/release/bin/`. To resume an existing game, copy your `KING1.SAV` through `KING5.SAV` there before launching `EmperorPort.exe`.

## CREDIT

- The original game and resources come from the owner's installation.
- pcrecomp relocates the LE executable and lifts the x86 code to C. Capstone decodes instructions and Unicorn runs reference tests.
- SDL3 handles desktop display, input and audio. See the [project credits](../../README.md#credit).

## LICENSE

The port uses the [project MIT license](../../LICENSE). The original game belongs to its rights holders. Keep the assets and generated executables private. Run `EmperorPort.exe --licenses` for dependency notices.
