# Working on DOS Ports

- For a new port, follow [Adding a game](docs/adding-a-game.md) in order. **Reach Complete for save-based verification on the current host within the porting task.** Verify the final generator and replay scripts and preserve the baseline before extracting reusable logic.
- Use [the pinned local pcrecomp checkout and CMake](docs/build.md). Require `--game`, read the original installation in place and replay only on isolated copies. Install only when requested. Limit emulation to extraction and reference tests.
- Keep game-specific code, tests and docs under `games/<id>/`. Keep downloads, generated sources, builds, temporary files and evidence under the ignored `.work/`. Never commit game bytes or generated output.
- Write English docs. Keep READMEs to Description, Build, CREDIT and LICENSE. Link the game changelog and root README. Put detailed guides in `docs/` or `games/<id>/docs/`.

## Coverage workflow for every game

- Check the [game table](README.md) before a coverage pass. Skip games marked **Complete** unless explicitly requested or a change affects their coverage.
- On the current host, run the [full suite with coverage](docs/adding-a-game.md#establish-a-playable-build). Follow the [gameplay loop](docs/adding-a-game.md#extend-gameplay-coverage) and update the table and game notes after every verified batch. Continue even at 100% in **All tests**. Apply the [completion checks](docs/adding-a-game.md#check-the-results) before marking **Complete**. If blocked, leave **In progress** and report the blocker and next case.
- **Other platforms only when requested.** Test a small sample of saves already verified on the host. Choose distinct scenarios, including a changed or high-risk path. Load each save normally, replay a few inputs and compare the outcome with the host. Skip long runs and special entries. If no usable save exists, report the sample as untested.

## When to change pcrecomp

- Use existing pcrecomp APIs during porting. Keep new logic local through step 4. If a confirmed toolchain bug blocks correct translation or verification, fix only that bug with a synthetic regression test and resume verification. Defer extraction to [step 5](docs/adding-a-game.md#5-review-the-generator-for-reusable-logic).
- Extend an existing pcrecomp component for rules that apply to other DOS programs, such as relocation, decoding, control-flow discovery, lifting and CPU semantics. Follow [Maintaining the fork](docs/build.md#maintaining-the-fork) for tests, publication and pin updates.
- Keep game hashes, addresses, unpackers, interrupt roots, table layouts and patches in `games/<id>/`. Pass these through toolchain hooks. Keep the DOS Ports host, dispatch layout, packaging and replay infrastructure here, even when several games share them.

<!-- CODEGRAPH_START -->
## CodeGraph

If the repository root has `.codegraph/`, use `codegraph_explore` or `codegraph explore "<question>"` before searching or reading code. Otherwise skip CodeGraph and do not create an index.
<!-- CODEGRAPH_END -->
