"""Test cold restarts without running a game."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from common.replay import stage_binary


class ReplayTests(unittest.TestCase):
    def test_reuse_only_unchanged_files(self):
        with tempfile.TemporaryDirectory(dir=".work") as temp:
            root = Path(temp)
            run = root / "run"
            run.mkdir()
            exe = root / "port.exe"
            exe.write_bytes(b"build")
            (root / "audio-libraries.txt").write_text("audio.dll\n")
            (root / "audio.dll").write_bytes(b"audio")
            target = stage_binary(exe, run)
            with patch("common.replay.shutil.copy", side_effect=PermissionError):
                self.assertEqual(stage_binary(exe, run), target)
                with self.assertRaises(PermissionError):
                    stage_binary(exe, run, verify=True)
            exe.write_bytes(b"new build")
            (run / "audio.dll").write_bytes(b"stale")
            stage_binary(exe, run)
            self.assertEqual(target.read_bytes(), b"new build")
            self.assertEqual((run / "audio.dll").read_bytes(), b"audio")
