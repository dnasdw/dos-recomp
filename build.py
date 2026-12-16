"""Generate a selected DOS port, then build it with CMake."""

import argparse
import importlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
WORK = ROOT / ".work"
PC = WORK / "deps" / "pcrecomp"
HOST = f"{sys.platform}-{platform.machine().lower()}".replace("win32-", "win-")
SDL = WORK / "deps" / "SDL-3.2.30"
REVISION = "f7aa4db1528c87ef63e4877f619307913e577944"


def arguments():
    ports = sorted(p.parent.name for p in (ROOT / "games").glob("*/generate.py"))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port", choices=ports)
    parser.add_argument("--game", type=Path, required=True, help="Original game directory")
    parser.add_argument(
        "--bootstrap", action="store_true", help="Fetch the pinned Unicorn wheel under .work/deps"
    )
    parser.add_argument(
        "--generate-only", action="store_true", help="Stop before CMake configuration"
    )
    parser.add_argument(
        "--package-assets",
        action="store_true",
        help="Stage the port's read-only assets for Web or mobile",
    )
    parser.add_argument("--debug", action="store_true", help="Build Debug instead of Release")
    tests = parser.add_mutually_exclusive_group()
    tests.add_argument(
        "--test", action="store_true", help="Run a smoke test in an isolated directory"
    )
    tests.add_argument("--verify", action="store_true", help="Run the full regression suite")
    parser.add_argument(
        "--install", action="store_true", help="Copy the built game executable to --game"
    )
    args = parser.parse_args()
    if args.generate_only and (args.test or args.verify or args.install):
        parser.error("--generate-only cannot be combined with tests or installation")
    args.game = args.game.resolve()
    if not args.game.is_dir():
        parser.error(f"Not a game directory: {args.game}")
    return args


def git(path, *args):
    return subprocess.check_output(["git", "-C", path, *args], text=True).strip()


def pcrecomp():
    if not PC.resolve().is_relative_to(ROOT):
        raise SystemExit(f"External pcrecomp is unsupported: {PC.resolve()}")
    if not (PC / ".git").is_dir() or git(PC, "rev-parse", "HEAD") != REVISION:
        raise SystemExit(
            f"Expected {REVISION} in {PC}. Move the existing checkout aside to refetch."
        )
    for rel in ("tools/disasm/decode16.py", "tools/lift/lift16.py", "runtime/recomp16/cpu.h"):
        if not (PC / rel).is_file() or not (PC / rel).resolve().is_relative_to(PC.resolve()):
            raise SystemExit(f"Invalid project dependency: {PC / rel}")
    print(f"pcrecomp {REVISION} in {PC}", flush=True)


def prepare(bootstrap):
    if not WORK.resolve().is_relative_to(ROOT):
        raise SystemExit(".work must be inside this project")
    WORK.mkdir(exist_ok=True)
    for name in ("TEMP", "TMP", "TMPDIR"):
        os.environ[name] = str(WORK)
    subprocess.run(
        [
            "cmake",
            "-S",
            ROOT / "cmake",
            "-B",
            WORK / "deps" / f"bootstrap-{HOST}",
            "-G",
            "Ninja",
            f"-DHOST_TAG={HOST}",
            f"-DBOOTSTRAP={int(bootstrap)}",
        ],
        check=True,
    )
    pcrecomp()
    lib = WORK / "deps" / f"unicorn-2.1.4-{HOST}"
    if not (lib / "unicorn").is_dir():
        raise SystemExit("Unicorn not found. Repeat with --bootstrap.")
    sys.path[:0] = [str(lib), str(PC / "tools/disasm"), str(PC / "tools/lift")]
    import unicorn

    print(f"Build-time Unicorn {unicorn.__version__}", flush=True)


def generate(port, game, work):
    output = work / "generated"
    output.mkdir(parents=True, exist_ok=True)
    # Do not disturb an existing build if the input fails validation. Keep
    # unchanged files' timestamps so incremental Ninja builds stay inexpensive.
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        source = Path(tmp)
        port.generate(game, source)
        notices = "\n\n".join(
            p.read_text(encoding="utf-8")
            for p in (
                ROOT / "LICENSE",
                PC / "LICENSE",
                PC / "third_party/ymfm/LICENSE",
                SDL / "LICENSE.txt",
            )
        )
        (source / "notices.c").write_text(
            "const char notices[] = " + json.dumps(notices, ensure_ascii=False) + ";\n",
            encoding="utf-8",
            newline="\n",
        )
        for path in source.iterdir():
            target = output / path.name
            if not target.exists() or path.read_bytes() != target.read_bytes():
                path.replace(target)
    print(f"Generated {output}", flush=True)


def compile_game(args, port, work):
    config = "Debug" if args.debug else "Release"
    build_dir = work / HOST / config.lower()
    subprocess.run(
        [
            "cmake",
            "-S",
            ROOT,
            "-B",
            build_dir,
            "-G",
            "Ninja",
            f"-DDOS_GAME={args.port}",
            f"-DCMAKE_BUILD_TYPE={config}",
        ],
        cwd=work,
        check=True,
    )
    targets = [port.TARGET]
    if args.verify:
        targets.extend(port.VERIFY_TARGETS)
    subprocess.run(
        ["cmake", "--build", build_dir, "--parallel", "8", "--target", *targets],
        cwd=work,
        check=True,
    )
    return build_dir / "bin" / (port.TARGET + (".exe" if os.name == "nt" else ""))


def main():
    args = arguments()
    prepare(args.bootstrap)
    package = f"games.{args.port}"
    port = importlib.import_module(f"{package}.generate")
    work = WORK / args.port
    generate(port, args.game, work)
    if args.package_assets:
        if not hasattr(port, "package_assets"):
            raise SystemExit(f"Asset packaging is unavailable for {args.port}")
        port.package_assets(args.game, work / "generated" / "assets")
    if args.generate_only:
        return
    exe = compile_game(args, port, work)
    print(exe, flush=True)
    if args.test or args.verify:
        suite = "verify" if args.verify else "smoke"
        tests = importlib.import_module(f"{package}.tests.{suite}")
        tests.check(exe, args.game, work)
    if args.install:
        dest = args.game / exe.name
        shutil.copy(exe, dest)
        if dest.read_bytes() != exe.read_bytes():
            raise RuntimeError("Installed binary differs from build")
        print(f"Installed {dest}")


if __name__ == "__main__":
    main()
