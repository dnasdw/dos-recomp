"""Exercise new campaigns, the on-disk save format and shell transitions."""

from common.replay import replay
from .smoke import campaign, check as smoke, click, stage

from .campaigns import LOAD, advance, extended


def check(exe, game, work):
    smoke(exe, game, work)
    run = stage(game, work)
    save = run / 'SAVE.DAT'
    original = save.read_bytes()
    assert len(original) == 4 * 0x56C0
    # The strategic map translates the system icon by (350, 280).
    menu = campaign() + click(15500, 797, 296)
    trace = replay(exe, run, menu + click(16200, 375, 158) + click(17000, 310, 150)
                   + '18400 f 0 0 2\n')
    saved = save.read_bytes()
    assert trace.count('rb+ SAVE.DAT') == 4
    assert saved[0x56C0:] == original[0x56C0:]
    assert saved[4:8] == bytes.fromhex('04 00 c4 00') and saved[58] == 22
    assert saved[64:96].decode('big5').startswith('第一章勢力')
    trace = replay(exe, run, LOAD + '14500 f 0 0 3\n' + advance(175000) + '175000 f 0 0 4\n')
    assert 'rb SAVE.DAT' in trace and 'frame 4 module 6' in trace
    assert (run / 'frame3.raw').read_bytes() != (run / 'frame4.raw').read_bytes()
    assert save.read_bytes() == saved
    for count in (2, 1):
        # The daily check at 1400:1D0B consumes the surviving faction count.
        fixture = bytearray(saved)
        fixture[58] = count
        save.write_bytes(fixture)
        end = 340000 if count == 1 else 30000
        trace = replay(exe, run, LOAD + advance(30000) + f'{end} f 0 0 5\n', timeout=180)
        if count == 1:
            assert 'exit 6 4c02' in trace and 'frame 5 module 7 1400:0078' in trace
            assert 'rb END_S12.DAT' in trace and 'alloc 0000 -> 0008' not in trace
        else:
            assert 'frame 5 module 6' in trace
    save.write_bytes(saved)
    for chapter in (1, 2, 3):
        trace = replay(exe, run, campaign(chapter) + advance(36000) + '36000 f 0 0 6\n')
        assert 'rb MMAP.MCH' in trace and 'frame 6 module 6' in trace
    trace = replay(exe, run, menu + click(16200, 375, 280) + '17000 m 0 96 0\n17030 m 0 131 1\n17100 m 0 131 0\n'
                   + '20000 f 0 0 7\n')
    assert 'exit 6 4c00' in trace and 'exit 0' in trace
    assert 'vector 15=f000:0015' in trace and 'vector 61=f000:0061' in trace
    extended(exe, game, work, saved)
