# Changelog

All notable changes to the [Richman 3 port](README.md) are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

- Continue three even matches for 2,000 seconds per board.
- Translate SS.EXE, restore the Softstar splash and follow BASIC RUN into the game.
- Static translation of the Traditional Chinese DOS game, QuickBASIC runtime and linked graphics and sound drivers.
- Desktop mouse controls, 640 × 400 planar graphics, FM music, Sound Blaster playback and six save slots.
- Replay tests for land purchases, saving, loading, computer control and local multiplayer setup, plus comparisons with the DOS long integer routine.
- Save-based checks for repayments, stock sales, credit statements, equipment, card targets and board events. Computer-controlled games reach victories on all three maps.
- DOS calendar comparisons for month boundaries, leap day and the year change.

### Fixed

- Include the keyboard interrupt handler at `33D4:006E` so pressing keys such as Alt+Tab during play no longer stops the game.
