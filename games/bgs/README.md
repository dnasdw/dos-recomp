# 灰石传说～魔界之泉～ (BGS)

## Description

This [DOS Ports](../../README.md) port statically recompiles the Traditional Chinese DOS game launched by `PLAY.BAT`. It runs the original launcher, title sequence, party management, battles and ending programs. See the [changelog](CHANGELOG.md) and [port notes](docs/port.md) for controls, supported files and verification limits.

## Build

Follow the [project prerequisites](../../README.md#build). From the repository root in PowerShell, point the build at the original game directory.

```powershell
.\build.cmd bgs --game "D:\DOS\BGS" --verify
```

The Windows x64 [build](../../docs/build.md) produces `BgsNative.exe` under `.work/bgs/win-amd64/x86_64-windows-gnu/release/bin/`. To play, put the executable and the libraries listed in `audio-libraries.txt` beside the resources in a writable copy. Preserve your original `USER0?.TBL` slots.

## CREDIT

The original end credits identify Pegasus Japan Corp. [pcrecomp](https://github.com/soarqin/pcrecomp) provides DOS code discovery, lifting and CPU helpers. SDL3 handles the display and input. The shared audio host uses Nuked-OPL3 and the Fat Man MIDI bank. Unicorn runs the original unpacker and the DOS side of comparison tests.

## LICENSE

The port uses the project [MIT License](../../LICENSE). No original game assets are included. Run `BgsNative.exe --licenses` for dependency notices.
