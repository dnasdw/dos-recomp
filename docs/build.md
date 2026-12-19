# Build and test

Use the launchers from the [project root](../README.md). Run `.\build.cmd --help` on Windows or `./build.sh --help` on Linux and macOS to list the game IDs. The Windows launcher uses built-in Windows PowerShell. The POSIX script uses `sh`, standard file utilities, `uname`, `tar` with gzip, `curl` or `wget`, and `sha256sum` or `shasum`.

## Desktop build window

Double-click `build.cmd` on Windows or `build.command` on macOS. From a terminal, run `.\build.cmd --gui` or `./build.sh --gui`. The launcher prepares Python and Tk before the window opens. Keep the launcher terminal open. The first build downloads Zig and the dependencies for the selected target.

1. Choose a game under **游戏** and click **选择目录…** to select the directory containing the original DOS files. You can also paste a path. The window remembers each game's folder until you close it.
2. Leave **目标平台** on the local target, marked **本机**, or choose another [desktop target](#desktop-targets). **调试版本** selects Debug. Release is the default.
3. The default **仅编译** builds only the game and its dependencies. On the local target, **快速测试** runs a smoke replay with the same targets. Only **完整验证** builds the extra test programs and runs the full suite. Both test modes use isolated replay directories.
4. Click **开始编译** to start. The log shows the same output as the command line. Use **停止编译** to cancel. After success, **打开输出目录** opens the folder containing the executable and [runtime libraries](#audio-and-midi).

The window leaves the original game directory untouched. Use the command line for explicit installation, asset packaging, generation-only runs and coverage. Run one build at a time in a checkout.

## One command

```powershell
$game = Read-Host "Original game directory"
.\build.cmd angel2 --game "$game" --verify
```

| Option | Effect |
| --- | --- |
| `--game PATH` | Required path to a user-supplied game installation. Quote paths containing spaces. |
| `--target TRIPLE` | Cross-compile for a [desktop target](#desktop-targets). Defaults to the host. |
| `--generate-only` | Stop after generation. Omit `--target`, tests and installation. |
| `--package-assets` | Stage the selected game’s read-only resources for web and mobile packaging. |
| `--debug` | Use a separate Debug build tree. Release is the default. |
| `--test` | Run the port's short replay test. |
| `--verify` | Check display settings, audio ports and built-in MIDI instruments, then run the full game suite. Choose this or `--test`. |
| `--install` | Copy the executable and runtime libraries into the game directory after any requested tests pass, replacing same-named files. Add the default `dosports.ini` if missing. |

## Desktop targets

The launchers run on Windows x64, glibc Linux and macOS. Linux and macOS support x86-64 and Arm64 hosts. Windows on Arm needs x64 emulation for the Python tools. The original game stays on the build machine.

| Target OS | x86-64 | Arm64 |
| --- | --- | --- |
| Windows | `x86_64-windows-gnu` | `aarch64-windows-gnu` |
| Linux (glibc) | `x86_64-linux-gnu` | `aarch64-linux-gnu` |
| macOS | `x86_64-macos` | `aarch64-macos` |

```powershell
.\build.cmd angel2 --game "$game" --target aarch64-macos
```

```sh
./build.sh angel2 --game "/path/to/ANGEL2" --target x86_64-windows-gnu
```

The build prints the executable path. Each target has a separate `.work/<id>/<host>/<target>/<configuration>/bin/` directory. Move the executable and [runtime libraries](#audio-and-midi) together. When transferring from Windows to Unix, restore the executable bit with `chmod +x Angel2` if needed.

Use `--test` and `--verify` on native builds only. Cross-builds never run a target binary on the host. Generation is shared across targets, so run one generator at a time. Super and Super 2 use the DOS/4GW runtime, which needs x86 debug registers on Windows and requires the x86-64 Windows target. For web, Android and iOS, [stage assets and use the platform SDK](../games/angel2/docs/platforms.md#prepare-packaged-resources).

## Desktop settings

All desktop ports read [`dosports.ini`](../dosports.ini) beside the executable at startup. The build places a default file in `bin/`. For manual installations, copy it with the game or create it with a UTF-8 text editor. Rebuilding and installing preserve existing settings. Missing files use the defaults. Invalid entries are logged and ignored. Headless replays skip the file.

| Setting | Default | Effect |
| --- | --- | --- |
| `window_mode` | `windowed` | `borderless` fills the desktop at its current resolution. The image uses the largest scale that fits, with black bars as needed. F11 and Alt+Enter toggle fullscreen. |
| `scale` | `0` | Initial window multiplier. Use a positive number such as `2.5` or leave it at zero for [automatic sizing](#desktop-window-size). Fullscreen ignores this setting. |
| `crt_4_3` | `false` | Set to `true` to stretch the image to 4:3. A 320 × 200 game at `scale=2.5` opens at 800 × 600 instead of 800 × 500. DOS pixels and input coordinates retain their original resolution. |
| `shader` | empty | A path to a [GLSL shader](#glsl-shaders). Leave empty for nearest-neighbor scaling. |
| `volume` | `100` | Integer from 0 (mute) to 100 (full volume) applied to the mixed audio output. The game's own volume controls still work. |

### Desktop window size

Pass `--scale N` or `--scale=N` to the game executable to override the file's window scale for one launch. For example, `.\Angel2.exe --scale 2` opens a 1280 × 700 window with the default aspect ratio. The command-line multiplier must be a positive integer. An explicit scale overrides the automatic height limit and can produce a window larger than the desktop.

With automatic sizing, the game chooses the largest integer scale that fits the primary display's usable area, allowing for the window borders and title bar. The initial game image is at most 1080 pixels high. On a desktop smaller than the original resolution, the game scales down to fit. You can still resize the window or switch to fullscreen.

### GLSL shaders

Copy the `Shaders` folder from a [cnc-ddraw release](https://github.com/FunkyFr3sh/cnc-ddraw/releases) beside the game executable. For example, add `shader=Shaders/interpolation/fsr.glsl` to `dosports.ini`. Absolute paths also work. Only the shader files are needed.

The desktop OpenGL renderer compiles the same file with `VERTEX` and `FRAGMENT` defined in turn. For two passes, keep the companion file (e.g. `fsr.glsl.pass1`) beside the first file. The renderer loads it automatically. Keep the original filenames so it can recognize bilinear filtering and the scaling pass for xBRZ. If OpenGL is unavailable or a shader fails to load or compile, the game logs the problem and uses the standard SDL renderer.

To check a driver after a `--verify` build, run the `dos_display_test` executable in `bin/` with the path to [verify-pass1scale.glsl](../common/tests/verify-pass1scale.glsl) or a cnc-ddraw shader as an argument. It draws a test pattern in a hidden window and reads back pixels at two DOS resolutions. The normal verification run needs no display or external shader files.

## Audio and MIDI

For a manual desktop installation, copy the executable and **every** file named in `bin/audio-libraries.txt` into the same writable game directory. The portable Windows build needs `SDL3.dll` and `nuked_opl3.dll`. Linux needs SDL3, libiconv and Nuked-OPL3. macOS needs SDL3 and Nuked-OPL3. Follow symbolic links when copying and keep the filenames in the manifest. The `--install` option handles this automatically.

The original DOS driver controls one OPL chip directly. MIDI sent through MPU-401 ports `330h` and `331h` or Sound Blaster DSP command `38h` plays on a separate OPL3 instance. Both use Nuked-OPL3 on desktop and Android, and ymfm on WebAssembly and iOS. Native FM music and sound effects keep the game's own instrument definitions.

The MIDI driver uses 18 two-operator voices, The Fat Man's General MIDI bank, and AIL pitch and volume curves. Channel 10 plays percussion. The bank is embedded at build time. Playback needs no external instrument files or system MIDI device.

Interactive runs enable MIDI by default. Use `--no-midi` to disable MIDI without affecting direct FM or digital audio. Headless `--replay` runs leave the MPU-401 absent unless you pass `--midi`. If both switches appear, the last one wins.

## Python environment

Each launcher downloads a pinned [uv release](https://github.com/astral-sh/uv/releases/tag/0.12.13) for the host and checks the archive's SHA-256 before extraction. It reuses the local executable on later runs. uv manages Python 3.12, the virtual environment and its cache in `.work/tools/<host>/`. The launchers use `uv run --locked --no-build` so all Python packages come from binary wheels pinned in [uv.lock](../uv.lock). The [manifest](../pyproject.toml) includes CMake and Ninja. Help and generation-only runs skip Zig. Compiling any desktop target uses the same [Zig distribution](https://pypi.org/project/ziglang/0.15.2/) for the host.

For development, an existing uv installation can still run `uv run --locked build.py` with the same arguments. Set `UV_PROJECT_ENVIRONMENT` to a host-specific directory inside `.work/` first. Use `uv add` or `uv remove` to change Python dependencies and commit the updated manifest and lockfile together.

## Native dependencies

The separate [dependency project](../cmake/CMakeLists.txt) runs on the build host, including during cross-compilation. CMake verifies the CPM.cmake 0.42.0 download by SHA-256. CPM prepares SDL 3.2.30 and Nuked-OPL3 from hash-pinned archives. CMake downloads only the MIT-licensed AIL model, its header, the two-operator GM bank and their notices from pinned revisions. It checks each file against its SHA-256 digest. Desktop and Android link Nuked-OPL3 dynamically. WebAssembly and iOS use the ymfm sources bundled with pcrecomp. The generator imports the MZ loader, decoder and lifter from that same checkout.

On first use, CMake calls pygit2 to clone [soarqin/pcrecomp](https://github.com/soarqin/pcrecomp/tree/dos-recomp) into a staging directory. The clone uses HTTPS. The local `dos-recomp` branch tracks `origin/dos-recomp` and starts at the commit in [`cmake/pcrecomp.rev`](../cmake/pcrecomp.rev), even if the remote branch has advanced. The helper moves the prepared checkout into `.work/deps/pcrecomp/`.

The desktop window and command-line launcher reuse the checkout when HEAD matches the pin, including any local edits. If you unpack a newer release over an older one, the next build automatically switches a clean checkout to the pinned commit. It fetches `origin/dos-recomp` only if the local branch history does not yet contain the pin.

If a switch is needed, local edits, untracked files, a Git operation in progress or commits outside `origin/dos-recomp` stop the build. Save your changes or move the checkout aside before retrying. The launcher leaves other local branches intact and uses a detached HEAD if a different branch was checked out.

Desktop builds use the pinned SDL headers and [prebuilt SDL libraries](../cmake/desktop-sdl.cmake) for the selected architecture. CMake checks each archive against SHA-256 and caches it under `.work/deps/desktop/`. Windows uses the SDL project's import library and DLL. Linux and macOS use conda-forge packages, extracted directly by CMake without installing Conda. Linux SDL loads its display and audio drivers at runtime. Web and mobile builds still compile SDL from source.

Ports with CD audio also fetch a SHA-256-pinned copy of stb_vorbis into `.work/deps/stb/`. The decoder links into the executable. Its MIT notice is included in `--licenses`.

The generator stages its output before replacing changed files, so rerunning it on unchanged inputs avoids recompiling the large generated C files.

### Maintaining the fork

Make shared toolchain changes on `dos-recomp` in `.work/deps/pcrecomp/`. Check `git status -sb` and `git remote -v` there first. To switch an existing HTTPS checkout to SSH, run `git remote set-url origin git@github.com:soarqin/pcrecomp.git` inside that checkout.

You can test uncommitted changes while HEAD matches the pin. After committing in the fork, update `cmake/pcrecomp.rev` to the full commit ID and verify both ports. Publish the fork commit on `dos-recomp` before committing the pin in DOS Ports so a fresh clone can fetch it.

## Separate generation and CMake steps

For an optional native Windows build with your own CMake 3.24+, Ninja, clang-cl, LLD, Visual Studio C++ tools and Windows SDK, use the separate build tree below. This path compiles SDL from source. Use the launcher above for portable builds and replays.

CMake defaults to `BUILD_TESTING=OFF`. The example enables verification targets explicitly. To build only the game, omit `-DBUILD_TESTING=ON` in a new tree or pass `-DBUILD_TESTING=OFF` in an existing tree and request only `Angel2`. Coverage probes also require `-DDOS_COVERAGE=ON`.

```powershell
$game = Read-Host "Original game directory"
.\build.cmd angel2 --game "$game" --generate-only
if ($LASTEXITCODE) { throw "Generation failed" }
$env:TMP = $env:TEMP = $env:TMPDIR = (Resolve-Path .work).Path
cmake -S . -B .work/angel2/win-amd64/release -G Ninja -DDOS_GAME=angel2 -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON
cmake --build .work/angel2/win-amd64/release --parallel 8 --target Angel2 angel2_rules dos_audio_test
```

CMake selects one game per build tree. The root project sets up common pcrecomp targets and the Windows compiler defaults when applicable. Each port lists its own generated sources and executables. The game and test executables appear in the manual build tree’s `bin/` directory. The game directory is used only by generation, testing and explicit installation.

## Local files

Generated sources live in `.work/<id>/generated/`. Replay directories are unique per run. Keep the reports you need before clearing `.work/`. Removing that directory also removes the local dependencies. The next clean build needs network access to restore dependencies.

## Guest block coverage

Add `--coverage` to `--verify` for an instrumented desktop build. For example,
`.\build.cmd rich3 --game "$game" --verify --coverage`.
The run prints a new `.work/<id>/coverage-*/` directory. Its `uncovered.md`
lists gameplay gaps and two coverage tables. `summary.csv` gives the same
counts by module. Gameplay includes normal launches and loading prepared
saves with the game's own menus. Replays that select a special entry or
replace event scripts are counted separately. Each successful replay
contributes its own bitmap, even across restarts in one directory.

Ports with `tests/path_cases.py` also check paths of 2–12 distinct blocks
against the original DOS instructions. The test loads the compiled dispatchers,
supplies initial register and memory states and follows the resulting control
flow. At each step it checks the actual block hit, registers, defined flags,
memory and requests to the interrupt and I/O stubs. It fails on a mismatch or
any eligible block missing from these paths. See `paths.tsv` for the paths
and `blocks.tsv` for visit counts and the first path through each block.

[Super](../games/super/docs/port.md#coverage), [Super 2](../games/super2/docs/port.md#coverage)
and [Super 2 SP](../games/super2sp/docs/port.md#coverage)
use linear 32-bit addresses and compare each eligible block independently.
Each game's `probes.tsv` records the input
fixture, instruction count and next EIP for each comparison.

For an external service replaced with a synchronous host callback, the
reference executes the DOS CALL, checks its return frame and models the
service as returning immediately. For a stack-generated interrupt, it
executes the actual INT and RETF. Both discard the consumed frame below SP
after checking it. Replays cover the host's service implementation.

The all-tests figure is the union of gameplay, special entries and compared
paths. Standalone rule probes and DOS-only reference runs contribute no hits.
Full block coverage does not imply that every edge, input or story was played.

Each entry in `blocks.txt` identifies one generated switch case by module and
hexadecimal CS:IP or a linear EIP. The generator follows the port's roots and control flow,
including registered callbacks and indirect targets. Unvisited entries stay in
the denominator unless the port documents them in `DEAD_BLOCKS`. Unknown or
executed exclusions fail the report. This conservative approach leaves any
unproven dead paths among the gaps. A coverage build cannot be installed by
`build.py`. Run a regular build to disable the counters.
