# Changelog

All notable changes to [Empire of the Angel II](README.md) are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

- [Build instructions](docs/platforms.md) for Linux, WebAssembly, Android, macOS and iOS.
- Touch controls, browser persistence and app-private mobile save files.

- Native Windows x64 build from the original DOS launcher, executable and overlays.
- VGA graphics, mouse and keyboard input, fullscreen switching, OPL music and digital audio.
- Reading and writing the original DOS save slots.
- Isolated replay tests for story events, victory conditions, skills and the ending.
- Comparisons of the Windows build against original DOS routines for battle outcomes and skill effects.

### Changed

- Share MZ relocation, static translation, the SDL host and replay infrastructure with SWDA.

- Replaced Win32 windowing and waveOut with SDL3 callbacks, logical rendering and audio streams.
- Moved Python version and dependency management to uv. Native dependencies use CPM.cmake and native builds have separate directories per host.

- Moved the port into `games/angel2/` and switched the game and test executable builds to CMake.
- Pinned pcrecomp to a project-local Git checkout and made the original game directory a required argument.
- Included project and dependency license notices in `Angel2.exe --licenses`.
