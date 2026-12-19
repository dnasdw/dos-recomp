# 魔界之泉 外传 ～动乱的魔都～ (GSE)

## Description

This [DOS Ports](../../README.md) port statically recompiles the Traditional Chinese DOS release launched by `PLAY.BAT`. It runs the original game's settings, opening, campaigns, tactical battles, town services, interludes and eight ending programs. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md) for the supported release, controls, saves and test scope.

## Build

Follow the [project prerequisites](../../README.md#build) and run the following command from the repository root in PowerShell.

```powershell
.\build.cmd gse --game "D:\DOS\GSE" --verify
```

The [Windows x64 build](../../docs/build.md) produces `GseNative.exe` in `.work/gse/win-amd64/x86_64-windows-gnu/release/bin/`. Copy the executable and the libraries named in `audio-libraries.txt` into a writable copy of the game directory. Keep the `DATA` folder, including existing saves, together with the other original resources.

## CREDIT

The original game supplies the DOS programs, scripts, graphics, sound and fonts. [pcrecomp](https://github.com/soarqin/pcrecomp) provides DOS image loading, code discovery, lifting and CPU helpers. The shared host uses SDL3, Nuked-OPL3 and the Fat Man MIDI bank. Unicorn runs the DOS side of the comparison tests.

## LICENSE

The port uses the project [MIT License](../../LICENSE). No original game data is distributed. Run `GseNative.exe --licenses` for dependency notices.
