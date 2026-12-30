# SPDX-License-Identifier: GPL-3.0-or-later
"""Setup must not override F1 or destroy an explicit window size."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("xc3_setup", ROOT / "tools/setup/xc3_setup.py")
setup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup)


class F1MigrationTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.install = Path(folder.name)
        self.ini = self.install / "nxrt.ini"

    def test_mixed_custom_resolutions_keep_both_dimensions(self):
        for width, height in ((1920, 1200), (2560, 1080)):
            with self.subTest(width=width, height=height):
                data = f"[gfx]\nwindow_width = {width}\nwindow_height = {height}\n".encode()
                self.ini.write_bytes(data)
                self.assertEqual(setup.unshadow_ini(self.install), [])
                self.assertEqual(self.ini.read_bytes(), data)

    def test_migrate_defaults_once_and_preserve_other_bytes(self):
        controls = self.install / "controls.ini"
        controls.write_bytes(b"[hdr]\r\nmode = off\r\n")
        keep = b"[HDR] ; display\r\n; custom\r\n[Gfx]\r\npresent_mode = fifo\r\n"
        self.ini.write_bytes(keep.replace(b"; custom", b'Mode = "Auto" # old\r\n; custom') +
                             b"window_width = 1920\r\nwindow_height = 1080 ; old\r\n")
        self.assertEqual(setup.unshadow_ini(self.install),
                         ["hdr/mode", "gfx/window_width", "gfx/window_height"])
        self.assertEqual(setup.unshadow_ini(self.install), [])
        self.assertEqual(self.ini.read_bytes(), keep)
        self.assertEqual(controls.read_bytes(), b"[hdr]\r\nmode = off\r\n")

    def test_duplicate_or_incomplete_dimensions_are_ambiguous(self):
        for text in ("window_width=1920\n", "window_width=2560\nwindow_width=1920\nwindow_height=1080\n"):
            self.ini.write_text("[gfx]\n" + text, encoding="utf-8")
            self.assertEqual(setup.unshadow_ini(self.install), [])

    def test_fresh_template_leaves_f1_and_session_logs_unpinned(self):
        import configparser
        setup.write_ini(self.install, ROOT)
        cfg = configparser.ConfigParser()
        cfg.read(self.ini, encoding="utf-8")
        for section, key, _ in (*setup.SHADOWED_DEFAULTS, ("log", "path", "")):
            self.assertFalse(cfg.has_option(section, key))
        self.assertEqual(cfg["fs"]["save_dir"], "save")
