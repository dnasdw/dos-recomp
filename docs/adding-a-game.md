# Adding a game

Follow the [repository guidelines](../AGENTS.md) and work through these steps in order. **A new port must reach Complete for save-based verification on the current host.** A successful build or 100% in **All tests** still requires the [gameplay survey](#extend-gameplay-coverage). Keep new logic in the port through [step 4](#4-verify-and-document). The only exception is a [blocking toolchain bug](../AGENTS.md#when-to-change-pcrecomp).

## 1. Identify the input

Choose a short ID using lowercase ASCII letters, digits and underscores. Record which DOS launcher starts the game, which program it loads, and which files contain executable overlays or assets. For example, [Magic Dynasty](../games/dynasty/docs/port.md#original-installation) launches `GAME.EXE` from `PLAY.BAT`. The DOS extender and hardware setup utility are separate from the game.

Read the installation in place via `--game`. Use [checked_file](../common/dos.py) to check SHA-256 hashes before applying revision-specific offsets. Keep extracted bytes, disassembly, build output and replay evidence under `.work/<id>/`. Never distribute game bytes or generated binaries.

Create `games/<id>/` with a README, a [changelog](https://keepachangelog.com/en/1.1.0/) starting with Unreleased and a `docs/` directory for controls, revision details and coverage notes. Link the README, changelog and coverage notes in the [game table](../README.md). Start **Save-based verification** as **In progress**. Leave unmeasured figures blank.

## 2. Generate sources

[build.py](../build.py) discovers `games/<id>/generate.py` automatically. It imports the game package before preparing dependencies and the generator afterwards. Keep package initialization independent of pcrecomp and use relative imports for game modules.

| Entry in `generate.py` | Contract |
| --- | --- |
| `TARGET` | CMake executable target without a filename suffix. |
| `VERIFY_TARGETS` | Tuple of additional targets for `--verify`. Use `()` if none are needed. |
| `COVERAGE_TARGETS` | Optional tuple of additional targets for `--verify --coverage`. |
| `generate(game, out)` | Read the original installation and write deterministic files directly into the staging directory. The builder adds `midi_bank.h` and `notices.c`. |
| `package_assets(game, out)` | Optional hook for `--package-assets`. Copy only required resources to the staging directory. |

Reconstruct the loader's memory layout, relocations, initial registers and overlay switches. Use Unicorn for extraction and reference tests only. Verify entry points, interrupt vectors, callback tables and writable code operands against the DOS instructions. Fail on unresolved transfers with the module and guest address.

- For [real-mode COM or MZ](port-reference.md#real-mode-com-and-mz), call [generate_images(out, images, analyze)](../common/translate.py) with a sequence of `(module, base, data, ss, sp)` tuples. Have `analyze(module, base, data)` return decoded instructions and block heads from `blocks16.discover`. See [SWDA](../games/swda/generate.py).
- For [flat DOS/4GW LE](port-reference.md#flat-dos4gw-le), pass the output directory, module name, relocated image, entry, stack, discovered blocks, interrupt handlers and `Step32` lifter to [generate_flat](../common/translate32.py). See [Magic Dynasty](../games/dynasty/generate.py).

Both generators write `blocks.txt` in hit-counter order. Keep each module and address pair unique, including when combining several programs.

## 3. Integrate the host

Put native code in `src/` and call the matching [CMake helper](../common/port.cmake) in the game's `CMakeLists.txt`. Use the same target name as `TARGET` and reference generated files through `GENERATED`.

- For **real mode**, call `add_dos_port(Target 0 1 ...)` with the generated module numbers. Provide `src/game.h` for dimensions, titles and constants, and `src/port.h` for startup, image selection, DOS EXEC/exit, [host services](port-reference.md#host-services) and file policy. See [Angel II](../games/angel2/src/port.h).
- For **DOS/4GW**, call `add_dos32_port(Target)`. Provide `src/main.c`, `src/machine.c`, `src/audio.c` and `src/step.h`. Use the shared [display and audio](port-reference.md#display-and-audio) settings. See [Super 2](../games/super2/CMakeLists.txt).

Resolve original resources relative to the executable. Restrict game writes to the expected save and configuration files. Include the generated notices and document how to view them.

### CD-ROM games

Use the [media reference](port-reference.md#iso-and-mixed-mode-media) to configure the disc reader and audio. For multi-disc games, include the following cases in the verification suite.

#### Automatic disc changes

With all supported images present, the port must select the requested disc during play and when loading a save. The player must never see an insert-disc or disc-change message, wait for confirmation, press a hotkey or supply an extra key or click. Do not simulate input to dismiss a prompt. Preserve ordinary menus, dialogue and gameplay input.

Switch the data image and CD audio track table together. Keep existing file handles valid and report missing or invalid media. Keep the game-specific request and prompt handling in the port.

For acceptance, replay a transition from a fresh copy through the normal game menus. Cover cross-disc loads and in-game transitions where available, including a return to the first disc when supported.

1. Stop sending input after the action that triggers the change.
2. Check the actual mount, the resulting scene and the audio. A disc number in the save only identifies the request.
3. Check that the prompt never appears, even between captured frames. For example, use the coverage bitmaps to check the original prompt code.
4. In a separate copy, check that a wrong image produces a clear error without a retry loop. Record the routes and any untested cases in the port notes.

## 4. Verify and document

### Connect the tests

Implement `check(exe, game, work)` in both `tests/smoke.py` and `tests/verify.py`. Raise on failure. The builder runs only the selected suite, so include essential smoke checks in verification. Create an isolated run directory with [common.replay.directory(work)](../common/replay.py). Copy the required assets there yourself. `replay(exe, run, events)` stages the executable and libraries and runs the inputs. Use a deterministic clock and change settings only in the copy.

Guard custom test targets with `if(BUILD_TESTING)`. For real-mode games with `tests/rules.c`, list the automatically defined `<id>_rules` in `VERIFY_TARGETS`. Invoke any required game-specific test programs from the suite.

Compare compiled blocks with DOS from matching states. Check control flow, registers, defined flags, memory and I/O. Retry reference faults with valid fixtures and fail on mismatches. Reuse the compiled game objects and keep these results separate from gameplay.

- For the shared real-mode checker, supply `tests/path_cases.py` with module counts and any required fixtures. The builder runs [dos_paths](../common/tests/paths.py) automatically during coverage. See [Angel II](../games/angel2/tests/path_cases.py).
- For DOS/4GW, provide `tests/probe.c` and set `COVERAGE_TARGETS = ("<id>_probe",)` with the actual build ID. When `common.replay.coverage_dir` is set, call the probe from [verify.py](../games/dynasty/tests/verify.py) and return the [compared block keys](../games/dynasty/tests/paths.py) exactly as written in `blocks.txt`.

### Establish a playable build

From the repository root, run the smoke test on a clean build. Use [the launcher for your host](build.md#one-command). The examples use Windows PowerShell. On Linux or macOS use `./build.sh` with the same arguments.

```powershell
$id = Read-Host "Game build ID"
$game = Read-Host "Original game directory"
.\build.cmd "$id" --game "$game" --test
```

Check startup, input and audio. Where saves exist, save, exit and reload through the menus in a new process. Fix missing targets in discovery and missing DOS services in the host. Then run the full suite to establish the baseline.

```powershell
.\build.cmd "$id" --game "$game" --verify --coverage
```

### Extend gameplay coverage

Repeat this loop while any practical gameplay case remains. Work from the **Gameplay gaps** in the latest [coverage report](build.md#guest-block-coverage), even when DOS comparisons cover every block.

1. Group the gaps in `uncovered.md` by module and `CS:IP` or linear EIP. Trace callers to player actions, state changes or hardware conditions.
2. Capture or construct valid saves just before those events. Preserve the record layout and checksums. Load through the game's menus, vary one condition at a time and test both sides of important thresholds. The [Dynasty replays](../games/dynasty/tests/campaign.py) test construction at 699, 700 and 701 silver. Try longer input sequences for transient states and games without saves.
3. Use special setup only where normal play is impractical. Explain why and mark direct entries, script substitutions and injected states with `special=True`. For example, Dynasty uses `stage=N` to create mission saves. Only the subsequent fresh launches without that option and normal menu loads count as gameplay.
4. Check visible outcomes, audio activity or saved fields. Inspect frames before adopting hashes. Compare failures with DOS, document original quirks and fix port defects. Retain reproducible cases that add coverage or catch regressions.
5. Rerun `--verify --coverage` after each batch. Update the game table and coverage notes from the new `summary.csv`. Review the remaining groups and try the next feasible case, even if the last batch added no hits.

### Check the results

Mark **Complete** in both the game table and the game's notes only when all three checks pass. If blocked, leave **In progress**, record the blocker and next case, and report the port as unfinished. Do not start step 5.

1. **Justify the remaining gaps.** For each group, record representative addresses, the conditions needed, the saves or inputs tried and why further normal play is impractical. Return to the loop for any feasible route. There is no gameplay percentage threshold.
2. **Verify the final generator and replay scripts.** Run `--verify --coverage` on a fresh copy. Keep the resulting coverage directory, including the ordered inventory, replay bitmaps and DOS comparison reports. Run `.\build.cmd "$id" --game "$game" --verify` without counters on a fresh copy and compare representative checkpoints. Resolve differences and repeat affected checks.
3. **Record the evidence.** Document the host, game and pcrecomp revisions, gameplay hits, special entries, DOS comparisons, exclusions, eligible total and [union](build.md#guest-block-coverage). Identify untested scenarios and platforms. State where prepared endings begin. Report only results reproduced by the retained suite.

For example, [Magic Dynasty](../games/dynasty/docs/port.md#coverage) already had DOS comparisons for all 23,828 blocks when gameplay reached 26.94%. Replaying all twelve missions and extending battles raised gameplay to 60.94%.

## 5. Review the generator for reusable logic

Before editing pcrecomp for reuse, including uncommitted changes, confirm **Complete** and a saved baseline for the current generator and test scripts. If either is missing, return to [step 4](#check-the-results).

Look for repeated exceptions that follow a compiler or file format rule. For example, Dynasty replaced 23 table offsets with a shared check for alignment padding. Apply the [ownership rules](../AGENTS.md#when-to-change-pcrecomp). If no reusable rule remains, skip extraction and go to the final report.

For an extraction, follow [Maintaining the fork](build.md#maintaining-the-fork). Before committing, rerun `--verify --coverage` with the same inputs and cases. Compare the ordered `blocks.txt` files first. Bitmap positions depend on block order. With matching inventories, compare each replay bitmap, observable checkpoints and DOS comparison results. Investigate any differences. If the inventory or gameplay coverage changes, reopen verification as **In progress** and repeat step 4 before proceeding.

### Final report

Check that Git lists only intended source, build definitions and documentation. Report gameplay and all-tests coverage, save-based verification status, remaining limits and any toolchain changes. If the pin changed, record the new revision and comparison results alongside the original baseline.
