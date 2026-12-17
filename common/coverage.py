"""Count guest block entries across successful, isolated replays."""

from collections import Counter
from itertools import groupby


def report(path, dead=()):
    blocks = (path / "blocks.txt").read_text(encoding="ascii").splitlines()
    if not blocks or len(set(blocks)) != len(blocks):
        raise ValueError("Invalid block map")
    files = list(path.glob("*.bin"))
    if not files:
        raise ValueError("No replay coverage")
    reached = 0
    for file in files:
        data = file.read_bytes()
        if len(data) != len(blocks) or max(data) > 1:
            raise ValueError(f"Invalid coverage file {file}")
        reached |= int.from_bytes(data, "little")
    hits = reached.to_bytes(len(blocks), "little")
    dead = set(dead)
    if dead.difference(blocks):
        raise ValueError(f"Unknown exclusions: {dead.difference(blocks)}")
    totals, seen = Counter(), Counter()
    gaps = []
    for block, hit in zip(blocks, hits, strict=True):
        if block in dead:
            if hit:
                raise ValueError(f"Reached excluded block {block}")
            continue
        module, address = block.split()
        totals[module] += 1
        seen[module] += hit
        if not hit:
            gaps.append((module, address))
    lines = [
        "# DOS replay coverage", "",
        f"{len(files)} replays, {len(dead)} excluded blocks.", "",
        "| Module | Reached | Total | Uncovered | Coverage |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for module in [*totals, "Total"]:
        if module == "Total":
            n, count = totals.total(), seen.total()
        else:
            n, count = totals[module], seen[module]
        lines.append(f"| {module} | {count} | {n} | {n-count} | {count/n:.2%} |")
    print(*lines, sep="\n")
    if dead:
        lines.extend(["", "## Excluded", "", *(f"- `{key}`" for key in sorted(dead))])
    for module, group in groupby(gaps, key=lambda item: item[0]):
        lines.extend(["", f"## Module {module} uncovered", ""])
        addresses = [f"`{addr}`" for _, addr in group]
        for i in range(0, len(addresses), 8):
            lines.append(" ".join(addresses[i:i + 8]))
    (path / "uncovered.md").write_text("\n".join(lines) + "\n", encoding="ascii")
