# Super 2 SP (超时空英雄传说 2 外传 北方密使)

## Description

This [DOS Ports](../../README.md) desktop port statically recompiles the 1997 Traditional Chinese DOS/4GW release of *Super 2 SP*, version 1.3. It runs the original campaigns and local versus mode with SDL3 video and input, digital effects, MIDI and two mixed-mode CDs. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md).

## Build

Follow the [project prerequisites](../../README.md#build). Keep both disc images, CUE sheets and Ogg tracks together in the original `CD` directory. From the repository root in PowerShell, run

```powershell
$game = Read-Host "Original SUPER2SP directory"
.\build.cmd super2sp --game "$game" --package-assets --test
```

Copy the contents of `.work/super2sp/generated/assets/` into a new writable folder. Add `Super2SPPort.exe`, `SDL3.dll` and `nuked_opl3.dll` from `.work/super2sp/win-amd64/x86_64-windows-gnu/release/bin/`. Start `Super2SPPort.exe`. The package starts with an empty `SAVE` directory. Keep the original installation separate.

The [full verification suite](docs/port.md#coverage) also needs the three matching original saves. See [build options](../../docs/build.md).

## CREDIT

- Original game by U&J Technology.
- pcrecomp supplies the LE loader, static translation and DOS32 runtime. Capstone decodes instructions and Unicorn executes reference cases.
- SDL3 provides desktop video, audio and input. See [DOS Ports credits](../../README.md#credit) for audio dependencies.

## LICENSE

The port code uses the [project MIT license](../../LICENSE). The original game and media belong to their respective rights holders. Run `Super2SPPort.exe --licenses` for dependency notices.
