# Working on DOS Ports

- Read [Adding a game](docs/adding-a-game.md) before starting a port. Keep game-specific code, tests and docs under `games/<id>/`.
- Require `--game`. Read original files in place and replay only on isolated copies. Install only when requested.
- Keep downloads, generated sources, builds, temporary files and evidence under the repository's ignored `.work/`. Never commit game bytes or generated output.
- Use the pinned local pcrecomp checkout and CMake. Fix the generator or host when translation fails. Keep emulation for extraction and reference tests.
- Follow [Build and test](docs/build.md). Verify from a fresh game copy, compare critical behaviour with the DOS code and report untested paths.
- Write English docs. Keep READMEs to Description, Build, CREDIT and LICENSE. Link the game changelog and root README. Put detailed guides in `docs/` or `games/<id>/docs/`.

## Coverage workflow for every game

- **Current platform only by default.** Run the full suite and collect coverage only on the current host.
- **Other platforms only when requested.** Test a small sample of saves already verified on the host. Choose distinct scenarios, including a changed or high-risk path. Load each save normally, replay a few inputs and compare the outcome with the host. Skip long runs and special entries. If no usable save exists, report the sample as untested.

- **Check the [game table](README.md) first.** Skip games marked Complete unless explicitly requested or a change affects their coverage.
- **Record each verified batch.** Update the table and the game’s coverage notes. Mark save-based verification Complete when the remaining gaps are impractical to reach through prepared saves and normal input. Document the evidence and limits in the game’s notes.

1. **Measure the baseline.** Run `uv run --locked build.py <id> --game "<original game directory>" --verify --coverage`. Read `uncovered.md` and `summary.csv` in the [coverage directory](docs/build.md#guest-block-coverage) under `.work/<id>/`. Group gameplay gaps by module and `CS:IP`, then trace callers to the actions or conditions that reach them.
2. **Prefer saves and normal input.** Capture or construct valid saves just before the target events. Preserve the game's format and checksums. Vary one condition at a time, including both sides of important thresholds. Load through the game's own menus and check observable results such as state changes, frames, audio or save contents. Use longer input replays when saves cannot capture the state or the game lacks saves.
3. **Recheck gameplay gaps after each batch.** Keep reproducible cases that add coverage or catch regressions. Continue looking for save-based cases even when combined coverage reaches 100%. Use special entries, script substitutions or injected CPU state only for gaps impractical to exercise through normal play. Document why and mark special replays with `special=True`. Keep compiled-path comparisons against DOS separate from gameplay.
4. **Fix and verify.** Reproduce failures, compare with DOS, fix the cause and retain a regression case. Rerun on a fresh copy and check representative replays in a regular build. Exclude only proven unreachable blocks via `DEAD_BLOCKS` with a reason for each exclusion. Keep uncertain blocks in the total.
5. **Report both measures.** Record the platform, game revision, gameplay hits, special entries, DOS comparisons, exclusions and remaining gaps. Count each eligible block once in the union. Claim full block coverage only when the union matches the eligible inventory. State which scenarios and platforms remain untested.

## When to change pcrecomp

- Fix a translation bug or add a reusable capability directly in pcrecomp when it applies to other DOS programs and fits an existing toolchain component. Examples include MZ relocation, decoding, control-flow discovery, instruction lifting and CPU semantics. Extend the existing implementation and add a synthetic regression test beside it.
- Keep game hashes, addresses, unpackers, interrupt roots, table layouts and patches in `games/<id>/`. Pass these through toolchain hooks. Keep the DOS Ports host, dispatch layout, packaging and replay infrastructure here, even when several games share them.
- Work in `.work/deps/pcrecomp/` on [soarqin/pcrecomp@dos-recomp](https://github.com/soarqin/pcrecomp/tree/dos-recomp). Check the remote, branch and local changes first. This is the long-lived integration branch. Handle upstream PRs and merges in separate sessions.
- Test the toolchain change and run both ports with `--verify`. Commit the toolchain change separately and publish it to the fork before committing a new `cmake/pcrecomp.rev` here. Keep the initial checkout URL and tracking branch in `cmake/CMakeLists.txt` aligned with the fork. Never overwrite an existing checkout during bootstrap.

<!-- CODEGRAPH_START -->
## CodeGraph

If the repository root has `.codegraph/`, use `codegraph_explore` or `codegraph explore "<question>"` before searching or reading code. Otherwise skip CodeGraph and do not create an index.
<!-- CODEGRAPH_END -->
