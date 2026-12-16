# DOS Ports

## Description

DOS Ports builds games for desktop, web and mobile from original DOS installations using static recompilation. Each game has its own generator, runtime integration, tests and documentation. The repository contains no game data or generated code.

| Game | Build ID | Changes |
| --- | --- | --- |
| [Empire of the Angel II (天使帝国 II)](games/angel2/README.md) | `angel2` | [Changelog](games/angel2/CHANGELOG.md) |

## Build

Use Python 3.12, Git, CMake 3.24 or newer, Ninja and a C/C++ compiler. Windows uses LLVM with Clang and LLD, Visual Studio C++ Build Tools and the Windows SDK. See [Angel II platforms](games/angel2/docs/platforms.md) for Linux, WebAssembly, Android, macOS and iOS. Run the following Windows commands from the repository root.

```powershell
$game = Read-Host "Original DOS game directory"
python build.py angel2 --game "$game" --bootstrap --test
```

The first run uses CPM.cmake to prepare pcrecomp, its bundled ymfm, SDL3 and host-specific Unicorn bindings. Generation and compilation take place under `.work/`. Add `--install` to copy the executable to the supplied directory after the requested tests pass.

See [Build options and manual CMake steps](docs/build.md) and [Adding a game](docs/adding-a-game.md).

## CREDIT

- [CPM.cmake](https://github.com/cpm-cmake/CPM.cmake) manages dependencies. [SDL3](https://libsdl.org/) provides the platform interfaces.
- [pcrecomp](https://github.com/sp00nznet/pcrecomp) by sp00nz and contributors provides the x86 lifter and runtime components.
- [Unicorn](https://www.unicorn-engine.org/) runs selected DOS routines during generation and testing.
- [ymfm](https://github.com/aaronsgiles/ymfm) by Aaron Giles provides OPL sound synthesis.

## LICENSE

The project code uses the [MIT License](LICENSE). Third-party components retain their respective licenses. Original games and the game content embedded in local builds belong to their respective rights holders.
