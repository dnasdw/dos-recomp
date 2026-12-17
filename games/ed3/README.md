# The Legend of Heroes III: The White Witch (英雄传说 III 白发魔女)

## Description

This [DOS Ports](../../README.md) desktop port statically recompiles the Traditional Chinese DOS CD release. The game runs the original menu, opening, scripts and sound drivers. It mounts `CD/ED3.cue` and plays the original Ogg Vorbis tracks alongside Sound Blaster effects. See the [changelog](CHANGELOG.md) and [controls, disc layout and test coverage](docs/port.md).

## Build

Follow the [project prerequisites](../../README.md#build). Run these commands in PowerShell from the repository root.

```powershell
$env:UV_PROJECT_ENVIRONMENT = ".work/venv-windows"
$game = Read-Host "Original ED3 directory"
uv run --locked build.py ed3 --game "$game" --package-assets --verify
```

Copy the contents of `.work/ed3/generated/assets/` into a writable play directory. Place `Ed3Native.exe` and `nuked_opl3.dll` from `.work/ed3/win-amd64/release/bin/` there and launch `Ed3Native.exe`. The asset package starts with an empty `SAVE` directory. See [build options](../../docs/build.md).

## CREDIT

- Original game by Nihon Falcom. Traditional Chinese DOS release by Tan Ton Nerw Information.
- pcrecomp translates the DOS programs. SDL3 provides graphics, keyboard input and audio. [stb_vorbis](https://github.com/nothings/stb) by Sean Barrett decodes the CD music. Unicorn runs DOS reference routines during verification.

## LICENSE

Port code uses the [project MIT license](../../LICENSE). The game and its music belong to their respective rights holders. Run `Ed3Native.exe --licenses` for dependency notices.
