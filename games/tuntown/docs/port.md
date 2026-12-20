# TunTown port notes

## Running the game

Use a writable copy as described in the [README](../README.md). Resources are relative to `TunTownPort.exe`. F11 or Alt+Enter toggles fullscreen. Use `--scale 2` to request a 640 by 400 window. Use the mouse or arrow keys to select, Enter to confirm, and right-click or Ctrl to cancel. Open the book at the top of the game menu for system functions.

Each save uses both `SAVE/SM?.SAV` and `SAVE/MA?.SAV`. Keep matching pairs together. Slot 10 uses the letter A. The host permits guest writes to these save names and `SETUP.SAV`. Verification uses separate writable settings and saves for each case. It can hard-link read-only resources from a private staging copy.

## Translation and desktop services

`PLAY.BAT` launches `TUNTOWN.EXE`. The DOS/4GW LE image loads at `00400000` with entry `004068A8` and stack `00461610`. [Generation](../generate.py) lifts 58,365 instructions in 14,403 blocks to C. Indirect branches select compiled destinations. An unknown address stops with the caller and stack pointer. The keyboard IRQ, Miles timer and mouse entry points are `0041AC7C`, `0041C544` and `0041C804`.

The game opens the other EXE containers as resources. For example, the readers at `004043F6` and `004044A8` locate DOMO records in MAPA and MAPZ. Keep those files alongside the other MAP and CHNA containers, ORC, the DSK files and the resource directories. The DOS extender, standalone sound setup utility and Windows screen companion are outside the game port.

SDL3 displays the 320 by 200 VGA image. The host services the game's Miles calls from its own wrappers, including the timer, PCM WAV playback and XMIDI sequences. Keep `DRIVERS/DIG.INI` and `DRIVERS/MDI.INI` for the startup checks. Hardware driver installation, timing, instrument timbres and volume transitions are approximations. The audio tests measure digital and MIDI activity, silence and menu changes, without asserting waveform identity.

## Coverage

### Longer Windows x64 replays

The same slot-two inventory edits supply fire, pollen or an ice ball. Changing target direction and alternating confirmation and menu keys after the throw extends each battle through 54,200 retraces. Four frames per item check the choices after the attack. Further results depend on the remaining party and targets.

The 72 normal replays reached **6,537 of 14,403 eligible blocks (45.39%)**, up 15 from 6,522. There were no special entries. The DOS comparisons covered all 14,403 eligible blocks. The union was 100%. No blocks were excluded.

Save-based verification is **Complete**. Both builds passed the [long replay survey](../../../docs/build.md#long-replay-survey) checks.

### Windows x64 follow-up

The two additional runs load slot 2 with one attack item, make the throw and continue keyboard commands through 17,568 retraces. Both compare the next command and inventory frames. Longer trials through 37,568 retraces and the other three attack items mostly repeated those paths. The two retained runs add 14 blocks.

The 69 normal replays reached **6,522 of 14,403 eligible blocks (45.28%)**. There were no special entries. The suite compared all 14,403 eligible blocks using individual x86 reference fixtures. The union was 100%. No blocks were excluded.

Save-based verification is **Complete** for this revision. The [verification runs](../../../docs/build.md#startup-and-save-survey) used fresh copies with and without counters.

### Previous results

Windows x64, original TUNTOWN.EXE SHA-256
`8c26896362681b1184f24948436d3ad78fb076de91ff3c6b4dfd5b5baa59d1ba`.

| Batch | Gameplay | Eligible | Gameplay % | Special | Compared | Union |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Startup and title | 1,263 | 14,403 | 8.77% | 0 | 0 | 1,263 |
| Four menu loads, encounter, pause, save and cold reload | 4,190 | 14,403 | 29.09% | 0 | 14,403 | 14,403 |
| 36 replays including prologue, settings, paired saves and battle victory | 6,005 | 14,403 | 41.69% | 0 | 14,403 | 14,403 |
| 52 replays including slot 10, forest, bridge, village and combat controls | 6,310 | 14,403 | 43.81% | 0 | 14,403 | 14,403 |
| 67 replays including item effects, research thresholds, map dragging and volume controls | 6,508 | 14,403 | 45.19% | 0 | 14,403 | 14,403 |

No exclusions. DOS comparisons exercise individual blocks with independent
x86 initial states. They do not add any gameplay hits.

Run the full suite from the repository root with `uv run --locked build.py tuntown --game "<original directory>" --verify --coverage`. Drop `--coverage` for the regular build. The smoke test starts with no saves. The [campaign](../tests/campaign.py) uses the original Traditional Chinese settings (`12712700001000240` followed by CR LF and DOS EOF) and four matching save pairs. The table gives the first 16 hex digits of each SHA-256.

| Slot | Location | SM | MA |
| --- | --- | --- | --- |
| 1 | Cellar | `49e2d324f20df551` | `7fb74e700bfd061c` |
| 2 | Forest approach | `cf36b95eabec32fe` | `bd6c5a90fd1c3d52` |
| 3 | Pumpkin museum | `1ff38991226989dc` | `68487591ef309a8a` |
| 4 | Waldo's home | `15036127f55ad52d` | `522973758f2d17f4` |

All gameplay replays start at the original entry and use keyboard and mouse events in 70 Hz retraces. The prologue runs for 26,000 retraces through the opening and into the street. From the museum, repeated movement across room boundaries reaches the village, a conversation and a forest encounter. The bridge and cat encounter use different walking distances from slot 2. Other checks cover the movie setting, mouse callback, silent startup, mixer controls, map panning, discarding or keeping an item, combat commands, and both an overwrite and a new slot followed by separate cold starts.

[Save preparation](../tests/verify.py) checks old field values in copies of SM2. The game writes 80,429 bytes at `0044A39C` and 323,828 bytes of map state in MA for this revision. There is no checksum to replace. The paired cases change one little-endian field at a time.

| SM offset | Test | Visible result |
| --- | --- | --- |
| `760D` | 24 vs 25 HP | Healing with one HP missing vs full health |
| `A80D` | Level 24 vs 25 | Level warning vs confirmation when combining chili and cloth |
| `12302` | 99 vs 100 money | Insufficient funds vs a successful umbrella purchase with no money left |
| `139F5` | Research tier 2 with 18 vs 19 points | Adding one point leaves progress below 20 or unlocks the next tier |

A separate victory fixture changes the two active characters' attack and defence fields copied by `0041F3BA`. The replay still has to load, enter combat, select actions, win and pass the level-up and dialogue screens. No test substitutes game scripts or sets live CPU state to increase gameplay coverage.

For the attack item tests the copied SM2 inventory receives one row in both the ID array at `12339` and the quantity array at `127D1`. The item IDs come from slots 3 and 4. With otherwise identical inputs the empty category stays open. Pollen, a fire bomb, an ice ball, a battery and an extinguisher can be selected and aimed at the enemy. The captures include the item name, targeting and effects.

The [frame manifest](../tests/frames.txt) stores a SHA-256 digest of each ordered series of BMP captures. The suite also checks exit ticks, sound activity, silence and the sizes and contents of both newly written files. The in-game DOS exit returns status 9 at tick 2310. Scripted quits return zero.

The [comparison suite](../tests/paths.py) checks generated dispatch indices against the entire block map and runs the relocated x86 code with Unicorn. It compares the next instruction pointer, integer registers, defined flags, written ranges and a record of interrupt and port events. Fixtures provide valid pointers, counters, selectors and interrupt frames. Only a fault in the reference can select another fixture. A mismatch fails immediately. The report includes `probes.tsv` with each address, fixture, instruction count and successor. These single-block comparisons do not test every possible input, x87 state or hardware response.

## Remaining gameplay gaps

Save-based verification is **Complete** for the tested revision on Windows x64. The 67 launches include 253 captured frames and about 72 minutes of aggregate virtual game time. All captures matched between the coverage build and a fresh regular build. The combined inventory counts each block once. The 7,895 blocks below have comparison evidence only.

| TunTown linear address range | Area | Gameplay | Remaining |
| --- | --- | ---: | ---: |
| `00400000–004015FF` | Codec, sound and file wrappers | 164 | 288 |
| `00401600–004068A7` | Engine, initialization and opening | 823 | 413 |
| `004068A8–0040C67F` | Watcom startup, Miles and file library | 43 | 1,416 |
| `0040C680–00412B08` | Map and script processing | 1,263 | 648 |
| `00412B09–0041AC7B` | Party, inventory, system menus and saves | 1,542 | 510 |
| `0041AC7C–0041F013` | Input, timers, rendering and resource access | 989 | 482 |
| `0041F014–00425C80` | Combat and effects | 1,456 | 435 |
| `00425C81–00432C8C` | Linked library code and interrupt stubs | 228 | 3,703 |

The last save pass targeted actions with identifiable callers. Delete at `0041300E` tests the discard prompt and the item restriction. Dragging the map exercises the clipping at `00419540`. The two mixer rows use `00419F82` and `0041A01A`. Pollen and fire reach the effect call at `0042250F` into `0042584F`. The empty category and other item types leave that path untouched.

- The two library ranges account for 5,119 gaps. These include the 256 interrupt stubs starting at `004318DE`, low-level driver code serviced by the host and alternate file routines. A different save cannot select a hardware driver. The file wrappers at `00400C67` and `0040C039` are distinct from the resource reader at `0041ECD5` used in the replays.
- The diagnostics at `00405F54`, setup routine at `004060DE` and path search at `004184BD` have no identified ordinary entry. The alternate save/load prompts at `00418BAA` and `00418BFF` sit behind the development flag at `0041259F`. The error path to `00411516` requires a failed address check at `00402CCF`. These are retained in the inventory.
- Remaining script operations, including the sequence at `00424848`, need specific event streams, combat effects or transient actor states. The prepared saves support normal scene transitions, party and item changes. They do not capture an in-flight interpreter or interrupt. No reliable menu-loaded trigger was identified for the remaining groups without altering event data, forcing internal state or finding a different story checkpoint.

The suite does not establish a full story playthrough, all later bosses and endings, exact DOS audio hardware behavior, physical input-device behavior, other game revisions or other operating systems. Revisit gameplay coverage if later saves or a port change expose new paths.

## Generator review

The [generator](../generate.py) uses pcrecomp's LE relocation and pointer scans, interrupt-stub validation, flat control-flow discovery and Step32 lifting. It delegates gap checking and switch target validation to `blocks32.audit_switch_tables`. The first codec table has an eleven-byte prefix. The third starts at an unaligned address. The existing table hooks handle both. Corrupting one target in each table in a scratch image failed validation at `00400020`, `004000B4` and `004004A1` respectively.

Only the revision's handler addresses, data exceptions, detached entries and DOMO padding rules are selected locally. Resource packaging, desktop audio and input, replay fixtures and the paged dispatch layout belong to DOS Ports. Reusing the pinned toolchain left all 18 generated files byte-identical, including the tested block map. No new pcrecomp capability or revision change was needed.
