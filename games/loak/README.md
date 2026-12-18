# Lords of Ancient Kingdom (古文明霸王传)

## Description

This [DOS Ports](../../README.md) desktop port statically recompiles the 1998 Traditional Chinese DOS/4GW release of *Lords of Ancient Kingdom*, version 1.2b. It runs the original campaigns and local versus mode with SDL3 video and input, digital effects and two mixed-mode CDs. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md).

## Build

Follow the [project prerequisites](../../README.md#build). Keep both disc images, CUE sheets and Ogg tracks together in the original `CD` directory. From the repository root in PowerShell, run

```powershell
$game = Read-Host "Original LOAK directory"
.\build.cmd loak --game "$game" --package-assets --test
```

Copy the contents of `.work/loak/generated/assets/` into a new writable folder. Add `LoakPort.exe`, `SDL3.dll` and `nuked_opl3.dll` from `.work/loak/win-amd64/x86_64-windows-gnu/release/bin/`. Start `LoakPort.exe`. The package starts with an empty `SAVE` directory. Keep the original installation separate.

The [full verification suite](docs/port.md#coverage) also needs the stock configuration and three matching original saves. See [build options](../../docs/build.md).

## CREDIT

- Original game by U&J Technology.
- pcrecomp supplies the LE loader, static translation and DOS32 runtime. Capstone decodes instructions and Unicorn executes reference cases.
- SDL3 provides desktop video, audio and input. See [DOS Ports credits](../../README.md#credit) for audio dependencies.

## LICENSE

The port code uses the [project MIT license](../../LICENSE). The original game and media belong to their respective rights holders. Run `LoakPort.exe --licenses` for dependency notices.
