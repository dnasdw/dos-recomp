# Build and test

Use the launchers from the [project root](../README.md). Run `.\build.cmd --help` on Windows or `./build.sh --help` on Linux and macOS to list the game IDs. The Windows launcher uses built-in Windows PowerShell. The POSIX script uses `sh`, standard file utilities, `uname`, `tar` with gzip, `curl` or `wget`, and `sha256sum` or `shasum`.

## Desktop build window

Double-click `build.cmd` on Windows or `build.command` on macOS. From a terminal, run `.\build.cmd --gui` or `./build.sh --gui`. The launcher prepares Python and Tk before the window opens. Keep the launcher terminal open. The first build downloads Zig and the dependencies for the selected target.

1. Choose a game under **游戏** and click **选择目录…** to select the directory containing the original DOS files. You can also paste a path. The window remembers each game's folder until you close it.
2. Leave **目标平台** on the local target, marked **本机**, or choose another [desktop target](#desktop-targets). **调试版本** selects Debug. Release is the default.
3. The default **仅编译** builds only the game and its dependencies. On the local target, **快速测试** runs a smoke replay with the same targets. Only **完整验证** builds the extra test programs and runs the full suite. Both test modes use isolated replay directories.
4. Click **开始编译** to start. The log shows the same output as the command line. Use **停止编译** to cancel. After success, **打开输出目录** opens the folder containing the executable and [runtime libraries](#audio-and-midi).

The window leaves the original game directory untouched. Use the command line for explicit installation, asset packaging, generation-only runs and coverage.

## One command

Run one build at a time per checkout. Targets share generated sources. Use `.\build.cmd` on Windows and `./build.sh` on Linux or macOS.

```powershell
$game = Read-Host "Original game directory"
.\build.cmd angel2 --game "$game" --verify
```

| Option | Effect |
| --- | --- |
| `--game PATH` | Required path to a user-supplied game installation. Quote paths containing spaces. |
| `--target TRIPLE` | Cross-compile for a [desktop target](#desktop-targets). Defaults to the host. |
| `--generate-only` | Stop after generation. Omit `--target`, tests and installation. |
| `--package-assets` | Stage resources for web and mobile if the port implements `package_assets`. Combine with `--generate-only` to skip desktop compilation. |
| `--debug` | Use a separate Debug build tree. Release is the default. |
| `--test` | Run the port's short replay test. |
| `--verify` | Check display settings, audio ports and built-in MIDI instruments, then run the full game suite. Choose this or `--test`. |
| `--coverage` | Collect [guest block coverage](#guest-block-coverage). Requires `--verify` and excludes `--install`. |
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

Use `--test` and `--verify` on native builds only. Cross-builds never run a target binary on the host. For any port using [add_dos32_port](../common/port.cmake), choose `x86_64-windows-gnu` when targeting Windows. The DOS/4GW runtime requires x86 debug registers and rejects `aarch64-windows-gnu`. For web, Android and iOS, [stage assets and use the platform SDK](../games/angel2/docs/platforms.md#prepare-packaged-resources).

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

The desktop window and command-line launcher reuse the checkout when HEAD matches the pin, including any local edits. If the pin changes, the next build switches a clean checkout to the pinned commit. The [checkout helper](../cmake/checkout.py) fetches only if it cannot find the pin in the locally recorded history of `origin/dos-recomp`.

If a switch is needed, local edits, untracked files, a Git operation in progress or commits outside `origin/dos-recomp` stop the build. Save your changes or move the checkout aside before retrying. The launcher leaves other local branches intact and uses a detached HEAD if a different branch was checked out.

Desktop builds use the pinned SDL headers and [prebuilt SDL libraries](../cmake/desktop-sdl.cmake) for the selected architecture. CMake checks each archive against SHA-256 and caches it under `.work/deps/desktop/`. Windows uses the SDL project's import library and DLL. Linux and macOS use conda-forge packages, extracted directly by CMake without installing Conda. Linux SDL loads its display and audio drivers at runtime. Web and mobile builds still compile SDL from source.

Ports with CD audio also fetch a SHA-256-pinned copy of stb_vorbis into `.work/deps/stb/`. The decoder links into the executable. Its MIT notice is included in `--licenses`.

The generator stages its output before replacing changed files, so rerunning it on unchanged inputs avoids recompiling the large generated C files.

### Maintaining the fork

For a port, apply [When to change pcrecomp](../AGENTS.md#when-to-change-pcrecomp) before editing the checkout.

1. In `.work/deps/pcrecomp/`, check `git status -sb`, `git remote -v` and `git rev-parse HEAD`. Use [soarqin/pcrecomp](https://github.com/soarqin/pcrecomp/tree/dos-recomp) on `dos-recomp` with HEAD at the pin. Preserve local work. Keep the bootstrap URL and tracking branch in [cmake/CMakeLists.txt](../cmake/CMakeLists.txt) aligned with this fork. Handle upstream PRs and merges separately.
2. Add a synthetic regression test beside the changed component. Cover invalid inputs where applicable. Run the toolchain tests while HEAD still matches the pin. If the fix unblocks an unfinished port, resume its development with the local fix. For an extraction, run the [before-and-after comparison](adding-a-game.md#5-review-the-generator-for-reusable-logic).
3. Run `--verify` on the affected port and another port that exercises the same component, each with its own installation. Commit the toolchain change separately. Set `cmake/pcrecomp.rev` in DOS Ports to the full new commit ID and verify both ports again with that pin.
4. Publish the verified fork commit on `dos-recomp` before committing the pin in DOS Ports. A fresh checkout must be able to fetch that commit.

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

A successful `--verify --coverage` run writes a new `.work/<id>/coverage-*/` directory. Use the path printed for that run. A regular build for the same target and configuration disables counters in the same build tree.

| File | Contents |
| --- | --- |
| `blocks.txt` | Ordered inventory of generated cases. Each line identifies a module and hexadecimal CS:IP or linear EIP. |
| `play-*.bin` | One byte per inventory entry for each normal launch or menu-loaded save, including separate runs in the same replay directory. |
| `special-*.bin` | The same format for special replays. [replay.py](../common/replay.py) detects `e` entry events automatically. Pass `special=True` for any special setup. |
| `uncovered.md` | Gameplay and All tests tables, exclusions and addresses missed by gameplay. |
| `summary.csv` | Per-module and total counts for gameplay, special entries, DOS comparisons, union and eligible blocks. |
| `paths.tsv`, `blocks.tsv` | Paths, visit counts and first visits from the [shared real-mode checker](../common/tests/paths.py). |
| `probes.tsv` | Per-block fixtures, instruction counts and next EIP for ports using the [flat comparison format](../games/dynasty/tests/paths.py). |

[build.py](../build.py) uses the shared checker when `tests/path_cases.py` exists. It compares paths of 2–12 distinct blocks and fails if any eligible block is missing. Otherwise the builder uses the block keys returned by `tests/verify.py`. See [Connect the tests](adding-a-game.md#connect-the-tests).

For a synchronous host callback, the shared checker executes the DOS CALL, checks its return frame and models an immediate return. For a stack-generated interrupt it executes INT and RETF. Both discard the consumed frame below SP after checking it. Replays exercise the actual host service.

[coverage.py](../common/coverage.py) counts each eligible block once in **All tests**, the union of gameplay, special entries and compared DOS paths. Standalone rule checks and DOS-only runs contribute no hits. Exclude only proven unreachable blocks via `DEAD_BLOCKS` in `generate.py`. Document each reason and keep uncertain blocks in the denominator. Unknown exclusions and hits on excluded blocks fail the report.

Claim 100% block coverage only when the union equals the eligible inventory. **Save-based verification** has [separate completion criteria](adding-a-game.md#check-the-results).
