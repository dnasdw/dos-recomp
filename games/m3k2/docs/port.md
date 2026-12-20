# The Millionaire of 3 Kingdoms II

## Original installation

The supplied installation contains two different Watcom DOS/4GW LE programs. `PLAY.BAT` runs `VESA_A` followed by `MK2.EXE` (1.02). The accompanying `readme.txt` describes the fixes in `M3K2.EXE` (1.07), including a crash during an AI battle. The generator prefers 1.07. To reproduce 1.02, use an isolated installation containing only the earlier game executable and the original data. Both binaries are checked by SHA-256 before relocation.

| Executable | SHA-256 | Entry | Stack |
| --- | --- | --- | --- |
| M3K2.EXE | `85978ce2259ed90e381e5f2d2b2f57ecdcbce6ec1f2c124a4ef48159e9d2e7f2` | 453DF4 | 48CE20 |
| MK2.EXE | `a0338f10e0d4c412f036160cbf61527e357764ba09857d71a4a386af447d54fb` | 461C08 | 49D000 |

The port uses the executable directory for game assets, including the original `PPM` subdirectory. The runtime resolves the game's CD paths against that same directory. Keep `SETUP.INI`, `GMIDI32.DRV` and `DSND32.DRV` in place. The game reads the driver files and calls INT 66h. The host plays XMIDI sequences through the shared synthesizer and consumes the game's mixed unsigned PCM buffers. The DOS extender and VESA utility are unnecessary at runtime.

The generated dispatcher runs one translated block per step. The timer, palette handlers and mouse callback enter compiled code directly. Mode 101h uses a 1024-byte logical scanline. The DOS32 host honors the game's INT 10h AX=4F06h request and keeps the visible area and mouse coordinates at 640 by 480. The bank slider, strategy and moat sale replays use physical screen coordinates. The earlier custom-mode adapter rounded those clicks through a 1024-pixel intermediate width. The replay clock advances 400 microseconds per 512 blocks plus DOS32 clock reads. Interactive execution limits the speed of CPU-counted delays.

## Playing

Press Esc during the opening movie to skip it. Select one of the four scenarios, choose the human players, then confirm. Click through the story. Left-click the wheel to roll, or right-click to pause it and use the controls. Click the scroll at the bottom right to open the system menu. Select 儲存進度 to save. Choose 往事重提 on the title screen to resume. Saves use the original `M3K2.S00` through `M3K2.S07` names. Keep backups outside the build tree before clearing `.work/`.

## Coverage

### Longer Windows x64 replays

The normal treasury cases in chapters 2 and 3 continue to 12,320 and 65,500 retraces. The larger treasury cases in chapters 2, 3 and 4 reach 79,500, 71,700 and 103,500. Each checks its last board or duel frame and exits cleanly. Exploratory runs that exited with status 1 were excluded. The installed edition lacks SFA-2.ISV. The 1.02 suite was left unchanged.

The 115 normal replays reached **15,018 of 23,645 eligible blocks (63.51%)**, up 609 from 14,409. There were no special entries. The DOS comparisons covered all 23,645 eligible blocks. The union was 100%. No blocks were excluded.

Save-based verification is **Complete**. Both builds passed the [long replay survey](../../../docs/build.md#long-replay-survey) checks.

### Earlier results

Run the [desktop verification suite](../../../docs/build.md#guest-block-coverage) from the repository root on Windows x64.

```powershell
.\build.cmd m3k2 --game "D:\DOS\M3K2" --verify --coverage
.\build.cmd m3k2 --game "D:\DOS\M3K2" --verify
```

| Revision | Gameplay | Gameplay gaps | Special entries | DOS comparisons | Exclusions | Union |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1.07 | 14,409 (60.94%) | 9,236 | 0 | 23,645 | 0 | 23,645 / 23,645 |
| 1.02 | 15,601 (60.39%) | 10,234 | 0 | 25,835 | 0 | 25,835 / 25,835 |

The table uses the supplied installation, including its original slot 1. The launcher prefers 1.07. Both builds start from the title and use 110 normal replays each. An installation without the matching optional slot runs 109. The block probe independently checks each discovered block against the relocated x86, including register results, defined flags, writes, I/O and next EIP. The union counts each eligible block once. No injected entry, replacement script or dead-block exclusion contributes to gameplay.

### Replay batches

| Batch | Replays per revision | 1.07 cumulative | 1.02 cumulative |
| --- | ---: | ---: | ---: |
| Initial menu, four scenarios, save and restart, supplied save | 12 | 5,174 | 5,211 |
| Campaign, city, battle, strategy and ending routes | 88 | 14,027 | 15,098 |
| In-game reload, officer card, construction and counter-strategies | 10 | 14,409 | 15,601 |

The four starts produce identical save bytes on both revisions. The save sizes are 65,464, 66,456, 67,696 and 68,688 bytes. [Campaign fixtures](../tests/campaign.py) copy these saves and edit individual fields before loading them through 往事重提 in a new process. The writer at 443B0B in 1.07 emits an 80-byte header, four 224-byte rulers, the city count at file offset 36 times 124 bytes, 94 officers of 60 bytes, equipment and map layers. There is no separate checksum field. Moving a ruler also updates the linear tile index. Garrison assignments update the officer, city and ruler records together.

The suite varies the toll of 1,200 at 1,199, 1,200 and 1,201, and the moat cost of 2,298 at 2,297, 2,298 and 2,299. Other routes cover selling the moat, troop and money allocation panels, the hiring dialogue, shops, the bank, gambling, officer records, counters and manual duels, field battles and sieges. The day 359 and 360 pair crosses the year boundary. Separate CPU-controlled saves run for up to 50,000 ticks on 1.07 and 35,000 on 1.02. The regular and instrumented builds matched the same 150 frame checks for 1.07 and 148 for 1.02, plus four save digests each. Some card tests exercise target selection or a rejected use. They do not establish every effect.

The ending cases start with all cities assigned to one side or a single surviving ruler. They cover both victory conditions, loss, each ruler's final-chapter illustration and the epilogue. They do not play four entire campaigns. All nine supplied PPM movies have identical contents, as do the nine palettes. The distinct movie content is unverified.

### Runtime regression

The VBE change was made after the save survey. Removing the old width conversion changed rounding for three mouse targets. The bank, strategy and moat sale clicks each moved one screen pixel to preserve the original game actions. All existing image and save digests were retained. For both revisions the before and after `blocks.txt`, the multiset of 110 replay bitmaps and the `probes.tsv` comparisons matched exactly. The DOS32 synthetic guest checks pitch changes in banked and linear modes. XYS also passed its full Windows x64 suite.

### Remaining gaps

Save-based verification is Complete for these installations. After each batch, the gameplay bitmap union was checked against the original block inventory. The final [resource audit](../tests/resources.py) groups LE fixups by literal asset name and lists the referencing block starts in `resources.tsv`. Both revisions hit references to 142 of 146 names. This measures entry into code referencing a filename. It cannot establish full scene or branch coverage.

| Remaining resource path | 1.07 block starts | 1.02 block starts | Limitation |
| --- | --- | --- | --- |
| Alternate duel graphics | 445CAD, 445CC5 | 450316, 45032D | The game opens SFA-2.ISV before SFB-1.ISV. The supplied installation lacks SFA-2.ISV. |
| Windows 95 warning | 44C51C, 44C541 | 4577B7, 4577DD | The branch tests the DOS environment through INT 2Fh/1600h, independently of saved state. |

The missing duel file is listed as 223,921 bytes in ISV.LST. With the initial CPU-controlled saves, continuing chapter 2 in 1.07 to tick 12,403 or chapter 3 in 1.02 to tick 18,170 reproduces an exit with status 1 at the missing open. The suite stops those runs at 10,000 and 15,000. Failed runs contribute no hits. No other sprite is substituted. The opposite orientation loads SFA-1.ISV and SFB-2.ISV and plays successfully.

The remaining unvisited blocks include Watcom and driver error handling, alternate AI decisions, transient battle and animation states and combinations of random events and targets. The save writer does not serialize the active dialogue, combat stack, random rolls in progress or hardware state. Longer replays and later calendar starts exercised these systems, but no practical save setup was identified for the remaining combinations. All uncertain blocks stay in the denominator. Other platforms, audio fidelity on physical devices and a complete installation with the missing duel file remain untested.
