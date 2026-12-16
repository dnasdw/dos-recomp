# Build and test

Start at the [project README](../README.md) for prerequisites. These examples use PowerShell. See the [platform guide](../games/angel2/docs/platforms.md) for other toolchains. Use `uv run --locked build.py --help` to list the discovered game IDs.

## One command

```powershell
$env:UV_PROJECT_ENVIRONMENT = ".work/venv-windows"
$game = Read-Host "Original game directory"
uv run --locked build.py angel2 --game "$game" --verify
```

| Option | Effect |
| --- | --- |
| `--game PATH` | Required path to a user-supplied game installation. Quote paths containing spaces. |
| `--generate-only` | Stop after generation. Cannot be combined with tests or installation. |
| `--package-assets` | Stage the selected game’s read-only resources for web and mobile packaging. |
| `--debug` | Use a separate Debug build tree. Release is the default. |
| `--test` | Run the port's short replay test. |
| `--verify` | Build the port's extra test targets and run the full suite. Choose this or `--test`. |
| `--install` | Copy the executable to the supplied game directory after any requested tests pass. This replaces a same-named executable. |

## Desktop window size

Pass `--scale N` or `--scale=N` to the game executable after placing it beside the original game files. For example, `.\Angel2.exe --scale 2` opens a 1280 × 700 window. The multiplier must be a positive integer. An explicit scale overrides the automatic height limit and can produce a window larger than the desktop.

Without this option, the game chooses the largest integer scale that fits the primary display's usable area, allowing for the window borders and title bar. The initial game image is at most 1080 pixels high. On a desktop smaller than the original resolution, the game scales down to fit. You can still resize the window or switch to fullscreen.

## Python environment

Run uv from the repository root. The [Python version file](../.python-version) selects the 3.12 series. [pyproject.toml](../pyproject.toml) declares Python dependencies and [uv.lock](../uv.lock) records the resolved packages and hashes. `uv run --locked` synchronizes the environment before running a command and fails if the lockfile needs updating. To prepare the environment separately, use `uv sync --locked`. The old `--bootstrap` flag is no longer needed.

Set `UV_PROJECT_ENVIRONMENT` once per shell to keep the virtual environment under `.work/`. Use `.work/venv-windows` in PowerShell and `export UV_PROJECT_ENVIRONMENT=.work/venv-linux` in WSL. This prevents both hosts from replacing each other's Python environment. The uv package cache lives in `.work/uv-cache/`. Run generation on one host at a time.

Use `uv add` or `uv remove` to change Python dependencies and commit the updated manifest and lockfile together.

## Native dependencies

The separate [dependency project](../cmake/CMakeLists.txt) runs on the build host, including during cross-compilation. CMake verifies the CPM.cmake 0.42.0 download by SHA-256. CPM prepares SDL 3.2.30 from a hash-pinned archive and checks out the pcrecomp fork with DOS basic-block support. The runtime gets ymfm and the generator imports the MZ loader, decoder and lifter from that same checkout.

On first use, CMake clones [soarqin/pcrecomp](https://github.com/soarqin/pcrecomp/tree/dos-recomp) into a staging directory. It uses SSH when the DOS Ports origin uses GitHub SSH and HTTPS otherwise. The local `dos-recomp` branch tracks `origin/dos-recomp` and starts at the commit in [`cmake/pcrecomp.rev`](../cmake/pcrecomp.rev), even if the remote branch has advanced. CMake moves the prepared checkout into `.work/deps/pcrecomp/`.

Later builds reuse that checkout without pulling, switching branches or discarding edits. Before importing a generator, `build.py` checks that HEAD matches the pin. If the revision differs, preserve local work by moving the checkout aside before retrying. The script never searches a sibling checkout.

The generator stages its output before replacing changed files, so rerunning it on unchanged inputs avoids recompiling the large generated C files.

### Maintaining the fork

Make shared toolchain changes on `dos-recomp` in `.work/deps/pcrecomp/`. Check `git status -sb` and `git remote -v` there first. To switch an existing HTTPS checkout to SSH, run `git remote set-url origin git@github.com:soarqin/pcrecomp.git` inside that checkout.

You can test uncommitted changes while HEAD matches the pin. After committing in the fork, update `cmake/pcrecomp.rev` to the full commit ID and verify both ports. Publish the fork commit on `dos-recomp` before committing the pin in DOS Ports so a fresh clone can fetch it.

## Separate generation and CMake steps

The following commands build the same Release targets as the integrated verification command. Use the Python command above to run the replays.

```powershell
$env:UV_PROJECT_ENVIRONMENT = ".work/venv-windows"
$game = Read-Host "Original game directory"
uv run --locked build.py angel2 --game "$game" --generate-only
if ($LASTEXITCODE) { throw "Generation failed" }
$env:TMP = $env:TEMP = $env:TMPDIR = (Resolve-Path .work).Path
cmake -S . -B .work/angel2/win-amd64/release -G Ninja -DDOS_GAME=angel2 -DCMAKE_BUILD_TYPE=Release
cmake --build .work/angel2/win-amd64/release --parallel 8 --target Angel2 angel2_rules
```

CMake selects one game per build tree. The root project sets up common pcrecomp targets and the Windows compiler defaults when applicable. Each port lists its own generated sources and executables. The game and test executables appear in `.work/<id>/<host>/<configuration>/bin/`. The game directory is used only by generation, testing and explicit installation.

## Local files

Generated sources live in `.work/<id>/generated/`. Replay directories are unique per run. Keep the reports you need before clearing `.work/`. Removing that directory also removes the local dependencies. The next clean build needs network access to restore dependencies.
