# Playing and testing KOUKAI2

## Supported release

Use the Traditional Chinese DOS edition with the five programs listed in [the generator](../generate.py). Their SHA-256 hashes select the supported revision. The port reads resources from the executable directory, including both PAT font files, D2.MML and the original DAT, PUT, LZW, MES and TBL files.

The game creates `KOUKAI2.DAT` if it is missing. All ten save slots share that file. Keep a backup before playing in a directory containing DOS saves. The default build and both test modes leave the supplied directory untouched.

## Controls

- Allow a few seconds for the logo to appear. Press Escape to skip the opening. On this revision, Enter with the input field empty advances past the password prompt.
- Select with the arrow keys or mouse. Enter or left click confirms. Escape or right click cancels in menus.
- Choose the first captain and click 結束 in the name editor to keep his name. Walk north from the starting position in Lisbon to enter the harbour office.
- The bottom button on the right opens the navigation menu. Choose 功能 and then 儲存檔案 to save. Choose 繼續航海進度 at startup to reload.
- F11 or Alt+Enter toggles fullscreen.

## Translation

The COM images include space for their program segment prefixes at 0200h and 0300h. The three MZ images reuse the arena at 0500h. The launcher handles INT 65h and the resident driver handles INT 66h and IRQ0. The driver periodically chains to the BIOS timer, which calls the game's INT 1Ch palette handler. The host maintains the BIOS keyboard ring because MAIN reads its head and tail directly.

The generator follows relocated far pointers in the data groups and decodes the bounds of inline switch tables. It translates the C library's stack-built interrupt calls into host interrupts. The glyph renderer changes a logical instruction for each VGA plane at run time. The generated code selects the original OR or AND operation from the writable word.

## Verification

`--test` runs through the opening, keyboard prompt, main menu and mouse-driven exit. It checks FM output and restoration of the timer vector. `--verify` also compares 25 combinations of random seeds and bounds against MAIN at offset 4DC4h under Unicorn. It starts with no save file, creates a voyage, saves slot one, restarts and enters the harbour office. These startup and harbour checks cover 12 frames.

### Scene samples

`--verify` creates six fresh campaigns, takes the first slot from each and constructs three playable save files. The final log line gives the new `.work/koukai2/scenes-*/` directory. Each of its A, B and C subdirectories contains its own executable, assets and ten-slot `KOUKAI2.DAT`. To try a sample, run the executable there and select 繼續航海進度. Count the slots from the top. Press Up once in town. The fleets in A1 and C7 move as soon as the sea map is active. Open 命令 and select 戰鬥 promptly. A1 slows the other fleet to make manual selection easier.

| Slot | A | B | C |
| --- | --- | --- | --- |
| 1 | Fleet encounter and movement | João · Lisbon 5.3 | Tavern |
| 2 | Sail east through midnight | Catalina · Seville 7.1 | Inn |
| 3 | Land, search and rest | Otto · London 5.2 | Palace guard |
| 4 | Depart and return to Lisbon | Ernst · Amsterdam 2.0 | Guild |
| 5 | João · Lisbon 2.1 | Pietro · Aden 2.1 | Residence |
| 6 | Catalina · Seville 0.0 | Ali · Istanbul 5.0 | Item shop |
| 7 | Otto · London 2.1 | Market | Fleet encounter and return fire |
| 8 | Ernst · Amsterdam 1.0 | Shipyard | Landing refused offshore |
| 9 | Pietro · Cartagena 1.0 | Bank | Bank closed at 22:00 |
| 10 | Ali · Istanbul 0.1 | Church | No fleet in range |

The numbers after each port are zero-based chapter and step indices in the captain's SNR file. The sample used seed 15220517 to draw one entry from each half of each captain's chapter list, considering substantial facility scripts for the starting port or any port. The fixtures keep those draws fixed and set additional conditions such as cash, location and nearby traffic. They exercise individual events and do not establish that the rest of each campaign can reach them.

The [scene suite](../tests/scenes.py) compares 106 frames against [reviewed native hashes](../tests/scenes.sha256). It also plays the B2 dialogue on a separate copy, saves through the menu, checks that 7.1 became 7.2 in the file and reloads that save. The playable packs stay unchanged. Scenario subdirectories contain the input events, trace and 640 × 480 BGRX frames.

Separate Windows checks included a copy of a pre-existing Lisbon save. DOSBox-X comparisons covered the town and status panels, Lisbon and Aden dialogue, overnight sailing, the battle menu and the movement grid. The BIOS font, animation phase and fleet positions can produce pixel differences.

Five additional replays inspect ship details and issue a stop order in
battle A1, use the deposit keypad in B9, check the market quote in B7
and continue the inn dialogue in C2. Each starts with the same ten-slot
file as its original scene and leaves that file unchanged.

Two private copies of B8 test the Lisbon shipyard. Only the cash balance
changes. At 959 coins the shipwright refuses the sale. At 960 the balance
drops to zero and the naming screen opens. The replay selects Latin letters
and stops before naming the ship. Both checks leave the disk slots intact.

Nine more routes reuse the Lisbon saves. They follow the voyage past
departure, try four tavern commands, seek a navigator at the inn, request
guild information and inspect the shop and loan prompts. Each route checks
two frames and the unchanged ten-slot file.

Fourteen routes compare sea commands in A1 while the other fleet is still
nearby. They check the chart, ship and officer details, assets, crew and
cargo allocation, formation limits, rations, negotiation, settings and
sailing. The ration check follows the water slider from 100% to 89%.
These checks stop before saving or completing a long voyage.

### Voyage checks

The [voyage suite](../tests/voyages.py) adds 60 normal starts and checks
[151 native frame hashes](../tests/voyages.sha256). Each group uses its
own copy of the resources. Its case directories contain the trace, input
events, frames and any newly written save. Each save check also compares
slots two through ten with the original file.

- Let OPEN finish without input, then test two different points where
  Enter cuts the sequence short.
- Buy one unit of dairy products in Lisbon, save, restart and buy again.
  Each purchase costs 36 coins. Check both tavern games, including
  blackjack wagers of 9, 10, 500 and 501 against the displayed 10–500 range.
- Name the 960-coin ship, assign five sailors and save the order. Check
  the name, zero balance and 25 days remaining. Change only the countdown
  at 6AA3h to test one day left and delivery day. Decline the offer, then
  reload and accept it. Check the new hull, cleared order and proceeds.
- Repeat formation and captain selection with a second ship, sail on
  three headings and follow a broadside and a retreat. After losses from
  hull damage and crew depletion, load the slot again and check the map.
- Meet fleet 15 in Catalina's stage 7.6. Save at sea and verify that MAIN
  wrote 7.7 at 0CD4h and the opposing fleet at 0CE0h. Restart from that
  file before changing the positions of Catalina and fleet 61 for further
  encounters. A separate encounter with fleet 1 also checks the saved ID.

## Ending coverage

The port and facility numbers below index the original scenario records
and the entrance coordinates in `ZA_DAT.DAT`. Load slot one, step north
and advance the dialogue. MAIN writes the result to the slot and exits
with 4C01h. The launcher runs END, which reads `END_PUT.DAT`, displays
the credits and returns to DOS. Each captain has a distinct frame at
159 seconds. The suite also retains 18 intermediate visits selected
from 128 chapter and facility trials.

| Captain | Port | Facility | Chapter and stage |
| --- | ---: | ---: | --- |
| João | 0 | 7 | 5.7 |
| Otto | 29 | 5 | 5.4 |
| Ernst | 97 | 7 | 4.4 |
| Pietro | 0 | 7 | 3.3 |
| Ali | 2 | 1 | 5.3 |

Catalina's final SNR2 events depend on a sea encounter. The tested
fleet positions, opponents, crew counts and hull conditions reached
dialogue, retreats and defeats. They did not produce the required victory.
Only her ending still uses a special entry in `--verify --coverage`.
It supplies the resident INT 65h record, checks the frame at 141 seconds
and verifies the return through the launcher.

## Coverage

### Longer Windows x64 replays

The voyage starts at sea through slot one. After setting course east the replay advances reports with Enter every four seconds. It checks the crew and map frames between 154 and 615 seconds. The south and southwest trials repeated paths covered to the east. Other fleet encounters require different positions and captains.

The 132 normal replays reached **15,293 of 26,667 eligible blocks (57.35%)**, up 40 from 15,253. 1 special entry reached 2,621 blocks. The DOS comparisons covered all 26,667 eligible blocks. The union was 100%. Exclusions remained at 20.

Save-based verification is **Complete**. Both builds passed the [long replay survey](../../../docs/build.md#long-replay-survey) checks.

### Earlier results

Save-based verification is complete for the Windows x64 build of the
[Traditional Chinese release](#supported-release). The 132 gameplay
replays reach **15,253 of 26,667 eligible blocks (57.20%)**. The 60 new
replays retain all 10,150 earlier hits and add 5,103 distinct blocks.
The regular build passed the same gameplay checks. The seven saves
written by the new cases matched the coverage build byte for byte.

| Module | Gameplay | Eligible | Remaining |
| --- | ---: | ---: | ---: |
| Launcher | 42 | 43 | 1 |
| FM driver | 444 | 633 | 189 |
| OPEN | 2,057 | 2,792 | 735 |
| MAIN | 10,997 | 20,910 | 9,913 |
| END | 1,713 | 2,289 | 576 |

The one special entry visits 2,621 blocks. Only 14 are additional hits,
one in OPEN at 0500:385B and 13 in END. The 12,519 DOS comparison paths
cover the entire eligible inventory in 108,251 visits. Counting each block
once gives **26,667 of 26,667 (100%)** across all tests. The
[coverage report](../../../docs/build.md#guest-block-coverage) still
excludes only the 20 launcher blocks for EXEC failures and DOS critical
errors that this host cannot deliver.

### Limits

The largest remaining gaps in MAIN are at CS 24D9h (3,591), 14EAh
(3,344), 3309h (1,626) and 0500h (1,352). The survey varied story stages,
facility choices, funds, orders, ship counts, positions, hulls and crews.
It also tested longer input sequences after loading. A town or sea save
cannot resume partway through a negotiation, a hand of cards, tactical
movement or an ending. Later choices depend on earlier decisions, fleet
movement and campaign history. The suite checks reproducible outcomes
from prepared positions. It does not establish full campaigns, every
trade or battle outcome, or Catalina's final victory.

Opening and credit sequences, driver timing and file errors also lie
outside the state represented by a save. The remaining 11,414 gameplay
gaps stay in the denominator. This pass did not test other platforms.
