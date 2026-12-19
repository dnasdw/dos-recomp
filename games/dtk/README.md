# Dragon Sango (龙腾三国)

## Description

This [DOS Ports](../../README.md) port statically recompiles the Traditional Chinese DOS release. One desktop executable runs the opening, campaign and ending. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md) for controls, supported files and testing limits.

## Build

Use a complete installation. From the repository root on Windows x64, run

```powershell
.\build.cmd dtk --game "D:\DOS\DTK" --package-assets --test
```

Copy the contents of `.work/dtk/generated/assets/` to a private writable folder. Add `DtkPort.exe`, `SDL3.dll`, `nuked_opl3.dll` and `dosports.ini` from `.work/dtk/win-amd64/x86_64-windows-gnu/release/bin/`. Start `DtkPort.exe` there. Preserve existing saves when updating. See [build and test](../../docs/build.md) for build options.

## CREDIT

- Original game by 太極工作室.
- pcrecomp loads the LE programs and translates the x86 instructions to C. Capstone decodes instructions and Unicorn runs reference tests.
- SDL3 provides display, sound and input. See the [shared credits](../../README.md#credit).

## LICENSE

The port code uses the [MIT license](../../LICENSE). Game files and the content embedded in local builds belong to the original rights holders. Keep these files private. Run `DtkPort.exe --licenses` for dependency notices.
