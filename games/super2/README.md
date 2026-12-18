# Super 2 (超时空英雄传说 2 复仇魔神)

## Description

This [DOS Ports](../../README.md) desktop port statically recompiles the 1997 Traditional Chinese DOS/4GW CD release of *Super 2*, version 1.7. It runs the original single-player game with SDL3 video and input, digital effects, MIDI and CD music. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md).

## Build

Follow the [project prerequisites](../../README.md#build). From the repository root in PowerShell, select the original directory containing `SUPER2.EXE`, the data files, `DRV` and `CD`.

```powershell
$game = Read-Host "Original SUPER2 directory"
.\build.cmd super2 --game "$game" --package-assets --test
```

Copy the contents of `.work/super2/generated/assets/` to a new writable play directory. Add `Super2Port.exe`, `SDL3.dll` and `nuked_opl3.dll` from `.work/super2/win-amd64/x86_64-windows-gnu/release/bin/`. Start `Super2Port.exe`. Keep this folder separate from the original installation. The package starts with ten empty slots.

The [full suite](docs/port.md#coverage) also needs the matching palace saves and their index. See [build options](../../docs/build.md).

## CREDIT

- Original game by U&J Technology.
- pcrecomp provides the LE loader, x86 translation and DOS32 runtime. Capstone decodes instructions and Unicorn runs the reference tests.
- SDL3 supplies the desktop platform. See [DOS Ports credits](../../README.md#credit) for audio dependencies.

## LICENSE

The port code uses the [project MIT license](../../LICENSE). The original game, artwork and music belong to their respective rights holders. Run `Super2Port.exe --licenses` for dependency notices.
