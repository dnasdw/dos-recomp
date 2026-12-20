# 嬉笑春秋

## Description

This [DOS Ports](../../README.md) port statically recompiles the 1995 strategy board game from your DOS installation. It runs PLAY.EXE and six animation programs as one desktop executable with 320 × 200 VGA graphics, mouse controls, FM music, digital effects and five save slots. See the [changelog](CHANGELOG.md) and [controls and verification notes](docs/port.md).

## Build

Use the [desktop launcher](../../docs/build.md) from the repository root.

```powershell
.\build.cmd xxwar --game "D:\DOS\XXWAR" --package-assets --test
```

For a separate Windows x64 copy, start with a fresh writable folder. Copy the contents of `.work/xxwar/generated/assets/` there, then add `XXWarNative.exe`, `SDL3.dll`, `nuked_opl3.dll` and `dosports.ini` from `.work/xxwar/win-amd64/x86_64-windows-gnu/release/bin/`. Launch `XXWarNative.exe`. Keep existing `WDATA-A.DAT` through `WDATA-E.DAT` when updating a playable copy.

The tests expect the shipped Qin opening. See the [fixture requirements](docs/port.md#verification) if you have already saved over it.

## CREDIT

P.S. created the original game. The port uses pcrecomp, Capstone and Unicorn for translation and verification, and SDL3 and Nuked OPL3 for the desktop host.

## LICENSE

The [MIT license](../../LICENSE) covers the port. The game belongs to its rights holders. Keep generated code, executables and game data private. Run `XXWarNative.exe --licenses` to see dependency notices.
