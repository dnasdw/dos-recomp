# 剑侠情缘 (Jian Xia Qing Yuan)

## Description

A [DOS Ports](../../README.md) static recompilation of the Chinese DOS release.
See the [port notes](docs/port.md) for controls, supported files and verification.
See the [changelog](CHANGELOG.md) for changes.

## Build

Install NASM and DOSBox Staging on PATH for extraction. From the project root run

```powershell
.\build.cmd jxqy --game "D:\DOS\JXQY" --test
```

Run `JxqyNative.exe` beside the original resources, with the DLLs listed in
`audio-libraries.txt`. Keep the CD, FIGHT, NPC and VOC subdirectories intact.
The executable does not need DOSBox. Use `--licenses` to display third-party notices.

## CREDIT

Original game by Kingsoft. See the [project credits](../../README.md#credit).

## LICENSE

The port code uses the [MIT license](../../LICENSE). Game content belongs to its original rights holders.
