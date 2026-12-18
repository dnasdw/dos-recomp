# Changelog

Changes to [Dance of the Maple Leaves](README.md) follow [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

- Native desktop target for the DOS launcher, opening board, RPG and battle programs.
- VGA 320 × 200 output, keyboard controls, OPL music, digital audio and DOS saves.
- Isolated replays with an in-game seed save, paired script and encounter branches, post-battle continuation, save/reload and exit checks.
- A [DOS comparison suite](docs/testing.md) for the opening board and 55 inputs to selected launcher, RPG and battle routines.
- Three main-story checkpoints and a continuous replay of the final confrontation, battle, ending, credits and coda with 30 additional frame checks.
- 38 map and encounter replays with 179 frame checks, including paired survival thresholds and both same-map and cross-map reloads after defeat.
- 187 more normal replays and five special checkpoint preparations for [field and battle coverage](docs/testing.md#extended-coverage). The tests cover chapter events, merchant and storage limits, equipment, refinement, spell costs, monster capture, menu navigation and incomplete saves.

### Fixed

- Loading an empty or incomplete slot from the field book now cancels before the game can overwrite its working files with stale data. A complete slot still loads through the original DOS routine.
