# Changelog

## [20261219]

### Added

- Statically recompiled the Traditional Chinese game's launcher, resident services, game programs and bundled Sound Blaster driver for Windows x64.
- Added isolated campaign, tactical, town, save and cold-restart replays with eight endings and both interludes.
- Added comparisons between compiled paths and the original DOS instructions in all 26 images.

### Fixed

- Preserved the selected VGA planes on direct DOS reads into video memory.
- Honoured the timer mask during Sound Blaster driver initialization and music changes.
- Returned XMS error A4h for glyph offsets outside the font allocation, including the mixed-encoding title of commission GS102.
