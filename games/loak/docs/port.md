# Lords of Ancient Kingdom desktop port

## Files and controls

`PLAY.BAT` runs `dos4gw loak.exe`. The supported release identifies itself as The OCIV Game V1.2b, U&J Technology, 1998. [Generation](../generate.py) verifies SHA-256 for the executable and both ISO images. Keep the CUE sheets and Ogg track names, including spaces, as supplied. The two discs have different track lists. The port chooses the disc during play.

The game reads files beside the executable. Point and click to select, right-click to back out and use Esc to dismiss objectives. Move the pointer to a map edge to scroll. F11 or Alt+Enter toggles fullscreen. Use `--scale 2` for a double-size window. To continue an existing campaign, copy its `UJnn.SAV` files to the separate play folder's `SAVE` directory. The port permits game writes only to these saves and `OCIV.CFG`. The original directory is used only as input during builds and verification.

## Translation

The DOS/4GW LE image starts at linear address `00400000`. Entry is `0048E1F0` and the initial stack is `0057FF80`. The C dispatcher has 67,337 basic blocks containing 311,183 decoded instructions. Unknown targets terminate with the caller EIP. Unicorn is used only for reference tests.

Relocated pointers, callback stores and immediates, Watcom frames, interrupt handlers, two INT/RET tables and explicit compiler tails seed discovery. The gap audit covers the application up to `00482D6C` (exclusive). It checks padding and every target in the inline switch vectors. Four vectors have compact index prefixes. Two apparent pointer targets at `004CD95C` and `004CDA1C` are Miles instrument descriptions. Library callback filters, disc selection, dispatch, the IDTR and the list of interrupt roots belong to this image.

The SDL3 desktop host presents VBE video and injects keyboard, mouse and timer events. The compiled Smacker decoder uses a fixed 486 feature profile for its two CPUID queries. The host mounts ISO data and CD audio at the game's media request at `00446AF9`. Both images stay alive across swaps for open handles. The host implements the Miles calls used by the sound and movie wrappers, including alternating sample buffers. The original DOS/4GW loader, sound setup utility, auxiliary DOS drivers and optional VBE accelerator are outside the translated executable.

The generated switch preserves the original guest control flow. pcrecomp supplies the LE loader, `relocated_immediates` for PUSH or MOV arguments and the optional unaligned-vector check in `audit_switch_tables`. The latter infers 0–3 bytes of Watcom NOP padding from the end of a pointer vector, then checks each target. The port only supplies explicit offsets for the four indexed vectors at `0044BD2D`, `0046176B`, `00468B09` and `0046918B`. The ordered block list was byte-identical before and after extraction.

## Automatic disc changes

The host mounts the requested disc before the game checks `LOAK.ID`. A successful first check used to skip the update to the game's own disc number. This left a western campaign autosave pointing to disc one. After validation, the host now redirects `00446B18` to the game's success block at `00446B73`, which updates `0053CB08`. The game writes the zero-based value 1 at offset `4DFD` in the western `UJ52.SAV`. A failed check at `00446B1D` reports the rejected image.

The [disc-change checks](../../../docs/adding-a-game.md#automatic-disc-changes) let the western introduction reach the first dialogue without skipping the movie. A cold restart loads the western autosave from slot 51 on disc two and plays track 4. Another replay starts in a disc-two battle and loads the eastern battle on disc one through the system menu, with track 2. Neither load takes input after slot selection. The tests check the mounted disc, frames and audio. Coverage rejects any visit to the prompt at `00446B40`.

In a separate test copy, pointing the second CUE at the first ISO caused a disc-two load to exit with status 1 and report `LOAK disc 2 failed validation`.

## Coverage

### Longer Windows x64 replays

The replay continues issuing the same orders after turn ten, checks four frames through 105,000 retraces and verifies the retained rotating save at (9, 34) with 178 HP. Continuing the same sequence on stages 3, 9, 101 and 109 produced no additional hits. The town stops responding to the battle commands.

The 176 normal replays reached **25,930 of 67,337 eligible blocks (38.51%)**, up 4 from 25,926. There were no special entries. The DOS comparisons covered all 67,337 eligible blocks. The union was 100%. No blocks were excluded.

Save-based verification is **Complete**. Both builds passed the [long replay survey](../../../docs/build.md#long-replay-survey) checks.

### Windows x64 follow-up

The longer sequences use the game-written autosaves for stages 3, 9, 25, 101, 102 and 109. The two stage 109 runs vary the response to an on-screen confirmation. The stage 102 run reaches turn 10 at (9, 34) with 178 HP. The stage 101 run reaches turn 8, and stage 9 reaches turn 5. The suite checks the saved fields where the game writes a new rotating save, plus images and audio through 50,000 retraces. Later turns still depend on AI choices and the formation at each confirmation.

The 175 normal replays reached **25,926 of 67,337 eligible blocks (38.50%)**. There were no special entries. The suite compared all 67,337 eligible blocks using individual x86 reference fixtures. The union was 100%. No blocks were excluded.

Save-based verification is **Complete** for this revision. The [verification runs](../../../docs/build.md#startup-and-save-survey) used fresh copies with and without counters.

### Previous results

Windows x64, OCIV 1.2b. The inventory is the generated switch cases in the single `loak` module. There are no special replays or exclusions.

| Batch | Menu replays | Gameplay | Share | DOS comparisons | Union |
| --- | ---: | ---: | ---: | ---: | ---: |
| Title and first dialogue loaded from slot 51 | 1 | 7,423 | 11.02% | 0 | 7,423 / 67,337 |
| Campaigns, versus, shop, combat, manual save and reload | 55 | 20,636 | 30.65% | 67,337 | 67,337 / 67,337 |
| Longer battles, skills, items, deployments, tavern and late scenarios | 153 | 24,950 | 37.05% | 67,337 | 67,337 / 67,337 |
| Promotion and resurrection thresholds | 155 | 25,392 | 37.71% | 67,337 | 67,337 / 67,337 |
| Arena tiers, slot 53 and failure transitions after extraction | 165 | 25,574 | 37.98% | 67,337 | 67,337 / 67,337 |
| Western introduction, autosave restart and return to disc one | 168 | 25,599 | 38.02% | 67,337 | 67,337 / 67,337 |

**Save-based verification is Complete on Windows x64.** The 168 replays checked 681 captured frames. They hit 20,891 of 35,651 application blocks and 4,708 of 31,686 library blocks. Of the 41,738 blocks still unseen in play, 14,760 belong to the application and 26,978 to libraries. The DOS comparisons cover all eligible blocks independently, including the old shortcut at `00446B18`. The unique union is 67,337 of 67,337 (100%). Each row is a separate run. No gameplay coverage is credited for running a compiled block in isolation.

Fresh instrumented and regular builds produced byte-identical frames, replay traces, 507 save files and 168 configurations. The 165-replay batch also verified a staged release with an empty save directory.

## Reproducing the tests

Use a clean original copy with the supplied `OCIV.CFG` and the three matching rotating saves. [The suite](../tests/verify.py) checks save hashes. The tested configuration has SHA-256 `9860686cbad67a29405c3d40166e9acc7207ac0aa438591037b77b822406f2be`. It stages the assets once and links read-only files into fresh replay directories. Configuration and saves have separate writable copies. `--test` exercises an empty save directory. The default release build and instrumented build share the same frame expectations.

```powershell
$game = Read-Host "Original LOAK directory"
uv run --locked build.py loak --game "$game" --verify --coverage
uv run --locked build.py loak --game "$game" --verify --package-assets
```

Each coverage run produces `summary.csv`, `uncovered.md`, `blocks.txt`, per-replay bitmaps and `probes.tsv` in `.work/loak/coverage-*/`. The bitmap indexes are the ordered EIPs in the flat `loak` module.

### Gameplay evidence

[The campaign cases](../tests/campaign.py) boot the title and use mouse and keyboard input. Prepared saves preserve the count-prefixed 396-byte unit records and 313-byte inventories written by the game at `00405F5F`. The team count starts at file offset `4E15`. An intermission has an empty opposing roster and no battle event tail. Mid-battle cases retain that tail. The game accepts the records through its own load screen. No replay substitutes scenario scripts or enters a guest function directly.

- The suite checks the opening, both protagonists, local versus play, options, quitting, loading slots 51–53, manual saving and a cold restart, town and combat saves, map and unit views, moves, attacks, counters and waiting.
- It varies MP at 26/27, ST at 24/25, sword money at 49/50 and the budget for two potions at 299/300. The latter leaves one potion and 149 gold or two potions and zero gold. Revival costs 42, and the tested warrior gets the class choice at level 18. The herb test checks HP 20 to 160 in the next rotating save.
- It exercises several skill schools, consumables, inventory, equipment, church and tavern menus, two job descriptions, three arena fee thresholds (100, 200 and 300), deployments, reinforcements, dialogue, mission failure, victory and a narrative epilogue. The longer runs reuse actual game-written autosaves. They include a first victory into stage 2, a stage 3 fight to turn 8, stage 131 to turn 13, and eastern deployments through stage 135.
- The game must exit at the expected tick with digital samples and the expected first and last CD tracks. The suite compares the concatenated frame bytes for each case with [SHA-256 expectations](../tests/frames.txt). It also checks saved state including selected stages, turns, coordinates, HP, save sizes and an audio setting. Frames are native regression baselines.

### DOS comparison

[The probe](../tests/probe.c) invokes the same compiled switch cases as the desktop executable. [The reference runner](../tests/paths.py) executes the matching relocated x86 instructions in Unicorn in protected mode. It checks the hit index, successor EIP, general registers, selected defined flags, memory writes and observable interrupt and port events. It restores state between probes. Retries use other initial states only for reference faults. A disagreement fails immediately. The rotate at `004DBA5C` must pass carry to RCL even for a complete rotation of AH. At `0050EAD7` FPREM must publish quotient bits to the following FNSTSW.

As a separate check, the runner executes the quantity decision at `0047A66E` and the resurrection fee decision at `0047CE0B` on the original x86 code. For both sides of each threshold it checks whether the native replay took the success branch. These four cases add no new blocks to the union.

One matching entry state per block establishes block coverage. It does not exhaust branch outcomes, x87 or MMX register contents, timing, guest inputs or full-game equivalence. Some paths that depend on actual hardware or drivers only run in the isolated comparisons.

The lift regressions also use small synthetic instructions in pcrecomp. As an additional local check, native Windows x64 instructions agreed with the emitted C in 1,572,864 rotation tests (8-, 16- and 32-bit operands with both initial carry states) and 15,912 finite x87 tests of remainders and quotient bits. Unicorn differs from the host FPREM1 on some signed and halfway cases. This image uses FPREM at `004FC241` and `0050EAD7`, with no FPREM1 instructions.

## Remaining paths

The gameplay gap review grouped the addresses by enclosing Watcom routine and followed call sites. Repeating the opening, leaving the title idle for 25,600 ticks, panning through more towns and extending the epilogue yielded little or no new coverage. The last useful additions came from the class change panel, revival, individual arena entries and mission failure. More time alone does not select arbitrary items, flags, combat rolls or alternate driver backends.

- `00469FAB` and `0046B8D3` are developer stat and map controls. `0046C12D` calls the roster dump at `0042902F` and refers to `SAVE\*.DBG`. These are outside ordinary save and menu play.
- The animation code at `004721EC` and `004729BE` includes ANI and FLIC paths. The original media and settings exercise the shipped playback paths. The host bypasses DOS audio driver internals and selects one display and CPU profile. Watcom failure handling, real-mode helpers, unselected display, audio and codec implementations are poor targets for manipulating saves.
- The remaining branches of `004372E7`, `0044A386` and `004554D9` depend on exact battle, effect or presentation states. Saves do not capture every transient step. The suite samples regular and prepared battles, multiple schools, targets and thresholds. Exhausting all item, roster, turn, event and random-state combinations through legal saves is impractical. Unknown blocks remain eligible.
- Prepared saves can enter stages without a continuous history. Tests do not establish an uninterrupted playthrough, every ending, a full optional mission, every class or skill, or multiplayer balance. Invalid combinations of campaign, media and scenario can fail in the guest. In exploratory trials, forcing a later scene with an inconsistent disc field led to `#F089`. Scenario numbers 173 and 191 are outside the 150-entry intermission map. Using them as map destinations made the game read non-coordinate bytes from `LOAKUP.013` and fault in drawing at `0043EE6D`. The fixture builder rejects these out-of-range destinations. Their use in other script contexts has not been tested.
- Only Windows x64 was tested. Fullscreen and physical-device timing, exact sound balance and pan, all optional driver probes, non-default sound configurations, other releases and other platforms remain unverified. The tests use the desktop executable with deterministic input and a virtual clock. The runtime logs unsupported startup probes (including VBE palette width and optional DPMI and Windows services) and continues with the available drivers.
