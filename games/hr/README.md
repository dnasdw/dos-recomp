# High Reward (高报酬战将)

## Description

This [DOS Ports](../../README.md) port statically translates the Traditional Chinese DOS game from your installation. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md).

## Build

From the repository root in PowerShell, run

```powershell
.\build.cmd hr --game "D:\DOS\HR" --test
```

The Windows x64 build appears in `.work/hr/win-amd64/x86_64-windows-gnu/release/bin/`. Copy `HrNative.exe`, the [runtime libraries](../../docs/build.md#audio-and-midi) and `dosports.ini` into a writable copy of the game folder. Keep the original assets and saves beside the executable.

## CREDIT

Original game © 1994 by the creators credited in the game and ENIX. The port uses pcrecomp for translation, SDL3 for desktop integration and Unicorn for reference tests.

## LICENSE

The port code uses the [project MIT license](../../LICENSE). Original game data is not included. Run `HrNative.exe --licenses` for dependency notices.
