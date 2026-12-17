# DOS Ports

## Description

DOS Ports builds games for desktop, web and mobile from original DOS installations using static recompilation. Each game has its own generator, runtime integration, tests and documentation. The repository contains no game data or generated code.

| Game | Build ID | Changes |
| --- | --- | --- |
| [Empire of the Angel II (天使帝国 II)](games/angel2/README.md) | `angel2` | [Changelog](games/angel2/CHANGELOG.md) |
| [Xuan-Yuan Sword Gaiden: Dance of the Maple Leaves (轩辕剑外传：枫之舞)](games/swda/README.md) | `swda` | [Changelog](games/swda/CHANGELOG.md) |
| [Uncharted Waters II: New Horizons (大航海时代 II)](games/koukai2/README.md) | `koukai2` | [Changelog](games/koukai2/CHANGELOG.md) |
| [First Queen IV (魔域传说 IV)](games/fq4/README.md) | `fq4` | [Changelog](games/fq4/CHANGELOG.md) |
| [Dark Seraphim (黑暗天使)](games/darkag/README.md) | `darkag` | [Changelog](games/darkag/CHANGELOG.md) |
| [Sangokushi Eiketsuden (三国志英杰传)](games/reko3/README.md) | `reko3` | [Changelog](games/reko3/CHANGELOG.md) |
| [Taikou Risshiden (太阁立志传)](games/taikou/README.md) | `taikou` | [Changelog](games/taikou/CHANGELOG.md) |
| [Richman 3 (大富翁 3)](games/rich3/README.md) | `rich3` | [Changelog](games/rich3/CHANGELOG.md) |
| [Legend of the Galactic Heroes IV EX (银河英雄传说 IV EX)](games/gin4ex/README.md) | `gin4ex` | [Changelog](games/gin4ex/CHANGELOG.md) |
| [Romance of the Three Kingdoms IV with Power Up Kit (三国志 IV 威力加强版)](games/san4pk/README.md) | `san4pk` | [Changelog](games/san4pk/CHANGELOG.md) |

## Build

Use [uv](https://docs.astral.sh/uv/), Git, CMake 3.24 or newer, Ninja and a C/C++ compiler. Windows uses LLVM with Clang and LLD, Visual Studio C++ Build Tools and the Windows SDK. See [Angel II platforms](games/angel2/docs/platforms.md) for Linux, WebAssembly, Android, macOS and iOS. Run the following Windows commands from the repository root.

```powershell
$env:UV_PROJECT_ENVIRONMENT = ".work/venv-windows"
$game = Read-Host "Original DOS game directory"
uv run --locked build.py angel2 --game "$game" --test
```

uv selects Python 3.12 and installs Unicorn from `uv.lock`. CPM.cmake prepares pcrecomp, SDL3, Nuked-OPL3 and FluidLite. Generation and compilation take place under `.work/`. Add `--install` to copy the executable and its runtime shared libraries to the supplied directory after the requested tests pass.

Use [`--scale N`](docs/build.md#desktop-window-size) on the desktop game executable to choose the initial window size, and [`--soundfont PATH`](docs/build.md#audio-and-midi) for General MIDI SoundFont playback. See [Build options and manual CMake steps](docs/build.md) and [Adding a game](docs/adding-a-game.md).

## CREDIT

- [CPM.cmake](https://github.com/cpm-cmake/CPM.cmake) manages the native dependencies. [SDL3](https://libsdl.org/) provides the platform interfaces.
- [pcrecomp](https://github.com/sp00nznet/pcrecomp) by sp00nz and contributors provides the x86 lifter and runtime components.
- [Unicorn](https://www.unicorn-engine.org/) runs selected DOS routines during generation and testing.
- [Nuked-OPL3](https://github.com/nukeykt/Nuked-OPL3) by Nuke.YKT (LGPL-2.1-or-later, dynamically linked) provides cycle-accurate Yamaha YMF262 (OPL3) synthesis on desktop and Android.
- [FluidLite](https://github.com/divideconcept/FluidLite) by Robin Lobel and FluidSynth contributors (LGPL-2.1-or-later, dynamically linked) provides SF2/SF3 General MIDI synthesis on desktop and Android.
- [ymfm](https://github.com/aaronsgiles/ymfm) by Aaron Giles (BSD-3-Clause) provides the static-platform OPL3 fallback for WebAssembly and iOS.

## LICENSE

The project code uses the [MIT License](LICENSE). Third-party components retain their respective licenses. Original games and the game content embedded in local builds belong to their respective rights holders.
