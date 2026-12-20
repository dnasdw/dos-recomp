# Changelog

## [Unreleased]

### Added

- Translate LOGO.EXE and play the publisher's animation and voice track before FONT.COM.
- Native desktop build of the Traditional Chinese DOS game, including the resident font driver, opening and ending.
- Keyboard and mouse controls, FM sound, 640 × 480 planar VGA and four DOS save slots.
- Replays for the prologue, travel, saving, reloading and exit, plus comparisons with the DOS overlay decoder and save header routines.
- Playable story and combat checkpoints with paired controls, DOS event and melee comparisons, and a replay from the final conversation through the ending credits.
- Static EXEPACK loading with a byte-for-byte check against the DOS stub, plus shared pcrecomp support for segmented callback tables and XMS calls.
- A [menu replay](docs/port.md#verification) checks that empty inventory cells and cancelling formation changes leave the party intact when saving to another slot.
- [Field and trading replays](docs/port.md#extended-coverage) cover paired story flags, party scrolling, summoning, buying and selling, timed encounters and travel across the world map. The tests compare damage, healing and transactions with the DOS routines.

### Fixed

- The DOS event check now stops at the next map. Leaving a room without an entry script no longer makes that room inherit the next map's script in the comparison.
