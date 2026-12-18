"""Portable build checks without game data or network access."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pygit2

import build


class BuildTests(unittest.TestCase):
    def test_native_targets(self):
        for system, machine, target in (
            ("win32", "AMD64", "x86_64-windows-gnu"),
            ("linux", "aarch64", "aarch64-linux-gnu"),
            ("darwin", "arm64", "aarch64-macos"),
        ):
            with patch.object(sys, "platform", system), patch("platform.machine", return_value=machine):
                self.assertEqual(build.native_target(), target)

    def test_cross_build_rejects_host_tests_before_generation(self):
        target = next(t for t in build.TARGETS if t != build.native_target())
        for option in ("--test", "--verify", "--generate-only"):
            result = subprocess.run(
                [sys.executable, build.ROOT / "build.py", "angel2", "--game", build.ROOT,
                 "--target", target, option],
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn(option, result.stderr)

    def test_checkout_uses_pin_and_preserves_edits(self):
        with tempfile.TemporaryDirectory(dir=build.WORK) as tmp:
            upstream = Path(tmp) / "local origin"
            dest = Path(tmp) / "checkout"
            branch = "dos-recomp"
            repo = pygit2.init_repository(upstream, initial_head=branch)
            signature = pygit2.Signature("Test", "test@example.org")
            parents = []
            for content in ("pinned", "later"):
                (upstream / "file").write_text(content)
                repo.index.add("file")
                tree = repo.index.write_tree()
                head = repo.create_commit("HEAD", signature, signature, content, tree, parents)
                if not parents:
                    pin = head
                parents = [head]
            repo.free()
            cmd = [sys.executable, build.ROOT / "cmake/checkout.py", upstream, branch, str(pin), dest]
            env = dict(os.environ, PATH="")
            subprocess.run(cmd, env=env, check=True)
            local = pygit2.Repository(dest)
            self.assertEqual(local.head.target, pin)
            self.assertEqual(local.branches[branch].upstream.target, head)
            local.free()
            self.assertEqual((dest / "file").read_text(), "pinned")
            (dest / "file").write_text("local edit")
            result = subprocess.run(cmd, env=env, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Refusing to replace", result.stderr)
            self.assertEqual((dest / "file").read_text(), "local edit")
