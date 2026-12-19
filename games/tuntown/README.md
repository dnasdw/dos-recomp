# TunTown (阿猫阿狗)

## Description

This [DOS Ports](../../README.md) desktop port statically recompiles the Traditional Chinese DOS/4GW release of *TunTown*. It uses SDL3 for display, keyboard, mouse and audio. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md).

## Build

Follow the [project prerequisites](../../README.md#build). In PowerShell at the repository root, run

```powershell
$game = Read-Host "Original TUNTOWN directory"
.\build.cmd tuntown --game "$game" --package-assets --test
```

Copy the contents of `.work/tuntown/generated/assets/` to a new writable folder. Add `TunTownPort.exe`, `SDL3.dll` and `nuked_opl3.dll` from `.work/tuntown/win-amd64/x86_64-windows-gnu/release/bin/`. Start `TunTownPort.exe`. The package has an empty `SAVE` directory. Copy both files of each save you want to keep playing into that directory.

The [full verification suite](docs/port.md#coverage) requires matching saves and settings. See [build options](../../docs/build.md).

## CREDIT

- Original game by DOMO Studio, Softstar Entertainment.
- pcrecomp supplies the LE loader, static translation and DOS32 runtime. Capstone decodes the original code. Unicorn runs the reference blocks in tests.
- See [DOS Ports credits](../../README.md#credit) for SDL3 and audio dependencies.

## LICENSE

The port code uses the [project MIT license](../../LICENSE). The original game and assets belong to their respective rights holders. Run `TunTownPort.exe --licenses` for dependency notices.
