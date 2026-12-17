# Empire of the Angel II (天使帝国 II)

## Description

This [DOS Ports](../../README.md) game builds Angel II from the DOS edition launched by `PLAY.COM`. Desktop builds share DOS save slots. Web and mobile builds keep saves in private storage. See the [changelog](CHANGELOG.md) and [controls and save files](docs/playing.md).

## Build

See [Linux, WebAssembly, Android, macOS and iOS](docs/platforms.md). For Windows, follow the [project prerequisites](../../README.md#build). Run these commands from the repository root with the directory containing `PLAY.COM`, `GO.EXE` and the original SWF resources.

```powershell
$env:UV_PROJECT_ENVIRONMENT = ".work/venv-windows"
$game = Read-Host "Empire of the Angel II directory"
uv run --locked build.py angel2 --game "$game" --verify --install
```

The build produces `.work/angel2/win-amd64/release/bin/Angel2.exe`. The command runs the regression suite and copies the game executable and its two [audio DLLs](../../docs/build.md#audio-and-midi) into the supplied directory. Omit `--install` to keep them in the build tree.

See [CMake build steps](../../docs/build.md), [recompilation notes](docs/recompilation.md) and [test coverage](docs/testing.md).

## CREDIT

- Original game by Softstar Entertainment.
- [SDL3](https://libsdl.org/) handles video, sound, input and file access. [CPM.cmake](https://github.com/cpm-cmake/CPM.cmake) manages native dependencies. [uv](https://docs.astral.sh/uv/) manages Python and Unicorn.
- [pcrecomp](https://github.com/sp00nznet/pcrecomp) supplies the 16-bit decoder, lifter, CPU helpers and OPL interface.
- [Unicorn](https://www.unicorn-engine.org/) handles unpacking and reference checks. See the [audio credits](../../README.md#credit) for Nuked-OPL3, FluidLite and ymfm.

## LICENSE

The port code uses the project [MIT License](../../LICENSE). The game and its resources remain the property of their rights holders. Run `Angel2.exe --licenses` for project and dependency notices. Use `./Angel2 --licenses` on Linux and macOS.
