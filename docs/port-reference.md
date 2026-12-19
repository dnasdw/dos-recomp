# DOS port reference

Use the sections that match the program identified in [Adding a game](adding-a-game.md). Check signatures in the [pinned checkout](build.md#native-dependencies) under `.work/deps/pcrecomp/tools/`. The builder exposes `disasm`, `lift`, `drm` and `le` on the Python import path. Addresses and layouts in the examples belong to those game revisions.

## Real-mode COM and MZ

### Loading and overlays

- [`analyze.load_dos(raw, base, entry=(cs, ip))`](https://github.com/soarqin/pcrecomp/blob/dos-recomp/docs/PIPELINE.md#dos-basic-blocks-with-guest-return-addresses) validates the relocated entry and returns the image, SS and SP. Set `com=True` for flat COM files. Use `load_com` or `load_mz` to obtain CS and IP as well.
- For verified Microsoft EXEPACK files, unpack with `unexepack.unpack(raw)` before loading. Compare the relocated bytes and stack with the DOS stub in a reference test.
- For Microsoft LINK INT 3Fh stubs, use `analyze.link_mz_overlays` to build a separate analysis image and stub roots. Keep the resident image in guest RAM. Supply the first overlay segment, stub range and table offsets. Use `on_overlay` to scan callbacks as in [SAN4PK](../games/san4pk/generate.py) and `header_numbers=True` for MZ numbers with gaps as in [NOBU6](../games/nobu6/generate.py). For custom placement, combine `analyze.load_mz_overlays` with `analyze.link_overlay_stubs`.

### Callback roots and jump tables

| Pattern | How to collect targets |
| --- | --- |
| Near pointers | Use `blocks16.near_table` with an image offset. For segmented tables pass `(target_cs, table_seg, offset[, count[, stride]])` records to `blocks16.near_tables`. Defaults are one pointer and a two-byte stride. See [First Queen IV](../games/fq4/generate.py). |
| MZ callbacks | Use `analyze.mz_far_pointers` for verified table ranges and `analyze.mz_pushed_far_pointers` for pointers pushed just before calls to known callees. |
| Unpacked image | Pass the image-relative relocation sites to `analyze.relocated_far_pointers` for data or `analyze.relocated_far_calls` for code. Each yields the pointer or CALL offset and a CS:IP target. For consecutive CX and DX loads, enable `cx_dx=True` in `analyze.relocated_far_immediates` as in [SAN3](../games/san3/generate.py). |
| QuickBASIC | Pass loaded module segments, relocated calls and verified runtime entries to `blocks16.quickbasic_calls` for roots and non-returning call sites, including ON GOTO tables. See [Stardom](../games/stardom/generate.py). |
| Immutable CALL r16 followed by RET or RETF | Set `register_thunks=True` in `blocks16.discover` for callbacks loaded by the immediately preceding MOV from an immediate. Supply memory-loaded callbacks separately as in [Angel II](../games/angel2/generate.py). |

For jumps through `CS:[BX+disp]`, choose the helper that matches the verified compiler output.

- Use `blocks16.bx_switch_hook(module, base, data, unguarded=callback)` if every indirect near JMP through CS must resolve to a BX table. The optional callback receives CS and the jump IP minus the table offset. Return counts only for known unguarded tables. See [KOUKAI2](../games/koukai2/generate.py).
- In a custom hook, `blocks16.bx_switch_targets` reads targets in order. Supply `default_count` only for verified unguarded tables. For immutable tables outside guest RAM, enqueue the targets and inline them with `step16.static_bx_jump`.
- To get just the entry count, `blocks16.ax_switch_count` recognizes SHL or ADD doubling and guarded even byte offsets with an optional shift. Mask the displacement with `0xffff` before adding the segment's image offset. See [DRA4](../games/dra4/generate.py).

### Instruction hooks

Pass `indirect(cs, inst, add)` to `blocks16.discover` to enqueue computed targets with `add(cs, ip)`. Use `noreturn_targets` for direct callees that never return and `noreturn_calls` for individual sites.

In `replace(cs, inst)`, return `None` after rewriting an operand in place, or return the replacement length and lifted body. A third item can list additional target IPs in the same segment.

- For writable operands, use `blocks16.writable_disp16` for a trailing direct memory offset, `writable_far` for far transfers and `writable_interrupt` for INT vectors. Supply possible transfer targets separately. For a stack-built INT stub, pass the vector's BP-relative offset to `blocks16.stack_interrupt`.
- For mutable instructions, return `step16.opcode_patch(inst, encodings, invalid="missing")`. Put the original bytes first, including prefixes. All variants must have the same width of one to four bytes. For a single short JMP or Jcc in a two-byte slot, set `short_branches=True` as in [Wo Long Zhuan](../games/wdragon/generate.py). For slots spanning multiple original instructions, use `step16.opcode_variants` and supply taken targets separately.
- At a verified processor probe that reads reserved FLAGS bits, return `step16.pushf386(inst)`. See [SANGO2](../games/sango2/generate.py).
- For a linked 8087 emulator, set `emu87_ints=True` and provide the interrupt roots. The handler reads inline operands at the saved IP and returns past them. Outside guest RAM, reserve scratch space immediately before a compiled RETF and pass its address to `step16.staged_emu87`. On a machine without an x87, use `step16.msem87_probe(data, base, inst)` at a verified MSEM87 FNINIT probe as in [GIN4EX](../games/gin4ex/generate.py).

### Host services

If the program installs a handler for an interrupt the host already implements, define `DOS_INTERRUPT_HOOK` in `game.h` and provide `static bool interrupt_hook(CPU *c, unsigned n)` in `port.h`. Return true after handling the interrupt or false to continue to the built-in service. See the [DRA4 launcher and font handlers](../games/dra4/src/port.h).

To enter a guest vector, call `cpu_interrupt16(c, n, c->ip)`. The helper saves FLAGS, CS and the return IP on the guest stack, clears IF and TF and reads the real-mode vector table. Pass a different return IP only when the host supplies the continuation, as in the BIOS timer chain.

For EMS, include [dos_ems.h](../common/dos_ems.h) in the port and route INT 67h to `dos_ems(c)`. Define `EMS_FRAME` (segment), `EMS_PAGES` (16 KiB pages) and `EMS_HANDLES` (including handle zero) before inclusion if the program needs a specific layout. The adapter writes the physical page list through the guest memory helpers. The pcrecomp runtime manages allocation and mapping.

For XMS programs that allocate buffers together and release them on exit, include [dos_xms.h](../common/dos_xms.h) in the port. Declare `void xms(CPU *);` in `game.h` and handle INT 2Fh functions 4300h and 4310h in `game_interrupt`. At verified indirect 16:16 CALL sites, return `step16.host_far_call(inst, "xms")` from the replacement hook. This advances IP and invokes the service without a guest call frame. The host supports free space queries, allocation, release, move, lock and unlock in an 8 MiB pool. See the [GSE generator](../games/gse/generate.py) and [host](../games/gse/src/port.h).

## Flat DOS/4GW LE

### Loading and discovery

Use `le_parse.LEImage(raw).build(base)` to obtain the image, load base, objects and relocations. Check `le_parse.code_pointers(objects, relocs, image, base)` against callers before adding roots. Call `blocks32.discover(image, base, end, roots)` with the exclusive code end. Supply possible destinations for indirect transfers.

A relocation into a code section can point to inline data. For Watcom C++ tag-3 destructor lists, pass the verified (linear address, pair count) for each list to `le_parse.watcom_destructors(image, base, relocs, end, lists)`. The helper checks both absolute fixups per pair and returns the code targets. The [Magic Dynasty generator](../games/dynasty/generate.py) removes the list addresses from the roots and adds the procedures immediately following them. The [Dragon Sango generator](../games/dtk/generate.py) has lists of different lengths with the same tag.

A CALL can also push the address of inline data for its callee to consume. Pass that verified CALL address in `noreturn_calls` to prevent decoding the data as a continuation. See [Super 2 SP](../games/super2sp/generate.py).

When callback arguments and stored callbacks share one code interval, `le_parse.relocated_callbacks(image, base, relocs, start, end)` combines both searches. It skips targets that are themselves relocated pointer slots, such as vtables. Check the remaining candidates for other inline data.

For runtime callback tables, `le_parse.relocated_stores` yields fixup sites and values stored by immediate MOV instructions. Check the destination code range before accepting these candidates. Use `blocks32.interrupt_stubs` to validate a known 256-entry INT/RET table. See [Super 2](../games/super2/generate.py) for both patterns.

Use `blocks32.watcom_frames(image, base, end)` for unoptimized Watcom code with stack frames. Where the compiler omits the frame pointer, `blocks32.watcom_stack_checks(image, base, end, checker)` finds calls to a verified stack checker preceded by a frame size. Limit each search to code with the matching layout.

For isolated loop tails in a verified compiler code region, set `loop_tails_until` on `blocks32.discover` to the region's exclusive end. It accepts a gap after an unconditional jump only if the entire gap consists of short or near jumps back to known instructions. The [Emperor generator](../games/emperor/generate.py) keeps the region boundary and exceptions in the port.

After discovery, run `blocks32.audit_switch_tables(image, base, end, blocks)` over ranges where gaps should be zero fill or inline tables. It recognizes zero padding and Watcom alignment NOPs and checks that every pointer names a discovered block. Use `skip` for verified non-table gaps and `table_starts` to map a gap with a known prefix to its first pointer. See [Super](../games/super/generate.py) and [Super 2](../games/super2/generate.py).

### Display and audio

Define the maximum `FRAME_WIDTH` and `FRAME_HEIGHT` before including [window32.h](../common/window32.h). Pass the initial game dimensions to `dos_open_window` and use `audio_open` in [sound.h](../common/sound.h) for the shared [desktop settings](build.md#desktop-settings).

For latched VGA mode 12h, set `dos32_config.planar_vga`, define `RECOMP_DOS32_VGA` before including `recomp_types.h` and pass a `vga_byte(insn, mem)` predicate to `Step32`. Identify the byte MOV, MOVSX and MOVZX sites that can reach A0000h. Check REP MOVS, wide stores and other access forms against the [DOS32 runtime guide](https://github.com/soarqin/pcrecomp/blob/dos-recomp/docs/DOS32.md#flat-discovery-and-planar-video).

## ISO and mixed-mode media

During generation, validate the disc hash with `checked_file` and pass the resulting bytes and a relative path to [`common.iso9660.iso_file`](../common/iso9660.py). The port decides which programs to recompile and how to handle EXEC. See the [GIN4EX generator](../games/gin4ex/generate.py) for an example.

For a single ISO 9660 data disc, set `GAME_ARCHIVE` to the image filename and define `DOS_CDROM` in the port's `game.h`. The [shared reader](../common/cdrom.h) exposes the image as a read-only DOS drive D. Drive C keeps the port's local file and save policy. An explicit drive prefix takes precedence over the current DOS drive. DOS opens use independent SDL streams for reads and seeks. The host provides drive selection, the root working directory, free space and MSCDEX drive detection through INT 2Fh functions 1500h and 150Bh.

The host loads the image into memory once. It supports the primary volume with 2048-byte sectors and single, contiguous file extents. Paths may include subdirectories. Lookup ignores ASCII case and the ISO version suffix. Parent traversal and writes to the disc are rejected. The ISO reader supports neither raw tracks nor Joliet. The port handles [disc changes](adding-a-game.md#automatic-disc-changes).

For a mixed-mode disc, set `CD_AUDIO = True` in the game's `__init__.py` so the dependency build fetches the pinned stb_vorbis decoder. Call `add_cd_audio(<id>_core)` after `add_dos_port`. Define both `DOS_CDROM` and `DOS_CD_AUDIO`, and set `GAME_ARCHIVE` to the relative CUE path. See [ED3](../games/ed3/docs/port.md).

The [audio reader](../common/cd_audio.h) supports one quoted filename per track in the sheet's directory, sequential track numbers, optional audio pregaps, postgaps and `INDEX 01 00:00:00` entries. Track 1 is a MODE1/2048 ISO. Later tracks are 44.1 kHz stereo Vorbis. INT 2Fh/1510h handles media, head position, disc and track queries, HSG playback and stop requests. Guest drivers control repetition. Only the current compressed audio track stays in memory during playback.
