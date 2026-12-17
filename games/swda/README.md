# Xuan-Yuan Sword Gaiden: Dance of the Maple Leaves (轩辕剑外传：枫之舞)

## Description

This [DOS Ports](../../README.md) desktop port statically recompiles the version launched by `SWDA.EXE`. It runs the opening board, exploration and battles using the original assets. See the [changelog](CHANGELOG.md) and [controls, revision and test coverage](docs/port.md).

## Build

Follow the [project prerequisites](../../README.md#build). Run from the repository root in PowerShell.

```powershell
$env:UV_PROJECT_ENVIRONMENT = ".work/venv-windows"
$game = Read-Host "SWDA game directory"
uv run --locked build.py swda --game "$game" --verify
```

Windows builds produce `.work/swda/win-amd64/release/bin/SwdaNative.exe`. Run it beside the DOS files in a copy with a writable `SAVE` directory. The optional [installation step](../../docs/build.md) copies `SwdaNative.exe` and its two [audio DLLs](../../docs/build.md#audio-and-midi). It preserves `SWDA.EXE`. The native game uses the same slots as DOS. The [verification suite](docs/testing.md) creates separate saves and never uses your existing slots.

## CREDIT

- Original game by Softstar Entertainment.
- [pcrecomp](https://github.com/sp00nznet/pcrecomp) provides the 16-bit lifter and runtime. SDL3 supplies desktop services and Nuked-OPL3 synthesizes OPL audio. Unicorn runs the DOS rendering reference in tests.

## LICENSE

The port code uses the project [MIT License](../../LICENSE). Original game content belongs to its rights holders. Run `SwdaNative.exe --licenses` to view the project and dependency notices.
