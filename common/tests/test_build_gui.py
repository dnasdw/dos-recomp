"""Exercise the desktop controls without opening a game or installing files."""

import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

DESKTOP = sys.platform in ("win32", "darwin")
if DESKTOP:
    import build_gui as gui


@unittest.skipUnless(DESKTOP, "Windows and macOS desktop launcher")
class WindowTests(unittest.TestCase):
    def setUp(self):
        self.root = gui.tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.app = gui.Builder(self.root, "uv")
        folder = tempfile.TemporaryDirectory(dir=gui.build.WORK, prefix="游戏 & demo ")
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        with patch.object(gui.filedialog, "askdirectory", return_value=str(self.folder)):
            self.app.browse.invoke()

    def test_game_labels_follow_readme_table(self):
        labels = dict(zip(self.app.ports, self.app.game["values"], strict=True))
        for port, title in (
            ("bgs", "灰石传说～魔界之泉～"),
            ("gse", "魔界之泉 外传 ～动乱的魔都～"),
            ("orfd", "天晴傳"),
            ("luna2", "侠客游2"),
            ("swd2", "轩辕剑 II"),
            ("wdragon", "卧龙传"),
        ):
            with self.subTest(port=port):
                self.assertEqual(labels[port], f"{title}    ·    {port}")

    def test_native_build_modes(self):
        app = self.app
        self.assertEqual(app.check.get(), "仅编译")
        for mode, flags in (("完整验证", ["--verify"]), ("仅编译", []), ("快速测试", ["--test"])):
            with self.subTest(mode=mode):
                app.check.set(mode)
                args = gui.command("uv", app.port, self.folder, gui.NATIVE, False, app.check.get())
                self.assertEqual(args[args.index("--target") + 2:], flags)

    def test_builder_without_test_files(self):
        window = gui.tk.Toplevel(self.root)
        window.withdraw()
        with patch.object(gui.build, "HAS_TESTS", False):
            app = gui.Builder(window, "uv")
            self.assertFalse(app.check.winfo_manager())
            self.assertFalse(app.note.winfo_manager())
            self.assertEqual(app.check.get(), "仅编译")
            self.assertTrue(app.debug_box.winfo_manager())

    def test_selection_and_arguments(self):
        app = self.app
        self.assertEqual(app.path.get(), str(self.folder))
        self.assertEqual(app.targets[app.target.current()], gui.NATIVE)
        app.game.current(1)
        app.change_game(None)
        self.assertEqual(app.path.get(), "")
        self.assertTrue(app.action.instate(["disabled"]))
        app.game.current(0)
        app.change_game(None)
        self.assertEqual(app.path.get(), str(self.folder))
        app.check.current(2)
        app.target.current(1)
        app.changed()
        self.assertTrue(app.check.instate(["disabled"]))
        self.assertEqual(app.check.current(), 0)
        target = app.targets[1]
        args = gui.command("uv", app.port, self.folder, target, True, app.check.get())
        self.assertEqual(args[args.index("--game") + 1], str(self.folder))
        self.assertIn("--debug", args)
        self.assertNotIn("--verify", args)
        self.assertNotIn("--install", args)

    def wait_for_exit(self):
        deadline = time.monotonic() + 10
        while self.app.process:
            self.assertLess(time.monotonic(), deadline)
            self.root.update()
            time.sleep(0.01)

    def test_failed_build_and_retry(self):
        app = self.app
        app.path.set(str(self.folder / "missing"))
        app.action.invoke()
        self.assertIsNone(app.process)
        app.path.set(str(self.folder))
        (self.folder / "bin").mkdir()
        with patch.object(gui.build, "build_directory", return_value=self.folder):
            for code in (1, 0):
                program = f"print('测试日志'); raise SystemExit({code})"
                with patch.object(gui, "command", return_value=[sys.executable, "-c", program]):
                    app.action.invoke()
                self.assertTrue(app.game.instate(["disabled"]))
                self.wait_for_exit()
                self.assertIn("测试日志", app.log.get("1.0", "end"))
                self.assertEqual(app.reveal.instate(["disabled"]), bool(code))
                self.assertTrue(app.game.instate(["readonly"]))

    def test_stop(self):
        program = [sys.executable, "-c", "import time; time.sleep(20)"]
        with patch.object(gui, "command", return_value=program):
            self.app.action.invoke()
        self.app.action.invoke()
        self.wait_for_exit()
        self.assertTrue(self.app.stopping)
        self.assertTrue(self.app.reveal.instate(["disabled"]))
