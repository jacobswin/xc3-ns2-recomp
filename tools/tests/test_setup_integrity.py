# SPDX-License-Identifier: GPL-3.0-or-later
"""Synthetic files only. No actual game, DLL or shader is needed."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

script = Path(__file__).resolve().parents[1] / "setup" / "xc3_setup.py"
spec = importlib.util.spec_from_file_location("setup_under_test", script)
setup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup)


class UpgradeTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.install = Path(tmp.name) / "install"
        self.rt = self.install / "app/runtime"
        self.rt.mkdir(parents=True)

    def test_cleanup_only_removes_obsolete_direct_dlls(self):
        previous = ["old-1.dll", "live.DLL", "../outside.dll", "app/runtime/not.dll",
                    "save.ini", "bad:stream.dll", None, str(self.install.parent / "outside.dll")]
        (self.rt / "live.dll").write_bytes(b"new")
        for name in ("old-1.dll", "save.ini", "../outside.dll", "custom.dll"):
            (self.install / name).write_bytes(b"keep")
        setup.copy_runtime_dlls(Mock(dry=False), self.rt, self.install, previous)
        self.assertFalse((self.install / "old-1.dll").exists())
        self.assertEqual((self.install / "live.dll").read_bytes(), b"new")
        for name in ("save.ini", "../outside.dll", "custom.dll"):
            self.assertEqual((self.install / name).read_bytes(), b"keep")

    def test_incomplete_cache_without_markers_does_not_inherit_old_count(self):
        self.assertFalse(setup.cache_shrank(self.install, {}))
        (self.install / "a.spv").touch()
        (self.install / "folder.spv").mkdir()
        self.assertTrue(setup.cache_shrank(self.install, {"shader_count": 2}))
        (self.install / "b.spv").touch()
        self.assertFalse(setup.cache_shrank(self.install, {"shader_count": 2}))

    def test_stale_cache_cannot_skip_setup_with_a_surviving_marker(self):
        cache = self.install / "shader_cache/spirv"
        cache.mkdir(parents=True)
        (cache / "results.tsv").touch()
        (cache / "a.spv").touch()
        (self.install / "xc3_boot.exe").touch()
        setup.save_install_manifest(self.install, {"shader_count": 2, "link": "same"})
        (self.install / "build/prefilled").touch()
        payload = self.rt.parent
        with patch.object(setup, "package_tools", return_value=(None, None, self.rt / "rt.lib")), \
             patch.object(setup, "link_inputs_hash", return_value="same"), \
             patch.object(setup, "lift_inputs_hash", return_value={}):
            result = setup.check_package_manifest(payload, self.install, cpu_var="test")
            self.assertEqual(result["stale_steps"], ["shaders"])
            (cache / "b.spv").touch()
            self.assertTrue(setup.check_package_manifest(payload, self.install, cpu_var="test")["ok"])

    def test_changed_prefill_inputs_require_a_real_pass_even_at_old_count(self):
        cache = self.install / "shader_cache/spirv"
        cache.mkdir(parents=True)
        (cache / "results.tsv").touch()
        (cache / "a.spv").touch()
        setup.save_install_manifest(self.install, {
            "shaders": setup.shader_inputs_hash(self.rt.parent, self.install),
            "prefill": "old", "shader_count": 1,
        })
        (self.install / "build/prefilled").touch()
        runner = Mock(dry=False)
        with patch.object(setup, "prefill_package", return_value="interrupted") as run, \
             patch.object(setup, "code_patch_mods", return_value=[]):
            setup.step_shaders_package(runner, self.rt.parent, self.install, None, jobs=1)
            run.assert_called_once()
            self.assertFalse((self.install / "build/prefilled").exists())
            self.assertFalse(runner.end_step.call_args.args[2])
