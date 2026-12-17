# Changelog

## [Unreleased]

### Added

- Static translation of the Chinese DOS CD launcher, title animation, resident drivers, menu, opening and game programs.
- Mixed-mode CUE playback with an ISO 9660 data track and 66 Ogg Vorbis audio tracks.
- Desktop keyboard controls, Sound Blaster effects and DOS-compatible saves.
- Isolated replays and DOS comparisons for the disc table and save records.
- Ten numbered checkpoints covering six sampled scenes, field and combat controls, the final battle and the homecoming through the end credits.
- Static translation of chapter-specific map and battle routines and the field and battle menu returns.
- DOS comparisons for 60 machine-code cases covering unusual arithmetic, segment overrides, interrupt returns, string instructions and map and battle routines.
- A second set of ten saves for an auxiliary event, blackjack, shop purchases, ruins, the castle, formation changes, levelling, spellcasting and encounters.
- Four more Continue replays for mixed spells, low vitality, support effects and a retreat after an enemy encounters a route cycle.
- DOS comparisons for all 11,128 compiled basic blocks. Verification records the paths and fails if any block lacks a matching execution.

### Fixed

- Stop title code discovery at the DOS exit wrappers to keep startup data out of the generated dispatcher.
- Compile the auxiliary callback at 296D:001Ah so entering chapter 8 map 8002h no longer stops with an unmapped address.
- Compile the publisher title's error output callback so a missing or empty `TANDON.TTN` in a packaged copy still leads to the menu.
- Discard battle routes that exceed 127 steps before they overwrite adjacent memory. Battle 2087h on map 2011h could corrupt a return address and stop the game.
