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

import cmake
import pygit2

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
HAS_TESTS = (ROOT / "common/tests").is_dir()
WORK = ROOT / ".work"
PC = WORK / "deps" / "pcrecomp"
HOST = f"{sys.platform}-{platform.machine().lower()}".replace("win32-", "win-")
EXE = ".exe" if os.name == "nt" else ""
CMAKE = Path(cmake.CMAKE_BIN_DIR) / ("cmake" + EXE)
NINJA = Path(sys.executable).parent / ("ninja" + EXE)
SYSTEMS = {"windows-gnu": "Windows", "linux-gnu": "Linux", "macos": "Darwin"}
TARGETS = [f"{arch}-{system}" for system in SYSTEMS for arch in ("x86_64", "aarch64")]
SDL = WORK / "deps" / "SDL-3.2.30"
NUKED_OPL3 = WORK / "deps" / "Nuked-OPL3-267ec689"
MIDI = WORK / "deps" / "midi"
REVISION = (ROOT / "cmake/pcrecomp.rev").read_text(encoding="ascii").strip()


def native_target():
    machine = platform.machine().lower()
    arch = {"amd64": "x86_64", "arm64": "aarch64"}.get(machine, machine)
    system = {"win32": "windows-gnu", "linux": "linux-gnu", "darwin": "macos"}.get(sys.platform)
    return f"{arch}-{system}"


def game_ids():
    return sorted(p.parent.name for p in (ROOT / "games").glob("*/generate.py"))


def build_directory(port, target, debug):
    return WORK / port / HOST / target / ("debug" if debug else "release")


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port", choices=game_ids())
    parser.add_argument("--game", type=Path, required=True, help="Original game directory")
    parser.add_argument("--target", choices=TARGETS, help="Zig desktop target (default: this host)")
    parser.add_argument(
        "--generate-only", action="store_true", help="Stop before CMake configuration"
    )
    parser.add_argument(
        "--package-assets",
        action="store_true",
        help="Stage the port's read-only assets for Web or mobile",
    )
    parser.add_argument("--debug", action="store_true", help="Build Debug instead of Release")
    if HAS_TESTS:
        tests = parser.add_mutually_exclusive_group()
        tests.add_argument(
            "--test", action="store_true", help="Run a smoke test in an isolated directory"
        )
        tests.add_argument("--verify", action="store_true", help="Run the full regression suite")
        parser.add_argument(
            "--coverage", action="store_true", help="Measure DOS block coverage during verification"
        )
    else:
        parser.set_defaults(test=False, verify=False, coverage=False)
    parser.add_argument(
        "--install", action="store_true", help="Copy the executable and libraries to --game"
    )
    args = parser.parse_args()
    if args.coverage and (not args.verify or args.install):
        parser.error("--coverage requires --verify and cannot be installed")
    if args.generate_only and (args.test or args.verify or args.install):
        parser.error("--generate-only cannot be combined with tests or installation")
    if args.generate_only and args.target:
        parser.error("--generate-only does not compile a target")
    native = native_target()
    args.target = args.target or native
    if not args.generate_only and args.target not in TARGETS:
        parser.error(f"Unsupported native target: {args.target}")
    if args.target != native and (args.test or args.verify):
        parser.error("--test and --verify require the native target")
    args.game = args.game.resolve()
    if not args.game.is_dir():
        parser.error(f"Not a game directory: {args.game}")
    return args


def pcrecomp():
    if not PC.resolve().is_relative_to(ROOT):
        raise SystemExit(f"External pcrecomp is unsupported: {PC.resolve()}")
    if not (PC / ".git").is_dir() or str(pygit2.Repository(PC).head.target) != REVISION:
        raise SystemExit(
            f"Expected {REVISION} in {PC}. Check cmake/pcrecomp.rev or move the "
            "existing checkout aside to refetch. See docs/build.md."
        )
    for rel in (
        "tools/disasm/analyze.py",
        "tools/disasm/blocks16.py",
        "tools/disasm/decode16.py",
        "tools/drm/unexepack.py",
        "tools/lift/lift16.py",
        "tools/lift/step16.py",
        "runtime/recomp16/cpu.h",
    ):
        if not (PC / rel).is_file() or not (PC / rel).resolve().is_relative_to(PC.resolve()):
            raise SystemExit(f"Invalid project dependency: {PC / rel}")
    print(f"pcrecomp {REVISION} in {PC}", flush=True)


def configure(source, dest, *options):
    subprocess.run(
        [
            CMAKE, "-S", source, "-B", dest, "-G", "Ninja",
            f"-DCMAKE_MAKE_PROGRAM={NINJA.as_posix()}",
            *options,
        ],
        cwd=WORK,
        check=True,
    )


def prepare(cd_audio=False):
    if not WORK.resolve().is_relative_to(ROOT):
        raise SystemExit(".work must be inside this project")
    if not PC.parent.resolve().is_relative_to(ROOT):
        raise SystemExit(f"External dependency directory is unsupported: {PC.parent.resolve()}")
    WORK.mkdir(exist_ok=True)
    for name in ("TEMP", "TMP", "TMPDIR"):
        os.environ[name] = str(WORK)
    configure(
        ROOT / "cmake", WORK / "deps" / f"portable-{HOST}",
        f"-DDOS_PYTHON={Path(sys.executable).as_posix()}",
        f"-DDOS_CD_AUDIO={'ON' if cd_audio else 'OFF'}",
    )
    pcrecomp()
    # These modules ship only as source in the pinned pcrecomp checkout.
    sys.path[:0] = [str(PC / "tools" / name) for name in ("disasm", "lift", "drm", "le")]


def midi_bank():
    """Pack the pinned WOPL v3 bank into two-operator register values."""
    data = (MIDI / "fatman-2op.wopl").read_bytes()
    # Header, one melodic and one percussion bank name, then 128 instruments each.
    header = b"WOPL3-BANK\0" + bytes((3, 0, 0, 1, 0, 1, 3, 4))
    offset = len(header) + 2 * 34
    if not data.startswith(header) or len(data) != offset + 256 * 66:
        raise ValueError("Unexpected Fat Man GM bank layout")
    lines = ["static const struct Patch patches[256] = {"]
    for index in range(256):
        pos = offset + index * 66
        record = data[pos : pos + 66]
        key, flags, feedback = record[38:41]
        if flags == 4:  # Unassigned percussion key
            continue
        if flags or any(record[32:38]) or bool(key) != (index >= 128):
            raise ValueError(f"Unsupported GM instrument {index}")
        carrier = ", ".join(map(str, record[42:47]))
        modulator = ", ".join(map(str, record[47:52]))
        lines.append(f"    [{index}] = {{{key}, {feedback}, {{{modulator}}}, {{{carrier}}}}},")
    return "\n".join([*lines, "};", ""])


def generate(port, game, work, cd_audio=False):
    output = work / "generated"
    output.mkdir(parents=True, exist_ok=True)
    # Do not disturb an existing build if the input fails validation. Keep
    # unchanged files' timestamps so incremental Ninja builds stay inexpensive.
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        source = Path(tmp)
        port.generate(game, source)
        (source / "midi_bank.h").write_text(midi_bank(), encoding="ascii", newline="\n")
        notices = "\n\n".join(
            p.read_text(encoding="utf-8")
            for p in (
                ROOT / "LICENSE",
                PC / "LICENSE",
                PC / "third_party/ymfm/LICENSE",
                NUKED_OPL3 / "LICENSE",
                MIDI / "models-LICENSE.txt",
                MIDI / "bank-LICENSE.txt",
                SDL / "LICENSE.txt",
            )
        )
        if cd_audio:
            decoder = (WORK / "deps/stb/stb_vorbis.c").read_text(encoding="utf-8")
            license_text = decoder[decoder.rindex("ALTERNATIVE A - MIT License") :]
            notices += "\n\nstb_vorbis\n" + license_text.split("----", 1)[0].strip()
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


def path_tests(args):
    return args.coverage and (ROOT / "games" / args.port / "tests/path_cases.py").is_file()


def compile_game(args, port, work):
    import ziglang

    config = "Debug" if args.debug else "Release"
    build_dir = build_directory(args.port, args.target, args.debug)
    arch, system = args.target.split("-", 1)
    zig = Path(ziglang.__file__).with_name("zig" + EXE)
    os.environ["ZIG_GLOBAL_CACHE_DIR"] = str(WORK / "zig-cache" / HOST)
    os.environ["ZIG_LOCAL_CACHE_DIR"] = str(build_dir / "zig-cache")
    configure(
        ROOT, build_dir,
        f"-DCMAKE_TOOLCHAIN_FILE={ROOT.as_posix()}/cmake/zig.cmake",
        f"-DCMAKE_SYSTEM_NAME={SYSTEMS[system]}",
        f"-DCMAKE_SYSTEM_PROCESSOR={arch}",
        f"-DDOS_ZIG={zig.as_posix()}",
        f"-DDOS_TARGET={args.target}",
        f"-DDOS_GAME={args.port}",
        f"-DBUILD_TESTING={'ON' if args.verify else 'OFF'}",
        f"-DDOS_COVERAGE={'ON' if args.coverage else 'OFF'}",
        f"-DCMAKE_BUILD_TYPE={config}",
    )
    targets = [port.TARGET]
    if args.verify:
        targets.extend(port.VERIFY_TARGETS)
        targets.extend(("dos_audio_test", "dos_display_test"))
        if args.coverage:
            targets.extend(getattr(port, "COVERAGE_TARGETS", ()))
        if path_tests(args):
            targets.append("dos_paths")
    subprocess.run(
        [CMAKE, "--build", build_dir, "--parallel", "8", "--target", *targets],
        cwd=work,
        check=True,
    )
    return build_dir / "bin" / (port.TARGET + (".exe" if system == "windows-gnu" else ""))


def main():
    args = arguments()
    package = f"games.{args.port}"
    cd_audio = getattr(importlib.import_module(package), "CD_AUDIO", False)
    prepare(cd_audio)
    port = importlib.import_module(f"{package}.generate")
    work = WORK / args.port
    generate(port, args.game, work, cd_audio)
    if args.package_assets:
        if not hasattr(port, "package_assets"):
            raise SystemExit(f"Asset packaging is unavailable for {args.port}")
        port.package_assets(args.game, work / "generated" / "assets")
    if args.generate_only:
        return
    exe = compile_game(args, port, work)
    print(exe, flush=True)
    if args.verify:
        for check in ("dos_audio_test", "dos_display_test"):
            subprocess.run([exe.with_name(check + exe.suffix)], cwd=work, check=True, timeout=15)
    if args.test or args.verify:
        suite = "verify" if args.verify else "smoke"
        tests = importlib.import_module(f"{package}.tests.{suite}")
        if args.coverage:
            from common import replay

            replay.coverage_dir = replay.directory(work, "coverage-")
            shutil.copyfile(work / "generated/blocks.txt", replay.coverage_dir / "blocks.txt")
        # Some verification suites already compare DOS paths without instrumentation.
        compared = tests.check(exe, args.game, work)
        if args.coverage:
            from common.coverage import report

            if path_tests(args):
                from common.tests import paths

                spec = importlib.import_module(f"{package}.tests.path_cases")
                compared = paths.check(exe, args.game, replay.coverage_dir, port, spec)
            report(replay.coverage_dir, getattr(port, "DEAD_BLOCKS", ()), compared or ())
    if args.install:
        from common.replay import stage_binary

        dest = stage_binary(exe, args.game, verify=True)
        config = args.game / "dosports.ini"
        if not config.exists() and not config.is_symlink():
            shutil.copyfile(ROOT / "dosports.ini", config)
        print(f"Installed {dest}")


if __name__ == "__main__":
    main()
