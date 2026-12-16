# Working on DOS Ports

- Read [Adding a game](docs/adding-a-game.md) before starting a port. Keep game-specific code, tests and docs under `games/<id>/`.
- Require `--game`. Read original files in place and replay only on isolated copies. Install only when requested.
- Keep downloads, generated sources, builds, temporary files and evidence under the repository's ignored `.work/`. Never commit game bytes or generated output.
- Use the pinned local pcrecomp checkout and CMake. Fix the generator or host when translation fails. Keep emulation for extraction and reference tests.
- Follow [Build and test](docs/build.md). Verify from a fresh game copy, compare critical behaviour with the DOS code and report untested paths.
- Write English docs. Keep READMEs to Description, Build, CREDIT and LICENSE. Link the game changelog and root README. Put detailed guides in `docs/` or `games/<id>/docs/`.

## When to change pcrecomp

- Fix a translation bug or add a reusable capability directly in pcrecomp when it applies to other DOS programs and fits an existing toolchain component. Examples include MZ relocation, decoding, control-flow discovery, instruction lifting and CPU semantics. Extend the existing implementation and add a synthetic regression test beside it.
- Keep game hashes, addresses, unpackers, interrupt roots, table layouts and patches in `games/<id>/`. Pass these through toolchain hooks. Keep the DOS Ports host, dispatch layout, packaging and replay infrastructure here, even when several games share them.
- Work in `.work/deps/pcrecomp/` on [soarqin/pcrecomp@dos-recomp](https://github.com/soarqin/pcrecomp/tree/dos-recomp). Check the remote, branch and local changes first. This is the long-lived integration branch. Handle upstream PRs and merges in separate sessions.
- Test the toolchain change and run both ports with `--verify`. Commit the toolchain change separately and publish it to the fork before committing a new `cmake/pcrecomp.rev` here. Keep the initial checkout URL and tracking branch in `cmake/CMakeLists.txt` aligned with the fork. Never overwrite an existing checkout during bootstrap.

<!-- CODEGRAPH_START -->
## CodeGraph

If the repository root has `.codegraph/`, use `codegraph_explore` or `codegraph explore "<question>"` before searching or reading code. Otherwise skip CodeGraph and do not create an index.
<!-- CODEGRAPH_END -->
