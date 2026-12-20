"""Package the committed desktop builder. Run from the root with Python 3.11+."""

import io
import os
import posixpath
import re
import subprocess
import tomllib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


# Git pathspecs keep local games, generated sources and build trees out of the ZIP.
FILES = [
    "LICENSE", "README.md", "CHANGELOG.md", "CMakeLists.txt", "dosports.ini",
    "build.cmd", "build.ps1", "build.command", "build.sh", "build.py", "build_gui.py",
    ".python-version", "pyproject.toml", "uv.lock",
    "cmake/CMakeLists.txt", "cmake/checkout.py", "cmake/pcrecomp.rev", ":(glob)cmake/*.cmake",
    "common/port.cmake", ":(glob)common/*.[ch]", ":(glob)common/*.py", ":!common/coverage.py",
    "games/__init__.py",
    ":(glob)games/*/README.md", ":(glob)games/*/CHANGELOG.md", ":(glob)games/*/CMakeLists.txt",
    ":(glob)games/*/*.py", ":(glob)games/*/*.asm", ":(glob)games/*/src/*.[ch]",
]
OUT = Path(".work/release")


def documentation(name, data, url):
    # Keep local links between bundled files. Open longer guides at the same revision.
    def guide(match):
        path = posixpath.normpath(posixpath.join(posixpath.dirname(name), match[1]))
        return f"]({url}/{path})"

    text = re.sub(r"\]\(((?:games/\w+/|\.\./\.\./)?docs/[^)]+)\)", guide, data.decode())
    if name.startswith("games/") and name.endswith("/README.md"):
        text = text.replace("## Build\n", "## Build\n\n> In the desktop ZIP, omit `--test` "
                            "and `--verify` from the examples below.\n", 1)
    return text.encode()


def package(source, tag):
    project = tomllib.loads(source.read("pyproject.toml").decode())["project"]
    version = project["version"]
    if not re.fullmatch(r"\d+\.\d+\.\d+", version) or (tag and tag != f"v{version}"):
        raise SystemExit(f"Expected tag v{version} for pyproject.toml, got {tag}")
    packages = tomllib.loads(source.read("uv.lock").decode())["package"]
    if not any(p["name"] == project["name"] and p["version"] == version for p in packages):
        raise SystemExit("Update uv.lock to match pyproject.toml before packaging")
    changelog = source.read("CHANGELOG.md").decode()
    section = changelog.partition(f"\n## [{version}] - ")[2].partition("\n## ")[0]
    changes = section.partition("\n")[2].strip()
    if not changes:
        raise SystemExit(f"Missing CHANGELOG.md entry for {version}")

    ports = {name.split("/")[1] for name in source.namelist()
             if name.startswith("games/") and name.count("/") >= 2}
    if not ports:
        raise SystemExit("No games to package")
    for port in sorted(ports):
        for file in ("README.md", "CHANGELOG.md", "CMakeLists.txt", "generate.py",
                     "src/game.h", "src/port.h"):
            source.getinfo(f"games/{port}/{file}")

    ref = tag or source.comment.decode("ascii")
    url = f"https://github.com/soarqin/dos-recomp/blob/{ref}"
    folder = f"dos-ports-{version}"
    archive = OUT / f"{folder}-builder.zip"
    OUT.mkdir(parents=True, exist_ok=True)
    with ZipFile(archive, "w") as output:
        for entry in source.infolist():
            if entry.is_dir():
                continue
            name = entry.filename
            data = source.read(entry)
            if name.endswith(".md"):
                data = documentation(name, data, url)
            if name.endswith(".py"):
                compile(data, name, "exec")
            entry.filename = f"{folder}/{name}"
            if not entry.external_attr:
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
            output.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    print(f"{archive} ({len(ports)} games, {len(output.filelist)} files)")
    (OUT / "notes.md").write_text(
        f"Download **{archive.name}** to build any of the [{len(ports)} supported games]"
        f"({url}/README.md#description) from your own DOS files. Extract the ZIP to a "
        "writable folder. The first run downloads the toolchain.\n\n"
        "- **Windows** — double-click `build.cmd`.\n"
        "- **macOS** — double-click `build.command`.\n"
        "- **Linux** — run `./build.sh --help` for command-line options.\n\n"
        "Select a game, choose its original directory and click **开始编译**. "
        "For `jxqy`, install NASM and DOSBox Staging for extraction. "
        "The ZIP excludes game data, compiled games, test suites and mobile/web projects.\n\n"
        f"## Changes in {version}\n\n{changes}\n", encoding="utf-8",
    )


if __name__ == "__main__":
    snapshot = subprocess.check_output(
        ["git", "-c", "core.autocrlf=false", "archive", "--format=zip", "-0", "HEAD", "--", *FILES]
    )
    with ZipFile(io.BytesIO(snapshot)) as source:
        package(source, os.environ.get("RELEASE_TAG"))
