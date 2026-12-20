# Changelog

Changes to the [Super 2 SP desktop port](README.md) follow [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Fixed

- Reset the playback position when replacing a WAV effect so a shorter sample cannot inherit an offset beyond its end.

- Report a rejected disc image before the retry dialogue. Verify automatic loading in both directions with no input after slot selection.

### Added

- Follow stages 2 and 72 through 105,000 retraces.
- Continue the stage 9 and 128 autosaves through 58,200 retraces.
- Static recompilation of the Traditional Chinese DOS/4GW CD edition, version 1.3.
- SDL3 display and input, VBE video, writable local saves, digital sound effects, XMIDI and automatic CD selection.
- Menu-driven regression tests for both protagonists, combat, town services, local versus mode, saving, restarting and credits.
- Per-block comparisons with the relocated DOS program and separate gameplay coverage reports.
