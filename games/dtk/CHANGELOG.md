# Changelog

## [20261220]

### Added

- Continue three different city defenses through the subsequent monthly orders.
- Fix the stale record pointer that corrupted palace backgrounds and crashed city defense. Replay the November invasion from the original city save.
- Windows x64 static recompilation of the traditional Chinese opening, campaign and ending.
- Native playback of the studio logo, SVGA display, mouse and keyboard controls, XMIDI music and sampled effects.
- Replay tests for new games, saving, loading, travel, battle, treasure searches and the ending. Compare individual compiled blocks with the original x86 instructions in coverage builds.
- Exercise turn processing, territory, diplomacy, personnel, military orders, exploration, bridge costs and both sides of the unification check through the original menus. The ending now runs through the campaign return path.

### Changed

- Share LE callback discovery and Watcom destructor validation with pcrecomp. Keep image-specific roots, table locations and lengths in the generator.

### Fixed

- Apply the campaign sound effects setting to the Miles wrapper after a fresh start or load. The DOS constructor leaves that field unset until the player changes the setting.
