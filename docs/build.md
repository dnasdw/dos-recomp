# Build and test

Start at the [project README](../README.md) for prerequisites. These examples use PowerShell. See the [platform guide](../games/angel2/docs/platforms.md) for other toolchains. Use `python build.py --help` to list the discovered game IDs.

## One command

```powershell
$game = Read-Host "Original game directory"
python build.py angel2 --game "$game" --bootstrap --verify
```

| Option | Effect |
| --- | --- |
| `--game PATH` | Required path to a user-supplied game installation. Quote paths containing spaces. |
| `--bootstrap` | Fetch the matching Unicorn 2.1.4 wheel under `.work/deps/` if missing. |
| `--generate-only` | Stop after generation. Cannot be combined with tests or installation. |
| `--package-assets` | Stage the selected game’s read-only resources for web and mobile packaging. |
| `--debug` | Use a separate Debug build tree. Release is the default. |
| `--test` | Run the port's short replay test. |
| `--verify` | Build the port's extra test targets and run the full suite. Choose this or `--test`. |
| `--install` | Copy the executable to the supplied game directory after any requested tests pass. This replaces a same-named executable. |

## Dependency checkout

The separate [dependency project](../cmake/CMakeLists.txt) runs on the build host, including during cross-compilation. CMake verifies the CPM.cmake 0.42.0 download by SHA-256. CPM prepares SDL 3.2.30 and the host's Unicorn wheel from hash-pinned archives. The runtime gets ymfm from the pinned pcrecomp source. Native build directories and Python wheels have separate host names so Windows and WSL can share a workspace. Run generation on one host at a time.

Before importing a game generator, `build.py` checks `.work/deps/pcrecomp/`. If absent, it fetches [the pinned commit](https://github.com/sp00nznet/pcrecomp/commit/f7aa4db1528c87ef63e4877f619307913e577944) from GitHub into a temporary directory and moves the completed checkout into place. A different revision causes a diagnostic. Preserve any local work by moving the mismatched directory aside before retrying. The script never searches a sibling checkout.

After the first successful bootstrap the native build reuses the cached dependencies. The generator stages its output before replacing changed files, so rerunning it on unchanged inputs avoids recompiling the large generated C files.

## Separate generation and CMake steps

The following commands build the same Release targets as the integrated verification command. Use the Python command above to run the replays.

```powershell
$game = Read-Host "Original game directory"
python build.py angel2 --game "$game" --bootstrap --generate-only
if ($LASTEXITCODE) { throw "Generation failed" }
$env:TMP = $env:TEMP = $env:TMPDIR = (Resolve-Path .work).Path
cmake -S . -B .work/angel2/win-amd64/release -G Ninja -DDOS_GAME=angel2 -DCMAKE_BUILD_TYPE=Release
cmake --build .work/angel2/win-amd64/release --parallel 8 --target Angel2 angel2_rules
```

CMake selects one game per build tree. The root project sets up common pcrecomp targets and the Windows compiler defaults when applicable. Each port lists its own generated sources and executables. The game and test executables appear in `.work/<id>/<host>/<configuration>/bin/`. The game directory is used only by generation, testing and explicit installation.

## Local files

Generated sources live in `.work/<id>/generated/`. Replay directories are unique per run. Keep the reports you need before clearing `.work/`. Removing that directory also removes the local dependencies. The next clean build needs network access and `--bootstrap`.
