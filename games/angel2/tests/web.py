"""Stage a standalone browser replay with memory-only saves."""

import json
import shutil
import tempfile
from pathlib import Path

from .smoke import FRAMES, replay_text

# The same fresh Y13 replay produces this save on Linux and Windows.
SAVE = "b3c502e950d8c45fb352a4a22a74dd55329639f6be93584c4574e6fac58f85a8"

PAGE = r"""<!doctype html>
<meta charset="utf-8">
<title>Angel II replay</title>
<pre id="output">Running replay…</pre>
<script>
const output = document.querySelector('#output');
function fail(reason) {
    output.textContent = 'FAIL ' + reason;
}
window.addEventListener('error', e => fail(e.message));
async function check() {
    const {FS} = Module;
    for (const [name, expected] of Object.entries(EXPECTED)) {
        const digest = await crypto.subtle.digest('SHA-256', FS.readFile(name));
        const actual = Array.from(new Uint8Array(digest), n => n.toString(16).padStart(2, '0')).join('');
        if (actual !== expected) throw Error(name + ' ' + actual);
    }
    const log = FS.readFile('trace.txt', {encoding: 'utf8'});
    if (!/OPL [1-9]\d* PCM [1-9]\d* peak [1-9]\d*/.test(log)) throw Error('Missing sound');
    if (log.split('wb+ WAR4.TST ').at(-1).split('rb WAR4.TST ').length < 3)
        throw Error('Missing reload');
    output.textContent = 'PASS 7 frames, audio, save and reload';
}
var Module = {
    arguments: ['--replay'],
    onRuntimeInitialized() {
        const {FS} = Module;
        FS.mkdir('/saves');
        FS.writeFile('/SET.TXT', new Uint8Array([89,49,51,13,10,26]));
        FS.writeFile('/replay.txt', REPLAY);
    },
    postRun: [() => check().catch(fail)],
    onAbort: fail
};
</script>
<script src="Angel2.js"></script>
"""


def main():
    work = Path(__file__).resolve().parents[3] / ".work/angel2"
    run = Path(tempfile.mkdtemp(prefix="web-test-", dir=work))
    for suffix in ("js", "wasm", "data"):
        shutil.copy(work / "web/bin" / f"Angel2.{suffix}", run)
    hashes = {f"frame{n}.raw": digest for n, digest in FRAMES.items()}
    hashes["/saves/WAR4.TST"] = SAVE
    page = PAGE.replace("EXPECTED", json.dumps(hashes)).replace("REPLAY", json.dumps(replay_text()))
    (run / "index.html").write_text(page, encoding="utf-8")
    print(run)


if __name__ == "__main__":
    main()
