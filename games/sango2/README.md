# 吞食天地 II

## Description

This [DOS Ports](../../README.md) port builds a native executable from the Traditional Chinese DOS edition. Supply the directory containing `MAIN.EXE`, `SANGOKU2.EXE`, `FIGHT.EXE`, the introduction and ending programs, game data and `SAVEFILE`. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md).

## Build

From the repository root on Windows, run

```powershell
.\build.cmd sango2 --game "D:\DOS\SANGO2" --test
```

Copy `Sango2Native.exe`, `SDL3.dll` and `nuked_opl3.dll` from `.work/sango2/win-amd64/x86_64-windows-gnu/release/bin/` into a writable copy of the game directory. Start `Sango2Native.exe`. Keep a backup of `SAVEFILE` before replacing a slot.

## CREDIT

- The original game, artwork, music and text belong to their respective creators.
- pcrecomp supplies the static translator and CPU helpers. Unicorn runs the original unpackers during generation and executes reference instructions in tests.
- See [DOS Ports credits](../../README.md#credit) for the platform and audio libraries.

## LICENSE

The port code uses the [project MIT license](../../LICENSE). No rights to the game or its data are granted. Run `Sango2Native.exe --licenses` to view dependency notices.
