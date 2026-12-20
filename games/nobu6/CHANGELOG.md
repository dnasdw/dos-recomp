# Changelog

## [20261220]

### Added

- Follow both replies to the 1543 winter prompt and continue a 1553 campaign.
- Static recompilation of the Traditional Chinese DOS 1.0 release, including its launcher, FM and graphics drivers, opening, campaign and ending.
- Desktop mouse input, keyboard controls, FM playback and original-format saves.
- Deterministic replays and DOS comparisons for the overlay resolver and translated blocks.
- Save-based tests for all three scenarios, command thresholds, year changes, field orders, prisoner disposition and unification through the original ending.

### Changed

- Use pcrecomp's numbered MZ overlay loader and guarded switch discovery for MAIN. The generator no longer rewrites the overlay index table or supplies nine manual switch counts.
