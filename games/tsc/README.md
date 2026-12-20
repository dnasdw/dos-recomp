# The Supreme Corporation (世纪末商业革命)

## Description

This [DOS Ports](../../README.md) desktop port statically recompiles the Traditional Chinese DOS/4GW version 2.16 of The Supreme Corporation. It plays the publisher logo and illustrated introduction before starting MAIN.EXE with 640 by 480 VESA graphics, mouse and keyboard input, music and digital effects. See the [changelog](CHANGELOG.md) and [controls and verification notes](docs/port.md).

## Build

From the project root on Windows, run

```powershell
.\build.cmd tsc --game "D:\DOS\TSC" --test
```

Keep TscPort.exe, its runtime libraries and dosports.ini together with a copy of the original resources. Use `TscPort.exe --licenses` for notices. See the [build guide](../../docs/build.md) for options.

## CREDIT

T-Time created the original game. pcrecomp translates the relocated LE image. SDL3 provides video, audio and input. The x86 reference tests use Unicorn.

## LICENSE

See the [project license](../../LICENSE). Original game data is not included.
