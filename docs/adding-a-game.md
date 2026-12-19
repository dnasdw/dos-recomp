# Adding a game

Follow the [repository guidelines](../AGENTS.md). Use [Empire of the Angel II](../games/angel2/README.md) as a working example. Its addresses, file formats and helper routines apply only to that game.

## 1. Identify the input

Choose a short ID using lowercase ASCII letters, digits and underscores. Record which DOS launcher starts the game, which program it loads, and which files contain executable overlays or assets. For example, [Magic Dynasty](../games/dynasty/docs/port.md#original-installation) launches `GAME.EXE` from `PLAY.BAT`. The DOS extender and hardware setup utility are separate from the game.

Require the owner's installation through `--game`. Read it in place and verify the hashes of version-sensitive inputs before using any hard-coded offsets. Keep extracted bytes, maps, disassembly, generated sources and replay evidence under the ignored `.work/<id>/` directory. Keep original assets and generated binaries out of commits and releases.

## 2. Generate sources

Create `games/<id>/generate.py`. The shared CLI discovers it automatically and imports it after preparing the pinned dependency. Use relative imports for port modules.

| Python entry | Contract |
| --- | --- |
| `TARGET` | CMake game target name without the executable suffix. |
| `VERIFY_TARGETS` | Tuple of additional CMake targets for the full suite. Use `()` when none are needed. |
| `generate(game, out)` | Read the supplied game directory and write deterministic, flat source files into the supplied staging directory. The shared builder adds `notices.c`. |
| `package_assets(game, out)` | Optional hook for `--package-assets`. Copy only required resources into the isolated staging directory. |
| `tests/smoke.py` and `tests/verify.py` | Export `check(exe, game, work)`. Use the supplied paths and raise on failure. |

Reconstruct the loader's memory layout, relocation records, register state and overlay switches. Use Unicorn during generation when necessary to reproduce the original unpacker. Start static discovery at verified entry points, interrupt vectors and indirect call tables. Track writable code operands. Fail with the module and guest address for unresolved control flow.

Use [DOS helpers](../common/dos.py) to validate inputs. The [pcrecomp fork](https://github.com/soarqin/pcrecomp/blob/dos-recomp/docs/PIPELINE.md#dos-basic-blocks-with-guest-return-addresses) provides `analyze.load_dos(raw, base, entry=(cs, ip))` to check the relocated entry and return the image, SS and SP. Pass `com=True` for flat COM programs. Use `load_com` or `load_mz` when you need the actual entry registers. Pass verified roots to `blocks16.discover`. See [SWDA](../games/swda/generate.py) for a multi-EXE loader.

For a flat DOS/4GW LE image, use `le_parse.LEImage` to relocate the program and `le_parse.code_pointers` to seed its callbacks. Give `blocks32.discover` the image, base, exclusive code end and verified entry points. The statements from `step32.Step32().lift(block)` return the next linear EIP. Use [generate_flat](../common/translate32.py) for the page dispatcher. A port can list additional coverage-only CMake targets in `COVERAGE_TARGETS`.

Check candidate entry points against their callers. A relocation into a code section can point to inline data. For Watcom C++ tag-3 destructor lists, pass the verified (linear address, pair count) for each list to `le_parse.watcom_destructors(image, base, relocs, end, lists)`. The helper checks both absolute fixups per pair and returns the code targets. The [Magic Dynasty generator](../games/dynasty/generate.py) removes the list addresses from the roots and adds the procedures immediately following them. The [Dragon Sango generator](../games/dtk/generate.py) has lists of different lengths with the same tag. A CALL can also push the address of inline data for its callee to consume. Pass that verified CALL address in `noreturn_calls` to prevent decoding the data as a continuation. See [Super 2 SP](../games/super2sp/generate.py).

When callback arguments and stored callbacks share one code interval, `le_parse.relocated_callbacks(image, base, relocs, start, end)` combines both searches. It skips targets that are themselves relocated pointer slots, such as vtables. Check the remaining candidates for other inline data.

For runtime callback tables, `le_parse.relocated_stores` yields fixup sites and values stored by immediate MOV instructions. Check the destination code range before accepting these candidates. Use `blocks32.interrupt_stubs` to validate a known 256-entry INT/RET table. See [Super 2](../games/super2/generate.py) for both patterns.

Use `blocks32.watcom_frames(image, base, end)` for unoptimized Watcom code with stack frames. Where the compiler omits the frame pointer, `blocks32.watcom_stack_checks(image, base, end, checker)` finds calls to a verified stack checker preceded by a frame size. Limit each search to code with the matching layout.

For isolated loop tails in a verified compiler code region, set `loop_tails_until` on `blocks32.discover` to the region's exclusive end. It accepts a gap after an unconditional jump only if the entire gap consists of short or near jumps back to known instructions. The [Emperor generator](../games/emperor/generate.py) keeps the region boundary and exceptions in the port.

For latched VGA mode 12h, set `dos32_config.planar_vga`, define `RECOMP_DOS32_VGA` before including `recomp_types.h` and pass a `vga_byte(insn, mem)` predicate to `Step32`. Identify the byte MOV, MOVSX and MOVZX sites that can reach A0000h. Check REP MOVS, wide stores and other access forms against the [DOS32 runtime guide](https://github.com/soarqin/pcrecomp/blob/dos-recomp/docs/DOS32.md#flat-discovery-and-planar-video).

After discovery, run `blocks32.audit_switch_tables(image, base, end, blocks)` over ranges where gaps should be zero fill or inline tables. It recognizes zero padding and Watcom alignment NOPs and checks that every pointer names a discovered block. Use `skip` for verified non-table gaps and `table_starts` to map a gap with a known prefix to its first pointer. See [Super](../games/super/generate.py) and [Super 2](../games/super2/generate.py).

For a verified Microsoft EXEPACK executable, use `analyze.load_dos(unexepack.unpack(raw), base, entry=(cs, ip))`. The builder exposes the pinned unpacker in `tools/drm`. Compare the relocated bytes and stack with the original DOS stub in a reference test.

Keep table locations, instruction replacements and interrupt roots in the game's analysis function. Use `analyze.mz_far_pointers` for known regions of relocated callbacks and `blocks16.near_table` for near pointers. For several segmented tables, pass `blocks16.near_tables(data, base, tables)` a sequence of `(target_cs, table_seg, offset[, count[, stride]])` tuples. The defaults describe one pointer and a two-byte stride. See [First Queen IV](../games/fq4/generate.py) for tables shared between code and data segments.

For a direct call to an immutable `CALL r16 / RET` or `CALL r16 / RETF` wrapper, enable `register_thunks=True` in `discover`. A preceding `MOV r16, imm16` supplies a near callback in the wrapper's code segment. Keep roots for callbacks loaded from memory, as in the [Angel II battle overlay](../games/angel2/generate.py).

When every indirect near JMP through CS must resolve to a BX table, pass `indirect=blocks16.bx_switch_hook(module, base, data, unguarded=callback)`. The optional callback receives CS and the difference between the jump IP and the table offset. Return a count only for known unguarded tables. See [KOUKAI2](../games/koukai2/generate.py), which also passes `noreturn_calls` to stop discovery at known runtime exit calls.

For an indirect 16:16 CALL to a known host service, return `step16.host_far_call(inst, "xms")` from the replacement hook, substituting the relevant handler name. The generated block advances IP before calling the handler. The handler performs the service without a guest call frame. Keep the list of eligible sites in the game.

For a direct near or far call to a routine that never returns, pass the loaded entry in `noreturn_targets` to `blocks16.discover`. Use `noreturn_calls` for individual call sites. For a guest that modifies an INT instruction's vector byte, use `blocks16.writable_interrupt(inst)` in the replacement hook. Return `step16.pushf386(inst)` at a verified 16-bit processor probe that reads back reserved FLAGS bits. See the [SANGO2 generator](../games/sango2/generate.py).

For a far CALL or JMP whose pointer changes at runtime, call `blocks16.writable_far(inst)` in the `replace` hook and supply any guest targets separately. For a stack-built interrupt stub, use `blocks16.stack_interrupt(inst, vector_offset)` with the vector byte's offset from BP. Both helpers keep the original instruction length. Return `None` to let pcrecomp discover and lift the revised instruction.

Use `analyze.mz_pushed_far_pointers(raw, image, callees)` for callbacks passed by pushing the relocated segment and offset immediately before a far call. Supply the loaded CS:IP pairs of known callees.

For page-aligned MZ overlays with six-byte Microsoft LINK INT 3Fh stubs, use `analyze.link_mz_overlays` to build an analysis image and stub roots. Supply the first overlay segment, stub range and table offsets. Keep the resident image for guest RAM. Pass `on_overlay` to scan each part for callbacks, as in [SAN4PK](../games/san4pk/generate.py). For custom placement, use `analyze.load_mz_overlays` and `analyze.link_overlay_stubs` separately.

For an unpacked image, pass the image-relative offsets of relocated segment words to `analyze.relocated_far_pointers(image, sites, start, end)` or `analyze.relocated_far_calls(image, sites, start, end)`. Each returns pairs of an image offset and a CS:IP target. The offset identifies the pointer or the 9Ah call opcode respectively. Choose separate ranges for known callback data and code.

For compilers that load the offset into CX immediately before loading the relocated segment into DX, use `analyze.relocated_far_immediates(image, sites, cx_dx=True)`. The additional candidates have form `cx_dx`. Check that they refer to code before using them as roots. See the [SAN3 generator](../games/san3/generate.py). Its guarded switch also illustrates an even byte index. When `TEST AL,1` rejects odd values and `CMP AX,max` rejects out-of-range values at the same default, `blocks16.ax_switch_count` can infer the word count without a shift.

For a linked 8087 software emulator, use `discover(..., emu87_ints=True)` and provide the guest interrupt roots. The host must pass the saved IP to the emulator so it can read inline operands. The next compiled block starts after those operands. The option applies only to the current discovery run. For a known MSEM87 hardware probe on a machine without an x87, return `step16.msem87_probe(data, base, inst)` at its FNINIT entry. The helper verifies the instruction sequence and derives the probe word and fallback address. See [GIN4EX](../games/gin4ex/generate.py).

For a guarded word jump through `CS:[BX+disp]`, `ax_switch_count` recognizes doubling with SHL or ADD. The comparison can use a word or a sign-extended byte from 0 to 127, as in the [DRA4 direction table](../games/dra4/generate.py). It also recognizes a TEST mask and right shift that yield an even byte offset when both guards lead to the same default. Use the returned entry count with `near_table`. Mask the table displacement with `0xffff` before adding the segment's image offset.

Alternatively, `blocks16.bx_switch_targets` reads the guarded table directly. Pass `default_count` only for known unguarded tables. In overlays outside guest RAM, enqueue the targets and use `step16.static_bx_jump` for immutable tables. For inline 8087 operands, reserve writable space before a compiled RETF and pass its address to `step16.staged_emu87`.

Inside the replacement hook, call `blocks16.writable_disp16(inst)` when a direct memory operand's trailing offset changes at runtime. For a whole instruction that changes, return `step16.opcode_patch(inst, encodings, invalid="missing")`. Supply the original bytes first, including any segment prefixes, followed by each allowed replacement. They must be one to four bytes long, have equal lengths and normally contain no control transfers. See the [KOUKAI2 glyph renderer](../games/koukai2/generate.py).

For a two-byte slot that can become a short JMP or Jcc, pass `short_branches=True` to `opcode_patch`. Discovery follows the taken targets and fallthrough. See [Wo Long Zhuan](../games/wdragon/generate.py). For slots spanning multiple original instructions, use `step16.opcode_variants` and supply any taken targets separately.

Pass the relocated images and the analysis function to [`generate_images`](../common/translate.py). It wraps the C statements from `step16.lift_blocks` in the host's paged dispatcher and writes the module table.

## 3. Integrate the host

Put native code in `games/<id>/src/` and CMake targets in `games/<id>/CMakeLists.txt`. Reference generated files through `GENERATED`. The common host links `recomp16`, `dos_audio` and `dos_display`. Reuse game object files in diagnostic targets when comparing compiled behaviour. Keep game-specific DOS services, timing and graphics assumptions local.

For the [shared SDL host](../common/host.c), call `add_dos_port(Target 0 1 ...)` with the generated module numbers. The helper creates `<id>_core` and the executable. Provide `src/game.h` for dimensions, titles and constants, and `src/port.h` for image selection, startup, DOS EXEC/exit, interrupt extensions and file policy. The host includes the latter once, with access to its CPU and DOS state. See [SWDA hooks](../games/swda/src/port.h) and [Angel II hooks](../games/angel2/src/port.h).

When `BUILD_TESTING` is enabled, `add_dos_port` creates `<id>_rules` if the port has `tests/rules.c`. List it in `VERIFY_TARGETS`. Guard any custom verification targets with `if(BUILD_TESTING)`.

For a flat DOS/4GW program, call `add_dos32_port(Target)` to compile the output of `generate_flat`. Keep `src/main.c`, `src/machine.c`, `src/audio.c` and `src/step.h` in the game. Define the maximum `FRAME_WIDTH` and `FRAME_HEIGHT` before including [window32.h](../common/window32.h). Pass the initial game dimensions to `dos_open_window` and use `audio_open` in [sound.h](../common/sound.h) for the shared [desktop settings](build.md#desktop-settings). Coverage builds reuse the generated objects in the `<id>_probe` module with `tests/probe.c`. See [Super 2](../games/super2/CMakeLists.txt).

If the program installs a handler for an interrupt the host already implements, define `DOS_INTERRUPT_HOOK` in `game.h` and provide `static bool interrupt_hook(CPU *c, unsigned n)` in `port.h`. Return true after handling the interrupt or false to continue to the built-in service. See the [DRA4 launcher and font handlers](../games/dra4/src/port.h).

To enter a guest vector, call `cpu_interrupt16(c, n, c->ip)`. The helper saves FLAGS, CS and the return IP on the guest stack, clears IF and TF and reads the real-mode vector table. Pass a different return IP only when the host supplies the continuation, as in the BIOS timer chain.

For EMS, include [dos_ems.h](../common/dos_ems.h) in the port and route INT 67h to `dos_ems(c)`. Define `EMS_FRAME` (segment), `EMS_PAGES` (16 KiB pages) and `EMS_HANDLES` (including handle zero) before inclusion if the program needs a specific layout. The adapter writes the physical page list through the guest memory helpers. The pcrecomp runtime manages allocation and mapping.

For XMS programs that allocate buffers together and release them on exit, include [dos_xms.h](../common/dos_xms.h) in the port. Declare `void xms(CPU *);` in `game.h` and handle INT 2Fh functions 4300h and 4310h in `game_interrupt`. Map the verified far calls to `xms` in the generator. The host supports free space queries, allocation, release, move, lock and unlock in an 8 MiB pool. See the [GSE generator](../games/gse/generate.py) and [host](../games/gse/src/port.h).

Resolve original resources relative to the executable. Restrict game writes to the expected save and configuration files. Include the generated notices and document how to view them.

### CD-ROM games

For a single ISO 9660 data disc, set `GAME_ARCHIVE` to the image filename and define `DOS_CDROM` in the port's `game.h`. The [shared reader](../common/cdrom.h) exposes the image as a read-only DOS drive D. Drive C keeps the port's local file and save policy. An explicit drive prefix takes precedence over the current DOS drive. DOS opens use independent SDL streams for reads and seeks. The host provides drive selection, the root working directory, free space and MSCDEX drive detection through INT 2Fh functions 1500h and 150Bh.

The host loads the image into memory once. It supports the primary volume with 2048-byte sectors and single, contiguous file extents. Paths may include subdirectories. Lookup ignores ASCII case and the ISO version suffix. Parent traversal and writes to the disc are rejected. The ISO reader does not implement raw tracks, Joliet or disc changes.

For a mixed-mode disc, set `CD_AUDIO = True` in the game's `__init__.py` so the dependency build fetches the pinned stb_vorbis decoder. Call `add_cd_audio(<id>_core)` after `add_dos_port`. Define both `DOS_CDROM` and `DOS_CD_AUDIO`, and set `GAME_ARCHIVE` to the relative CUE path. See [ED3](../games/ed3/docs/port.md).

The [audio reader](../common/cd_audio.h) supports one quoted filename per track in the sheet's directory, sequential track numbers, optional audio pregaps and zero-based `INDEX 01` entries. Track 1 is a MODE1/2048 ISO. Later tracks are 44.1 kHz stereo Vorbis. INT 2Fh/1510h handles media, head position, disc and track queries, HSG playback and stop requests. Guest drivers control repetition. Only the current compressed audio track stays in memory during playback.

During generation, validate the disc hash with `checked_file` and pass the resulting bytes and a relative path to [`common.iso9660.iso_file`](../common/iso9660.py). The port decides which programs to recompile and how to handle EXEC. See the [GIN4EX generator](../games/gin4ex/generate.py) for an example.

#### Automatic disc changes

With all supported images present, the port must select the requested disc during play and when loading a save. The player must never see an insert-disc or disc-change message, wait for confirmation, press a hotkey or supply an extra key or click. Do not simulate input to dismiss a prompt. Preserve ordinary menus, dialogue and gameplay input.

Switch the data image and CD audio track table together. Keep existing file handles valid and report missing or invalid media. Keep the game-specific request and prompt handling in the port.

For acceptance, replay a transition from a fresh copy through the normal game menus. Cover cross-disc loads and in-game transitions where available, including a return to the first disc when supported.

1. Stop sending input after the action that triggers the change.
2. Check the actual mount, the resulting scene and the audio. A disc number in the save only identifies the request.
3. Check that the prompt never appears, even between captured frames. For example, use the coverage bitmaps to check the original prompt code.
4. In a separate copy, check that a wrong image produces a clear error without a retry loop. Record the routes and any untested cases in the port notes.

## 4. Verify and document

### Establish a playable build

Start with [generation and a clean build](build.md) on the current host. Use [replay](../common/replay.py) to stage the executable and libraries alongside a fresh copy of the required assets. Use a deterministic replay clock and set game options only in the copy. Exercise startup, input and audio, then save, exit and reload through the menus in a new process. Fix missing targets in discovery and missing DOS services in the host. Keep emulation confined to extraction and reference tests.

For [Magic Dynasty (风雪江山)](../games/dynasty/README.md), run the smoke test first, repeat the coverage command as cases are added, then verify a regular build with counters disabled.

```powershell
$game = Read-Host "Original DYNASTY directory"
uv run --locked build.py dynasty --game "$game" --test
uv run --locked build.py dynasty --game "$game" --verify --coverage
uv run --locked build.py dynasty --game "$game" --verify
```

### Extend gameplay coverage

1. Read `uncovered.md` and `summary.csv` in the new [coverage directory](build.md#guest-block-coverage) under `.work/<id>/coverage-*/`. Group gameplay gaps by module and `CS:IP` or linear EIP. Trace callers back to a player action, a state change or a hardware condition.
2. Prepare a valid save just before the event. Check the record layout, preserve checksums and vary one condition at a time. The [Dynasty replays](../games/dynasty/tests/campaign.py) check that construction fails at 699 silver and starts at 700 and 701. Use longer replays for events such as night attacks that depend on elapsed time and AI decisions.
3. Separate special setup from normal play. Dynasty uses the original `stage=N` option to create saves for missions 2–12. Mark those replays with `special=True`. Start a fresh process without the option and load each save through the title menu to measure gameplay. Keep script replacements and injected states out of gameplay counts.
4. Inspect frames before adopting their hashes. Check audio activity, saved fields or other observable results. Compare failures with DOS and document original quirks. Fix translation errors and retain cases that add coverage or catch regressions. After each batch, review the remaining gaps and update the [game table](../README.md) and the game's coverage notes.

### Check the results

Compare compiled code with the original DOS instructions separately. The [Dynasty block tests](../games/dynasty/tests/paths.py) start both implementations from matching states and check the next EIP, registers, defined flags, memory writes and I/O events. Retry a reference fault with a valid fixture. Fail on any mismatch. Recheck representative replays on a fresh copy with the regular build and compare the same checkpoints.

Report gameplay, special entries and DOS comparisons separately. Count each eligible block once in their union. Claim **100% block coverage** only when the union covers the entire inventory after documented, proven exclusions in `DEAD_BLOCKS`. Keep uncertain blocks in the total.

Continue testing through saves and normal input even when the union reaches 100%. Mark save-based verification **Complete** when the remaining gaps are impractical to reach that way. Record the tested revision, host, remaining conditions and untested scenarios. If a replay starts from a prepared ending, state where it begins.

In [Magic Dynasty](../games/dynasty/docs/port.md#coverage), DOS comparisons covered all 23,828 blocks while the first save and reload reached 26.94% through gameplay. Testing all twelve missions and extending battles raised gameplay coverage to 60.94%. The final suite included 92 gameplay replays and 11 special runs. The regular and instrumented builds produced identical images at all 558 checkpoints.

Link the game README and changelog from the root README. Start the game's [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) file with an Unreleased section. Put controls, revision details and coverage in the game's `docs/` directory. Confirm that Git lists only intended source, build definitions and documentation.

## 5. Review the generator for reusable logic

Look for repeated address exceptions that follow a compiler or file format rule. In Dynasty, 23 table offsets all skipped one to three zero bytes before aligned pointers. Teaching pcrecomp's existing table audit to recognize this padding removed those offsets. The game still supplies its hashes, interrupt roots, destructor layouts and compact switch prefixes. Keep host integration, packaging and replays in DOS Ports.

Follow [Maintaining the fork](build.md#maintaining-the-fork). Check the remote, branch and local changes in `.work/deps/pcrecomp/`. Add a synthetic regression test that reproduces the problem and rejects malformed inputs. Run the toolchain tests and `--verify` on the new port and another port using the same component. Dynasty used [XYS](../games/xys/generate.py) for this cross-check.

For a change intended to preserve behaviour, rerun `--verify --coverage` and compare the two `blocks.txt` files first. Bitmap positions depend on block order. If the inventories match, compare the replay bitmaps and DOS comparison results. Investigate any change to the inventory before interpreting a coverage difference.

Commit the toolchain change separately and publish it on the fork's `dos-recomp` branch before committing the new `cmake/pcrecomp.rev` in DOS Ports. Rebuild with the updated pin.
