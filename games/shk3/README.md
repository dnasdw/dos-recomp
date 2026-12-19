# SHK3 (侠客英雄传3)

## Description

This [DOS Ports](../../README.md) port statically recompiles the Simplified
Chinese two-disc DOS release. See the [changelog](CHANGELOG.md) and
[coverage notes](docs/port.md).

## Build

From the repository root, supply the original installation with both disc
images and audio tracks under `CD/`.

```powershell
.\build.cmd shk3 --game "D:\DOS\SHK3" --test
```

The [build guide](../../docs/build.md) covers installation and build options.
The [full suite](docs/port.md#coverage) also needs the five matching saves.

## CREDIT

The game belongs to its original creators. The port uses pcrecomp and SDL3.

## LICENSE

The [project license](../../LICENSE) covers the port code. No original game files are included.
