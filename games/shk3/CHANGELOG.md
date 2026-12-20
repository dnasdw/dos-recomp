# Changelog

## [20261220]

### Fixed

- Honor DMA channel masking while the sound driver sets up its looping sample buffer.

- Switch discs without the insert-disc message or Space confirmation. Check the mounted disc during the story and verify menu loads in both directions.

### Added

- Continue slot three through the next level during a long patrol.
- Initial SHK3 static port with two-disc support, normal gameplay replays
  and compiled-block comparisons against the DOS executable.
- Menu-loaded checkpoints for both Wudang endings, travel between regions,
  combat reinforcements, status effects, socket levels and shop transactions.

### Changed

- Use pcrecomp's Watcom stack-check scanner for procedure discovery.
- Validate the current map's save record even when an overwrite leaves
  trailing data from a larger map.
