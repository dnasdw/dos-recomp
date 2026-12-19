# 七英雄物語 II

## Description

This [DOS Ports](../../README.md) desktop port statically recompiles the Traditional Chinese DOS edition of 七英雄物語 II and its resident Sound Blaster driver. It uses SDL3 for the 640 × 400 display, mouse input and audio. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md).

## Build

Follow the [project prerequisites](../../README.md#build). In PowerShell at the repository root, run

```powershell
$game = Read-Host "Original NANA2 directory"
.\build.cmd nana2 --game "$game" --package-assets --test
```

Copy the contents of `.work/nana2/generated/assets/` into a new writable directory. Add `Nana2Native.exe`, `SDL3.dll` and `nuked_opl3.dll` from `.work/nana2/win-amd64/x86_64-windows-gnu/release/bin/`. Launch `Nana2Native.exe`. Choose a display mode by moving the mouse up or down and clicking the left button. Right-click an empty square in battle to open the command menu.

Keep the save index and slot files together when moving saves. See [save files and verification](docs/port.md#save-files).

## CREDIT

- The original game, artwork, sound and text are credited in the game's ending sequence.
- pcrecomp provides the DOS loader, instruction lift and runtime. Capstone decodes DOS instructions and Unicorn runs the extraction and reference tests.
- See [DOS Ports credits](../../README.md#credit) for the display and audio dependencies.

## LICENSE

The port code uses the [project MIT license](../../LICENSE). The original game and its assets belong to their respective rights holders. Run `Nana2Native.exe --licenses` for dependency notices.
