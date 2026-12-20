# Build and test

Use the launchers from the [project root](../README.md). Run `.\build.cmd --help` on Windows or `./build.sh --help` on Linux and macOS to list the game IDs. The Windows launcher uses built-in Windows PowerShell. The POSIX script uses `sh`, standard file utilities, `uname`, `tar` with gzip, `curl` or `wget`, and `sha256sum` or `shasum`.

## Desktop build window

Double-click `build.cmd` on Windows or `build.command` on macOS. From a terminal, run `.\build.cmd --gui` or `./build.sh --gui`. The launcher prepares Python and Tk before the window opens. Keep the launcher terminal open. The first build downloads Zig and the dependencies for the selected target.

The [desktop builder ZIP](https://github.com/soarqin/dos-recomp/releases/latest) only offers compilation. The test controls and the `--test`, `--verify` and `--coverage` flags below require the full source tree.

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

## Desktop builder releases

The distribution version comes from `pyproject.toml`. Keep `uv.lock` in sync and add a `## [X.Y.Z] - YYYY-MM-DD` section to the [project changelog](../CHANGELOG.md) for changes to the architecture and shared code.

For each game with unreleased changes, run `git log -1 --format=%ct -- games/<id>/` before the release edits. Convert that commit timestamp to UTC and use `## [YYYYMMDD]` in the game's changelog. Games without changes retain their existing versions.

Run `python .github/package.py` with Python 3.11 or later at the repository root to preview the committed files from `HEAD`. The ZIP and release notes go to `.work/release/`. If a port needs another kind of desktop build input, update the file list in the [packaging script](../.github/package.py).

The [Desktop builder workflow](../.github/workflows/release.yml) produces a preview artifact on manual runs. Pushing a matching `vX.Y.Z` tag publishes the ZIP and the corresponding changelog section as a GitHub release.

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

## Startup and save survey

The Windows x64 survey checked the normal launch and exit sequences of the 43 installations in the [game table](../README.md). It compared the batch files, programs on disk and on supported discs, port generators and runtime handoffs. Seven ports had missing presentations in the supplied editions.

| Port | Restored sequence |
| --- | --- |
| [Amaranth KH](../games/amakh/docs/port.md#coverage) | The translated `SAD.EXE` plays `KHOPEN.CMD` after setup and `KHEND.CMD` after the last battle. Quitting skips the victory sequence. |
| [Dark Seraphim](../games/darkag/docs/port.md#extended-coverage) | `LOGO.EXE` plays the animation and voice track before the font driver. |
| [Dune](../games/dune/docs/port.md#coverage) | `LOGO.EXE` plays the CRYO animation from `LOGO.HNM` before DUNEPRG. |
| [Galactic Heroes IV EX](../games/gin4ex/docs/checkpoints.md#extended-coverage) | The CD copy of the Micro logo player runs on D: before the audio drivers start on C:. |
| [High Reward](../games/hr/docs/port.md#coverage) | The host reproduces the two PSH picture displays. A key or click advances each one. |
| [Richman 3](../games/rich3/docs/port.md#extended-replay-coverage) | The translated `SS.EXE` shows the skyline and follows BASIC RUN into the launcher. This installation lacks `SS16.PVS` and `MARK.PVS`, so SS selects its own PCX and music fallback. |
| [The Supreme Corporation](../games/tsc/docs/port.md#coverage) | The host plays the T-TIME animation with approximate delays. The translated `INTRO.EXE 0` then runs before MAIN. |

Setup utilities, installers, hardware drivers replaced by host services, alternate editions and files used only as data are outside the survey. The host still handles the virtual CD launcher for Richman 3. Galactic Heroes IV EX leaves the text-only version utility `G4XVER.EXE` external.

An executable on disk can belong to a different launch sequence. For example, [M3K2](../games/m3k2/docs/port.md) includes T-TIME but its supplied PLAY.BAT runs VESA_A and MK2. [Hiōden II](../games/hio2/docs/port.md) starts HIOSYS, which already loads OP_E and ED_E. [Dragon Sango](../games/dtk/docs/port.md) already follows SANMAIN's movie, introduction and conditional ending.

In the real-mode host, a port can start a separate DOS image before its first resident program or supply a native picture viewer. In those ports, replay events `p` (frame) and `K` (keyboard scan code) use milliseconds from the start of the presentation. Ordinary timestamps start when the game takes over. Each replay runs the presentation, including any required input, before applying ordinary events. Native viewers add no guest blocks. A translated player adds its whole eligible inventory, so even a run that reaches more blocks can have a lower percentage.

### Verification scope

The survey used DOS Ports base `bed0dbf68413bb703fcf3d0ea33473c07eb9628a` with the changes documented here and pcrecomp `49c23867de677a25996ab5f921de4f1bc70ea10e`. Each game's generator identifies the supported edition. Replays used isolated copies of the original installations. Other platforms were not tested.

The longer gameplay runs covered all eleven games that began below 50% in the Gameplay column, including those already marked Complete. The cutoff selected games for this survey. Completion still depends on the [remaining gaps and verification checks](adding-a-game.md#check-the-results). These eleven gained 1,633 gameplay blocks. Prepared victories start from the positions described in the individual game notes. They establish the resulting endings without claiming a continuous playthrough from the beginning.

| Game | Gameplay before | After | Added blocks | New checks |
| --- | ---: | ---: | ---: | --- |
| [dtk](../games/dtk/docs/port.md#coverage) | 27.59% | 28.27% | 502 | November invasion, city defense and return to the map |
| [loak](../games/loak/docs/port.md#coverage) | 38.02% | 38.50% | 327 | Later turns in six stages, including two responses in stage 109 |
| [taikou](../games/taikou/docs/port.md#coverage) | 49.56% | 50.26% | 223 | Spring and winter councils through the next audience |
| [hr](../games/hr/docs/port.md#coverage) | 42.34% | 43.10% | 207 | Later siege and collection battles |
| [super2sp](../games/super2sp/docs/port.md#coverage) | 40.12% | 40.42% | 163 | Automatic orders in stages 9 and 128 |
| [bgs](../games/bgs/docs/port.md#coverage) | 44.92% | 45.17% | 79 | Veteran deployments and later combat on three maps |
| [jxqy](../games/jxqy/docs/port.md#coverage) | 38.76% | 38.98% | 41 | Five successive encounters with three party members |
| [sango2](../games/sango2/docs/port.md#coverage) | 47.67% | 47.76% | 40 | Further orders and battle rounds after flag 320 |
| [xys](../games/xys/docs/port.md#coverage) | 31.74% | 31.87% | 36 | Extended duel inputs and enemy turns |
| [tuntown](../games/tuntown/docs/port.md#coverage) | 45.19% | 45.28% | 14 | Battle menus after using pollen and fire items |
| [xxwar](../games/xxwar/docs/port.md#coverage) | 49.30% | 49.31% | 1 | All 14 personal endings, which share a player |

The 17 changed games and Richman 2, which shares the QuickBASIC host support with Richman 3, ran both `--verify --coverage` and `--verify`. The ordered block inventories matched. The coverage runs recorded 1,910 normal replays and three special entries separately. DOS comparisons covered all 602,435 eligible blocks across the 18 ports. See the game table for the fraction actually reached through normal play.

The existing pcrecomp loaders and control-flow helpers handled the additional programs. The shared startup, QuickBASIC services and replay timing belong to the DOS Ports host. The two identical Micro programs share [their discovery rules](../games/darkag/micro.py), including the addresses specific to that binary.

## Long replay survey

The next Windows x64 pass revisited all 33 games below 75% gameplay in the [game table](../README.md), including every qualifying game marked Complete. This percentage selected the games to investigate. The [completion checks](adding-a-game.md#check-the-results) still apply independently.

The baseline includes the startup changes above. Both passes used DOS Ports base `bed0dbf68413bb703fcf3d0ea33473c07eb9628a` and the same pcrecomp revision. The generators identify the supported installations. The longer runs used isolated copies and the game's own input, save and loading routines. The time limits in the game notes refer to the replay clock. A retrace is a display refresh, and its duration depends on the game. No other platform was tested.

To reproduce a result, run `--verify --coverage` and then `--verify` with the same build ID and installation. The first run includes the normal and special bitmaps and the DOS comparisons. Some suites reserve longer or special cases for this run. The regular build checks the shared cases without counters. The table below counts a block only once per game regardless of the number of visits. Percentages are rounded to two decimal places, so a small gain can leave the displayed value unchanged.

### Results of the long replay survey

The retained tests gained 2,591 gameplay blocks across 31 games. Each eligible inventory stayed the same. All earlier gameplay hits were retained. The 4,409 normal replays reached 564,262 of 1,075,675 blocks. The 17 special entries were counted separately. DOS comparisons covered the entire eligible inventory. The individual notes describe how the saves were prepared and which paths remain untested.

The regular and coverage builds passed their checks. 311 sampled frame pairs matched by SHA-256. For Amaranth KH the longer trials did not add a route, so the earlier full results were retained. For Super, the final run also reproduced the original 20,652 gameplay hits before adding the new group. Only successful test runs contribute to the figures.

| Game | Before | After | Added blocks | Normal replays |
| --- | ---: | ---: | ---: | ---: |
| [m3k2](../games/m3k2/docs/port.md#longer-windows-x64-replays) | 60.94% | 63.51% | 609 | 115 |
| [taikou](../games/taikou/docs/port.md#longer-windows-x64-replays) | 50.26% | 51.30% | 335 | 132 |
| [nobu6](../games/nobu6/docs/port.md#longer-windows-x64-replays) | 62.01% | 62.44% | 246 | 104 |
| [san3](../games/san3/docs/port.md#longer-windows-x64-replays) | 70.62% | 71.26% | 227 | 195 |
| [rich2](../games/rich2/docs/port.md#longer-windows-x64-replays) | 67.28% | 68.01% | 150 | 68 |
| [gin4ex](../games/gin4ex/docs/checkpoints.md#longer-windows-x64-replays) | 52.74% | 52.88% | 128 | 208 |
| [dune](../games/dune/docs/port.md#longer-windows-x64-replays) | 69.72% | 70.70% | 109 | 36 |
| [rich3](../games/rich3/docs/port.md#longer-windows-x64-replays) | 67.64% | 68.23% | 108 | 187 |
| [super2](../games/super2/docs/port.md#longer-windows-x64-replays) | 50.28% | 50.52% | 108 | 159 |
| [xys](../games/xys/docs/port.md#longer-windows-x64-replays) | 31.87% | 32.20% | 88 | 49 |
| [san4pk](../games/san4pk/docs/port.md#longer-windows-x64-replays) | 53.02% | 53.14% | 72 | 139 |
| [orfd](../games/orfd/docs/port.md#longer-windows-x64-replays) | 73.07% | 73.39% | 64 | 192 |
| [hr](../games/hr/docs/port.md#longer-windows-x64-replays) | 43.10% | 43.34% | 64 | 56 |
| [dtk](../games/dtk/docs/port.md#longer-windows-x64-replays) | 28.27% | 28.34% | 54 | 92 |
| [koukai2](../games/koukai2/docs/port.md#longer-windows-x64-replays) | 57.20% | 57.35% | 40 | 132 |
| [sango2](../games/sango2/docs/port.md#longer-windows-x64-replays) | 47.76% | 47.85% | 40 | 135 |
| [super2sp](../games/super2sp/docs/port.md#longer-windows-x64-replays) | 40.42% | 40.49% | 38 | 119 |
| [tsc](../games/tsc/docs/port.md#longer-windows-x64-replays) | 50.92% | 51.11% | 33 | 76 |
| [super](../games/super/docs/port.md#longer-windows-x64-replays) | 69.15% | 69.20% | 15 | 333 |
| [tuntown](../games/tuntown/docs/port.md#longer-windows-x64-replays) | 45.28% | 45.39% | 15 | 72 |
| [emperor](../games/emperor/docs/port.md#longer-windows-x64-replays) | 56.59% | 56.62% | 10 | 196 |
| [reko3](../games/reko3/docs/port.md#longer-windows-x64-replays) | 73.31% | 73.35% | 8 | 110 |
| [bgs](../games/bgs/docs/port.md#longer-windows-x64-replays) | 45.17% | 45.18% | 6 | 84 |
| [luna2](../games/luna2/docs/port.md#longer-windows-x64-replays) | 51.79% | 51.81% | 6 | 96 |
| [jxqy](../games/jxqy/docs/port.md#longer-windows-x64-replays) | 38.98% | 39.01% | 6 | 42 |
| [angel2](../games/angel2/docs/testing.md#longer-windows-x64-replays) | 71.29% | 71.31% | 4 | 352 |
| [loak](../games/loak/docs/port.md#longer-windows-x64-replays) | 38.50% | 38.51% | 4 | 176 |
| [shk3](../games/shk3/docs/port.md#longer-windows-x64-replays) | 50.63% | 50.63% | 1 | 204 |
| [dynasty](../games/dynasty/docs/port.md#longer-windows-x64-replays) | 60.94% | 60.95% | 1 | 93 |
| [stardom](../games/stardom/docs/port.md#longer-windows-x64-replays) | 55.29% | 55.30% | 1 | 79 |
| [xxwar](../games/xxwar/docs/port.md#longer-windows-x64-replays) | 49.31% | 49.31% | 1 | 102 |
| [nana2](../games/nana2/docs/port.md#longer-windows-x64-replays) | 68.07% | 68.07% | 0 | 204 |
| [amakh](../games/amakh/docs/port.md#longer-windows-x64-replays) | 70.29% | 70.29% | 0 | 72 |

### Reusable code review

The longer input sequences, checkpoints and save edits remain in the individual games. [High Reward](../games/hr/docs/port.md#supported-installation) also exposed a Borland switch pattern shared by 161 jump sites. The generator now calls `bx_switch_targets` directly and still handles the sparse table locally.

The survey above used pcrecomp `49c23867de677a25996ab5f921de4f1bc70ea10e`. The [new revision](https://github.com/soarqin/pcrecomp/commit/f32e9a498fea50891485f508960c3277ffc1b978) recognizes both encodings of `ADD BX,BX` and allows the default branch to reach code before the guard. It rejects destinations inside the guard, indexed jump or table. All 161 target lists matched the old generator, including the two switches with backward defaults.

The change passed 32 disassembly tests and 53 lifting tests. The generator comparison reproduced 117 files across 14 games byte for byte. On Windows x64, the coverage and regular suites for High Reward and [JXQY](../games/jxqy/docs/port.md#coverage) reproduced the survey results. The ordered block inventories, 98 replay bitmaps, DOS comparison reports, saved games and 255 retained frames all matched the baseline.

Both ports passed `--verify` again with the pin set to `f32e9a498fea50891485f508960c3277ffc1b978`. A fresh checkout of the fork's `dos-recomp` branch retrieved the same commit and passed all 85 toolchain tests.
