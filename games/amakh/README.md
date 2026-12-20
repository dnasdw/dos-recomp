# 阿曼尼斯开国启示录：革命 (Amaranth KH)

## Description

This [DOS Ports](../../README.md) game builds the real-mode DOS edition from an original installation. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md).

## Build

From the repository root on Windows, run

```powershell
.\build.cmd amakh --game "D:\DOS\AMAKH" --test
```

The executable is `.work/amakh/win-amd64/x86_64-windows-gnu/release/bin/AmakhNative.exe`. Keep it with SDL3.dll, nuked_opl3.dll, dosports.ini and the original data files in a writable folder. The build leaves the input folder untouched.

Use the [desktop build instructions](../../docs/build.md) for other options. Run `AmakhNative.exe --licenses` for the third-party notices.

## CREDIT

- FUGA System developed the original game.
- pcrecomp provides the x86 translator and runtime. SDL3 and Nuked-OPL3 provide desktop output.

## LICENSE

The port code uses the [MIT license](../../LICENSE). The original game remains the property of its rights holders.
