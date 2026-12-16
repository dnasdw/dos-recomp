# Working on DOS Ports

- Read [Adding a game](docs/adding-a-game.md) before starting a port. Keep game-specific code, tests and docs under `games/<id>/`.
- Require `--game`. Read original files in place and replay only on isolated copies. Install only when requested.
- Keep downloads, generated sources, builds, temporary files and evidence under the repository's ignored `.work/`. Never commit game bytes or generated output.
- Use the pinned local pcrecomp checkout and CMake. Fix the generator or host when translation fails. Keep emulation for extraction and reference tests.
- Follow [Build and test](docs/build.md). Verify from a fresh game copy, compare critical behaviour with the DOS code and report untested paths.
- Write English docs. Keep READMEs to Description, Build, CREDIT and LICENSE. Link the game changelog and root README. Put detailed guides in `docs/` or `games/<id>/docs/`.

<!-- CODEGRAPH_START -->
## CodeGraph

If the repository root has `.codegraph/`, use `codegraph_explore` or `codegraph explore "<question>"` before searching or reading code. Otherwise skip CodeGraph and do not create an index.
<!-- CODEGRAPH_END -->
