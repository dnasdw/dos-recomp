# The Millionaire of 3 Kingdoms II (富甲天下 2)

## Description

This [DOS Ports](../../README.md) port builds a native desktop executable from the Traditional Chinese DOS release. It prefers version 1.07 when both revisions are present. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md) for controls, original files and test coverage.

## Build

From the repository root on Windows, run

```powershell
.\build.cmd m3k2 --game "D:\DOS\M3K2" --package-assets --test
```

Copy the contents of `.work/m3k2/generated/assets/` into a new writable directory. Add `M3k2Port.exe`, `SDL3.dll` and `nuked_opl3.dll` from `.work/m3k2/win-amd64/x86_64-windows-gnu/release/bin/`. Copy any saves you want to keep playing into the same directory. Run `M3k2Port.exe`.

## CREDIT

- Original game by T-Time Technology (光譜資訊).
- pcrecomp provides the LE loader, static translator and DOS32 runtime. The reference tests use Unicorn.
- See [DOS Ports credits](../../README.md#credit) for SDL3 and audio dependencies.

## LICENSE

The [project MIT license](../../LICENSE) covers the port code. The original game and assets remain the property of their respective rights holders. Run `M3k2Port.exe --licenses` for dependency notices.
