# Changelog

All notable changes to [Empire of the Angel II](README.md) are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

- Issue ten rest commands in the saves after stages 26 and 32.
- Continue resting across ten enemy phases in the saves after stages 26 and 32.
- [Build instructions](docs/platforms.md) for Linux, WebAssembly, Android, macOS and iOS.
- Touch controls, browser persistence and app-private mobile save files.

- Native Windows x64 build from the original DOS launcher, executable and overlays.
- VGA graphics, mouse and keyboard input, fullscreen switching, OPL music and digital audio.
- Reading and writing the original DOS save slots.
- Isolated replay tests for story events, victory conditions, skills and the ending.
- Comparisons of the Windows build against original DOS routines for battle outcomes and skill effects.
- Save replays for resting, movement, enemy turns, battle options, healing, poison, attack bonuses and three map objectives.
- Group lightning, healing, ice and terrain replays, with DOS comparisons for damage and healing across multiple units.
- Victory saves for 35 stages, with a fresh launch to check the next battle and a second reload for the enemy turn.
- Keyboard orders, deployment, reinforcements, status expiry, skill rank boundaries and all four promotion choices after Prayer.
- Archery and cancellation replays, ice resistance and DOS damage comparisons for four lightning ranks against eleven targets.
- Enemy turns against classes 17, 18 and 19 to check the alternate attack on class 18.

### Fixed

- The battle cursor now stays where the game moves it. Queued mouse motion and clicks no longer pull it back to the previous pointer position.
- Fixed a burst of noise when control returns to the player after an enemy turn. The Sound Blaster mixer now stops reading the sound buffer when the game masks DMA channel 1.
- Rest now returns control after the menu sound finishes. The Sound Blaster driver receives the completion interrupt for 4-bit ADPCM samples.
- The enemy attack on stage 26 now runs on both routes through stages 24 and 25. The battle generator follows the action offset passed in AX.

### Changed

- Share MZ relocation, static translation, the SDL host and replay infrastructure with SWDA.

- Replaced Win32 windowing and waveOut with SDL3 callbacks, logical rendering and audio streams.
- Moved Python version and dependency management to uv. Native dependencies use CPM.cmake and native builds have separate directories per host.

- Moved the port into `games/angel2/` and switched the game and test executable builds to CMake.
- Pinned pcrecomp to a project-local Git checkout and made the original game directory a required argument.
- Included project and dependency license notices in `Angel2.exe --licenses`.
