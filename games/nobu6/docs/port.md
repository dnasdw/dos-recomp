# Playing and testing Nobunaga's Ambition VI

## Starting a campaign

Use a writable folder containing the native executable, the runtime libraries and the game assets. The desktop port looks beside its executable even if started elsewhere. F11 or Alt+Enter toggles fullscreen.

1. Press Enter to skip the opening movie. With this release the title screen asks for a number. Leave the initial value in place and click **執行**.
2. Click **開始新遊戲**, select a scenario, choose at least one ruler and confirm with **是**. The first scenario starts in spring 1534. Other clans may act before your first turn.
3. Open **功能** on the campaign map to save. Choose a slot and confirm. The game creates `SAVEDAT.NB6` when needed. This file holds all eight slots. Keep a backup before replacing it.
4. To resume, choose **載入進度檔案**, select the slot and confirm. To leave from the title menu, choose **結束遊戲** and click the KOEI logo.

## Supported release

The supplied Traditional Chinese IBM PC installation identifies itself as version 1.0 dated 1995-12-05. The [generator](../generate.py) checks all six program hashes before translation. The tested MAIN.EXE has SHA-256 `2d2ac5e8f445f709fad5a40b1685fa2e24959e2752dc831c74befcb1576f5941`.

| Module | Program | Segment | Role |
| --- | --- | --- | --- |
| 0 | TENSHOU.COM | 0200h | DOS shell and INT 65h service |
| 1 | SBOPL2.COM | 0300h | Resident FM music and IRQ0 |
| 2 | GRPDRV.EXE | 0480h | 640×480 graphics |
| 3 | OPEN.EXE | 0B00h | Opening movie |
| 4 | MAIN.EXE | 0B00h | Campaign and battles |
| 5 | END.EXE | 0B00h | Ending sequence |

The child programs share one memory arena. MAIN enters its C runtime at 0B00:0E44. The static translation resolves the 904 six-byte INT 3Fh stubs at 13BF:0006 onward. The file contains 45 MZ overlays numbered 1–40 and 42–46. The generator uses pcrecomp’s MZ header numbers to resolve each stub and assigns distinct code segments starting at 6200h. It omits the overlay manager's termination hook in the resident image. Guarded AX switch tables use the shared recognizer for short and near JA branches. Only the resident program occupies guest RAM. The host returns the DOS fixed-drive status for IOCTL 4408h, so the game uses installed resources and its own save path without floppy prompts. The EMS mapping routine passes error 8Ah back to DOS code when a group of windows extends beyond the allocated pages.

## Coverage

### Longer Windows x64 replays

The winter saves cross the year boundary through the existing orders. The new cases respond to the prompt, then alternate the map and confirmation controls for 1,315 seconds of total play. The checks distinguish a castle encounter, the map dialog and officer selection. Simply repeating acknowledgements for 1,260 seconds left the winter prompt open.

The 104 normal replays reached **35,430 of 56,738 eligible blocks (62.44%)**, up 246 from 35,184. There were no special entries. The DOS comparisons covered all 56,738 eligible blocks. The union was 100%. No blocks were excluded.

Save-based verification is **Complete**. Both builds passed the [long replay survey](../../../docs/build.md#long-replay-survey) checks.

### Earlier results

Run from the repository root with the same release.

```powershell
.\build.cmd nobu6 --game "D:\DOS\NOBU6" --verify --coverage
.\build.cmd nobu6 --game "D:\DOS\NOBU6" --verify
```

On Windows x64, the first four gameplay runs reached 16,326 of 56,738 blocks (28.77%). They create a blank file through the load menu, start the 1534 Kakizaki campaign, write slot three and restart. The map before saving and the map after the cold load have identical pixel buffers. No replay requires the owner's saves.

**Save-based verification is Complete on Windows x64.** The 101 normal replays cover 35,184 of 56,738 blocks (62.01%), with 21,554 gameplay gaps. No special entries or exclusions contribute. The 27,719 DOS comparison paths cover 56,738 blocks. The union is 56,738 of 56,738 (100%).

The independent overlay test runs the original resolver at 153F:07CA in Unicorn on all 904 entries and checks each destination against its compiled jump. Short path tests compare the native dispatcher against the relocated DOS instructions, including resolved overlay jumps, with matched inputs, registers, defined flags, memory and service requests.

### Campaign and battle checks

The baseline of 14 gameplay replays reached 25,902 blocks (45.65%). A separate simulated exit from MAIN exercised END. The expanded 76 gameplay runs reached 34,954 (61.61%). The final 25 alternatives added 230 blocks. All 101 final replays start at TENSHOU.COM. There are no simulated exits, special entries or exclusions.

[Save preparation](../tests/saves.py) starts with slot three from the normal save replay. Its directory record starts at byte 347. The body starts at 188,811 with a stride of 93,758 bytes. The year is a word relative to 1454 and the next byte is the season. Each prepared case keeps these values in sync in both records. The fixture builder changes only slot three. The game accepts these files directly through its load menu.

| Branch | Reproduction and observable result |
| --- | --- |
| Later scenarios | Start Nanbu in 1560 and 1571, save over slot three, check the years in both records and load in new processes. Advance the turn through the battle prompt or the following season. |
| Orders | Switch active clan, corps, capital and player slot together. Swap the two entries in the turn list. Compare the one-castle Kakizaki start with Nanbu and Hosokawa. Check the ruler, corps, castle, officer, treasure and rank views, orders and unavailable commands. |
| Investment | Repeat the same development order with 4, 5 and 6 action points. Four prevents investment. Five and six spend 200 gold and leave zero and one point. With action points held constant, try 0, 1, 199, 200 and 201 gold. The maximum investment is capped by the treasury and the 200 limit. |
| Diplomacy and trade | Compare alliance discussions with small and large treasuries, horse purchases and sales, a rejected trade, rewards, training and reassignment. |
| Calendar | Load summer, autumn and winter, accept or decline spectator battles, and follow the winter settlement. The 1534, 1539, 1542 and 1552 winters exercise different AI decisions, family events, death and the successor selection. These are date variants of the 1534 world. |
| Battle | Fight Nanbu at Ishikawa. Inspect units and forces, move, issue rally and retreat orders, delegate combat and follow the siege and defeat. Change the two sides' troop strengths and provisions in a separate slot copy to reach prisoner disposition and the return to the map after victory. |
| Unification | Rebuild the ownership lists for one surviving clan. Leave castle 178 vacant or append it to the linked list. The DOS loop at 3633:1A54 compares the owners of all 214 castles. The vacant case takes 3633:1A6B and stays in MAIN. Full ownership reaches 3633:1A82, returns zero from MAIN and takes 0200:06EB in the shell. The game plays END, shows the credits and restores the drivers. This starts on the decisive turn. |

The regular and instrumented builds passed the same 140 frame checks, process sequences, save checks and FM activity checks. The switch and MZ loader refactor preserved all six generated translation units, the resident image table, the block inventory, the 101 replay bitmaps and both DOS path reports byte for byte. The frame hashes are regression checks. DOS comparisons use separate machine states and do not establish pixel parity with a DOS display.

### Reading the remaining gaps

The save-based pass screened 468 exploratory replay directories, including unsuccessful command choices, alternative timings and redundant states. The survey itself contributes no coverage. Only the repeatable cases in [verify.py](../tests/verify.py) and [campaign.py](../tests/campaign.py) count. Loading a campaign restores strategic state. The prepared saves do not capture a partially filled command dialog, individual phases of a field battle, the AI's call stack, a running movie or a driver interrupt. Those paths require replaying the lead-in. Longer replays cover representative examples.

Of the 21,554 gameplay gaps, 17,094 are in MAIN. They include UI and state helpers in MAIN at 1640h and 2636h, event and officer decisions at 71A2h and 9476h, battle branches at 86C2h, order variants at 66A2h and diplomatic and plot outcomes at 6C95h and 6F3Eh. Reaching specific combinations depends on prior choices, the active officer and target, and AI decisions. The other modules include shared library routines, driver states, error handling and movie paths that a campaign slot cannot select. Unvisited code remains in the inventory. A full historical playthrough, every alternative historical event and battle outcome, the TENSHOUW.COM / GRP600C.EXE startup path and non-Windows platforms remain untested.
