# DOS Ports changelog

This log covers the build system, project architecture and shared code in `common/`.
The [game table](README.md#description) links to each port's own changelog.

## [0.1.0] - 2026-12-20

### Build and packaging

- Added a desktop builder ZIP for all ports. The Windows and macOS launchers open a build window with Chinese game titles, a folder picker, target selection and a live build log.
- Pinned Python, CMake, Ninja and Zig for portable builds. The launcher downloads tools and dependencies into `.work/` and keeps separate output directories for each host, target and build type.
- Added cross-compilation for Windows, Linux and macOS. Desktop builds stage the runtime libraries and default settings alongside the executable.
- Made verification targets opt-in. The full source tree provides smoke tests, verification and coverage reporting.

### Architecture

- Split game-specific extraction and runtime hooks from shared translation, CMake targets, SDL services and replay tools.
- Unified generation and compilation around a single pinned pcrecomp checkout. The bootstrap updates clean checkouts while protecting local changes and unpublished commits.
- Added shared code generation for segmented DOS images and a paged dispatcher for 32-bit DOS/4GW programs.

### Shared runtime

- Added BIOS keyboard and mouse services, timers, EMS and XMS support, and shared handling for resident drivers.
- Added read-only ISO 9660 access, mixed-mode CUE discs with Ogg Vorbis audio and automatic disc switching.
- Added desktop settings for fullscreen, scaling, 4:3 display, GLSL shaders and volume in `dosports.ini`. Preserved DOS cursor positions across SDL mouse events and viewport changes.
- Added Sound Blaster PCM and ADPCM playback, OPL3 synthesis and a separate built-in General MIDI instrument bank. Corrected DMA masking and buffer limits during playback.

### Verification

- Added isolated replays and comparisons against original DOS execution. Coverage reports separate normal gameplay from the combined results of replays, special entry points and DOS path comparisons.
