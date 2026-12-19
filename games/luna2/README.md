# Lunatic Dawn II (俠客遊 II)

## Description

This [DOS Ports](../../README.md) desktop port statically compiles the Traditional Chinese DOS edition of Lunatic Dawn II. It requires the original installation, including LUNA2.EXE, the game data, sound settings and all ten save directories. See the [changelog](CHANGELOG.md) and [verification notes](docs/port.md).

## Build

Follow the [project prerequisites](../../README.md#build). From the repository root in PowerShell, run

```powershell
$game = Read-Host "Original LUNA2 directory"
uv run --locked build.py luna2 --game "$game" --test
```

Make a writable copy of the complete game directory. Copy `Luna2Native.exe`, `SDL3.dll` and `nuked_opl3.dll` from `.work/luna2/win-amd64/x86_64-windows-gnu/release/bin/` into the copy and run `Luna2Native.exe`. Keep the entire contents of a save slot together when moving saves. Back up existing saves before playing.

## CREDIT

- The original game, text, graphics and audio belong to their respective creators.
- pcrecomp supplies the DOS translation tools and runtime. Unicorn runs the DOS reference tests.
- See [DOS Ports credits](../../README.md#credit) for the platform and audio libraries.

## LICENSE

The port code uses the [project MIT license](../../LICENSE). No rights to the original game are granted. Run `Luna2Native.exe --licenses` for dependency notices.
