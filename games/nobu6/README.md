# Nobunaga's Ambition VI (信长之野望6 天翔记)

## Description

This [DOS Ports](../../README.md) port statically recompiles the Traditional Chinese DOS release of 信長之野望・天翔記. It follows the 640×480 TENSHOU.COM startup path. See the [changelog](CHANGELOG.md) and [playing and testing guide](docs/port.md).

## Build

Run from the repository root in PowerShell with the original game directory.

```powershell
.\build.cmd nobu6 --game "D:\DOS\NOBU6" --test --package-assets
```

For a separate Windows copy, put `Nobu6Native.exe`, `SDL3.dll` and `nuked_opl3.dll` from `.work/nobu6/win-amd64/x86_64-windows-gnu/release/bin/` beside the contents of `.work/nobu6/generated/assets/` in a writable directory. Copy `SAVEDAT.NB6` there to keep existing campaigns. See [build options](../../docs/build.md).

## CREDIT

KOEI created the original game. The port uses pcrecomp for x86 translation, SDL3 for desktop services and Nuked-OPL3 for FM synthesis. The reference tests use Unicorn.

## LICENSE

The port code uses the [MIT License](../../LICENSE). The original content belongs to its rights holders. Run `Nobu6Native.exe --licenses` to see dependency notices.
