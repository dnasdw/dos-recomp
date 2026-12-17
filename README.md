# DOS Ports

## Description

DOS Ports builds games for desktop, web and mobile from original DOS installations using static recompilation. Each game has its own generator, runtime integration, tests and documentation. The repository contains no game data or generated code.

| Game | Build ID | Changes | Code coverage |
| --- | --- | --- | ---: |
| [Empire of the Angel II (天使帝国 II)](games/angel2/README.md) | `angel2` | [Changelog](games/angel2/CHANGELOG.md) |  |
| [Xuan-Yuan Sword Gaiden: Dance of the Maple Leaves (轩辕剑外传：枫之舞)](games/swda/README.md) | `swda` | [Changelog](games/swda/CHANGELOG.md) |  |
| [Uncharted Waters II: New Horizons (大航海时代 II)](games/koukai2/README.md) | `koukai2` | [Changelog](games/koukai2/CHANGELOG.md) |  |
| [First Queen IV (魔域传说 IV)](games/fq4/README.md) | `fq4` | [Changelog](games/fq4/CHANGELOG.md) |  |
| [Dark Seraphim (黑暗天使)](games/darkag/README.md) | `darkag` | [Changelog](games/darkag/CHANGELOG.md) |  |
| [Sangokushi Eiketsuden (三国志英杰传)](games/reko3/README.md) | `reko3` | [Changelog](games/reko3/CHANGELOG.md) |  |
| [Taikou Risshiden (太阁立志传)](games/taikou/README.md) | `taikou` | [Changelog](games/taikou/CHANGELOG.md) |  |
| [Richman 3 (大富翁 3)](games/rich3/README.md) | `rich3` | [Changelog](games/rich3/CHANGELOG.md) |  |
| [Legend of the Galactic Heroes IV EX (银河英雄传说 IV EX)](games/gin4ex/README.md) | `gin4ex` | [Changelog](games/gin4ex/CHANGELOG.md) |  |
| [Romance of the Three Kingdoms IV with Power Up Kit (三国志 IV 威力加强版)](games/san4pk/README.md) | `san4pk` | [Changelog](games/san4pk/CHANGELOG.md) |  |
| [The Legend of Heroes III: The White Witch (英雄传说 III 白发魔女)](games/ed3/README.md) | `ed3` | [Changelog](games/ed3/CHANGELOG.md) | [100% in block tests, 83.57% in replays](games/ed3/docs/uncovered.md) |
| [Super (超时空英雄传说)](games/super/README.md) | `super` | [Changelog](games/super/CHANGELOG.md) | [100% in block tests, 65.07% in replays](games/super/docs/port.md#coverage) |

## Build

Use [uv](https://docs.astral.sh/uv/), Git, CMake 3.24 or newer, Ninja and a C/C++ compiler. Windows uses LLVM with Clang and LLD, Visual Studio C++ Build Tools and the Windows SDK. See [Angel II platforms](games/angel2/docs/platforms.md) for Linux, WebAssembly, Android, macOS and iOS. Run the following Windows commands from the repository root.

```powershell
$env:UV_PROJECT_ENVIRONMENT = ".work/venv-windows"
$game = Read-Host "Original DOS game directory"
uv run --locked build.py angel2 --game "$game" --test
```

uv selects Python 3.12 and installs Capstone and Unicorn from `uv.lock`. CMake prepares pcrecomp, SDL3, Nuked-OPL3 and the built-in MIDI instruments. Generation and compilation take place under `.work/`. Add `--install` to copy the executable and its runtime audio library to the supplied directory after the requested tests pass.

Use [`--scale N`](docs/build.md#desktop-window-size) on the desktop game executable to choose the initial window size. [General MIDI](docs/build.md#audio-and-midi) uses built-in FM instruments. See [Build options and manual CMake steps](docs/build.md) and [Adding a game](docs/adding-a-game.md).

## CREDIT

- [CPM.cmake](https://github.com/cpm-cmake/CPM.cmake) manages the native dependencies. [SDL3](https://libsdl.org/) provides the platform interfaces.
- [pcrecomp](https://github.com/sp00nznet/pcrecomp) by sp00nz and contributors provides the x86 lifter and runtime components.
- [Capstone](https://www.capstone-engine.org/) decodes 32-bit x86 instructions during generation.
- [Unicorn](https://www.unicorn-engine.org/) runs selected DOS routines during generation and testing.
- [Nuked-OPL3](https://github.com/nukeykt/Nuked-OPL3) by Nuke.YKT (LGPL-2.1-or-later, dynamically linked) provides cycle-accurate Yamaha YMF262 (OPL3) synthesis on desktop and Android.
- [The Fat Man OPL](https://github.com/Wohlstand/TheFatManOPL) by K. Weston Phelan and George Alistair Sanger (MIT) supplies the two-operator General MIDI instruments.
- [OPL models](https://github.com/Wohlstand/libADLMIDI/tree/f742a3af174e6e3758d1519d227ae792ae5c6689/src/models) by Vitaly Novichkov (MIT) supplies the AIL pitch and volume functions.
- [ymfm](https://github.com/aaronsgiles/ymfm) by Aaron Giles (BSD-3-Clause) provides OPL3 synthesis on WebAssembly and iOS.
- [stb_vorbis](https://github.com/nothings/stb/blob/033efa1bcb750136ac98e997d53833b758e0089b/stb_vorbis.c) by Sean Barrett (MIT) decodes Ogg Vorbis CD audio.

## LICENSE

The project code uses the [MIT License](LICENSE). Third-party components retain their respective licenses. Original games and the game content embedded in local builds belong to their respective rights holders.
