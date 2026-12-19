# SHK3 on Windows x64

## Coverage

The startup baseline covered 4,278 of 18,665 blocks (22.92%) in six normal replays.
The first replay started a new game. Five more loaded slots 0–4 through the title
menu, including the second-disc request and Space acknowledgement for slots 1–4.
No special entries or exclusions.

The first expansion reached 7,439 blocks (39.86%) in 40 replays. It added a
cold restart after saving, inn and medicine transactions, menu navigation,
the level and skill thresholds, three successive encounters and defeat.
The separate x86 comparisons matched all 18,665 blocks.

The Windows x64 checkpoint used the Simplified Chinese two-disc release
identified by the executable and ISO hashes in generate.py. The 97 normal
replays reached 8,724 of 18,665 blocks (46.74%). They included three long
walks, forging and selling swords, party and inventory variations, and the
school assembly followed by a save, cold restart and herb-drying scene.
The assembly caught a stale interrupt return marker in a popped stack slot.
The host now leaves the interrupted guest PC there after the handler returns.

Separate x86 comparisons reached 18,665 blocks, including a second check
of the 137 modified sound calls. The union was 18,665 of 18,665 (100%),
with no special replays or exclusions. Gameplay still misses 9,941 blocks.
Later story events, endings, uncommon combat paths and other platforms
remain unverified. Save-based verification is in progress.

The checkpoint used local pcrecomp commit 5e22731587aebaee14196644280aacc1d234706c
for AAD support. The dependency pin has not been updated. The other port
verification and toolchain publication are pending.
