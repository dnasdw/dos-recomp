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

Separate Windows checks included an unattended opening and a copy of a pre-existing Lisbon save. DOSBox-X comparisons covered the town and status panels, Lisbon and Aden dialogue, overnight sailing, the battle menu and the movement grid. The BIOS font, animation phase and fleet positions can produce pixel differences. Full campaigns, natural progression into the endings, long voyages and complete battles remain unverified.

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

The sea commands add 950 gameplay blocks, 609 in MAIN at CS 14EAh.
The current formation check stops at the single-ship warning. A fleet
with a second ship can exercise the formation command further.

## Ending coverage

With `--verify --coverage`, the launcher takes the successful MAIN exit
path for all six captains. The fixture supplies the name field and three
result words in the resident INT 65h data. END reads the record. Each run
checks a distinct frame at 141 seconds and the return through the launcher
to DOS.

The 72 Windows x64 gameplay replays reach 10,150 of 26,667 eligible blocks (38.06%).
The six special entries add 1,909 blocks, including 1,720 in END. With
12,519 DOS comparison paths, total coverage is 26,667 of 26,667 (100%).
These include MAIN's relocated callbacks and the error handlers' return
paths after closing files. The [coverage report](../../../docs/build.md#guest-block-coverage)
excludes 20 launcher blocks for EXEC failures and DOS critical errors
that this host cannot deliver.
