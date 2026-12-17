"""Merge gameplay, special-entry replays and independently compared DOS paths."""

import csv
from collections import defaultdict
from itertools import groupby


def report(path, dead=(), compared=()):
    blocks = (path / "blocks.txt").read_text(encoding="ascii").splitlines()
    if not blocks or len(set(blocks)) != len(blocks):
        raise ValueError("Invalid block map")
    files = list(path.glob("*.bin"))
    if not files:
        raise ValueError("No replay coverage")
    masks = [0, 0]
    for file in files:
        data = file.read_bytes()
        if len(data) != len(blocks) or max(data) > 1:
            raise ValueError(f"Invalid coverage file {file}")
        masks[file.name.startswith("special-")] |= int.from_bytes(data, "little")
    play, special = [
        {key for key, hit in zip(blocks, mask.to_bytes(len(blocks), "little")) if hit}
        for mask in masks
    ]
    dead, compared = set(dead), set(compared)
    reached = play | special | compared
    if dead.difference(blocks):
        raise ValueError(f"Unknown exclusions: {dead.difference(blocks)}")
    if compared.difference(blocks):
        raise ValueError(f"Unknown comparisons: {compared.difference(blocks)}")
    if dead & reached:
        raise ValueError(f"Reached excluded blocks: {dead & reached}")

    modules = defaultdict(set)
    gaps = []
    for key in blocks:
        module, address = key.split()
        if key in dead:
            continue
        modules[module].add(key)
        if key not in play:
            gaps.append((module, address))
    modules["Total"] = set(blocks) - dead
    lines = [
        "# DOS replay coverage", "",
        f"{len(files)} replays, {len(dead)} excluded blocks.", "",
        "## Gameplay", "",
        "| Module | Reached | Total | Uncovered | Coverage |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    combined = [
        "", "## All tests", "",
        "| Module | Gameplay | Special entries | DOS comparisons | Union | Total | Coverage |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    with (path / "summary.csv").open("w", newline="", encoding="ascii") as f:
        writer = csv.writer(f)
        writer.writerow(("module", "gameplay", "special", "compared", "union", "eligible"))
        for module, keys in modules.items():
            n = len(keys)
            count, extra, dos, total = (len(keys & s) for s in (play, special, compared, reached))
            writer.writerow((module, count, extra, dos, total, n))
            lines.append(f"| {module} | {count} | {n} | {n-count} | {count/n:.2%} |")
            combined.append(
                f"| {module} | {count} | {extra} | {dos} | {total} | {n} | {total/n:.2%} |"
            )
    lines.extend(combined)
    print(*lines, sep="\n")
    if dead:
        lines.extend(["", "## Excluded", "", *(f"- `{key}`" for key in sorted(dead))])
    lines.extend(["", "# Gameplay gaps"])
    for module, group in groupby(gaps, key=lambda item: item[0]):
        lines.extend(["", f"## Module {module} uncovered", ""])
        addresses = [f"`{addr}`" for _, addr in group]
        for i in range(0, len(addresses), 8):
            lines.append(" ".join(addresses[i:i + 8]))
    (path / "uncovered.md").write_text("\n".join(lines) + "\n", encoding="ascii")
