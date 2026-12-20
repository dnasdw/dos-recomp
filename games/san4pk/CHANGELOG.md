# Changelog

## [Unreleased]

### Added

- Extend both winter campaigns through the following year.
- Static translation of the SAN486 launcher, FM and graphics drivers, opening, main game with ten overlays and ending.
- Planar VBE mode 102h and support for the resident graphics driver's mouse interrupt chain.
- DOS reference checks and desktop replays for starting a campaign, saving, loading, advancing a turn, quitting and duelling.
- Seeded save replays for historical events, strategic commands, field battles and both unification outcomes. Seven city tables check the victory condition against DOS MAIN.
- Paired December and January save checks for Pingyuan orders, plus officer registration, scenario restarts, seasonal events and siege replays.

### Fixed

- Prevent an overflowing byte division in GRP600C when drawing patterned rectangles near the bottom of the screen.
