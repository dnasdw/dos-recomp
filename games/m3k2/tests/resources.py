"""Match LE string fixups to gameplay hits to guide the next menu replay."""

from bisect import bisect_right
from collections import defaultdict
import re

from le_parse import LEImage

from common.dos import checked_file
from ..generate import BASE, HASHES, executable

RESOURCE = re.compile(rb"[\w?-]+\.(?:isv|raw|dat|pat|ncc|ppm|pal|pak|msg)\0", re.I)


def report(game, directory):
    """Record the blocks referencing literal resource names, including gaps."""
    le = LEImage(checked_file(game, executable(game), HASHES))
    image, base, objects, relocs = le.build(BASE)
    end = base + objects[0]["vsize"]
    keys = (directory / "blocks.txt").read_text("ascii").splitlines()
    starts = [int(line.split()[1], 16) for line in keys]
    seen = set()
    for path in directory.glob("play-*.bin"):
        seen.update(n for n, value in enumerate(path.read_bytes()) if value)
    refs = defaultdict(set)
    for fixup in relocs:
        site, target = fixup["at"], fixup["target"]
        if not base <= site < end or target < objects[1]["addr"]:
            continue
        match = RESOURCE.match(image, target - base)
        if match:
            refs[match[0][:-1].decode("ascii").lower()].add(bisect_right(starts, site) - 1)

    with (directory / "resources.tsv").open("w", encoding="ascii") as out:
        print("resource\tgameplay\tcontaining_block_starts", file=out)
        for name, ids in sorted(refs.items()):
            pcs = " ".join(f"{starts[n]:08x}" for n in sorted(ids))
            print(name, int(bool(ids & seen)), pcs, sep="\t", file=out)
    print(f"Gameplay touched references to {sum(bool(ids & seen) for ids in refs.values())}"
          f"/{len(refs)} literal resource names")
