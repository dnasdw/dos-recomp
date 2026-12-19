# Changelog

## [Unreleased]

### Fixed

- Play effects at the selected sample rate and stop reading at the end of the DMA buffer. The title sound previously continued into unrelated memory.

### Added

- A [desktop port of 七英雄物語 II](README.md) with static translation of the DOS program, its packed resident code and the SB220 driver.
- Mouse menus, planar VGA, OPL music, digital effects and eight DOS save slots.
- [Verification](docs/port.md#coverage) covering all 43 battle maps, combat and mission events, the credits, post-game menus and DOS block comparisons.
