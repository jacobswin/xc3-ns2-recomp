# SPDX-License-Identifier: GPL-3.0-or-later
"""Simulate an upgrade with a populated cache, no new blocks, and saved DLSS settings."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from importlib.util import module_from_spec, spec_from_file_location

TOOLS = Path(__file__).resolve().parents[1]
SPEC = spec_from_file_location("headless_setup", TOOLS / "setup/xc3_setup.py")
SETUP = module_from_spec(SPEC)
SPEC.loader.exec_module(SETUP)


class HeadlessSetupTest(unittest.TestCase):
    def setUp(self):
        self.setup = SETUP
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "installed game"
        self.cache = self.root / "shader_cache/spirv"
        self.cache.mkdir(parents=True)
        (self.cache / "results.tsv").touch()
        (self.cache / "existing.spv").write_bytes(b"fixture")
        (self.cache.parent / "programs.bin").touch()
        (self.root / "xc3_boot.exe").touch()
        (self.root / "exefs").mkdir()
        for module in ("main", "rtld"):
            (self.root / "exefs" / module).touch()
        self.ini = "[dlss]\nupscaler=dlss\nframe_gen=dlss\n[upscale]\nmode=dlaa\n"
        (self.root / "nxrt.ini").write_text(self.ini)
        self.runner = Mock(dry=False)
        self.runner.run.return_value = 0
        self.child = Mock()
        self.child.poll.return_value = None  # setup reaches its cap and stops the child
        self.overrides = {"NXRT_DLSS_UPSCALER": "auto", "NXRT_DLSS_FRAME_GEN": "dlss",
                          "NXRT_UPSCALE_MODE": "dlaa", "NXRT_UPSCALE_FRAME_GENERATION": "1"}

    def run_upgrade(self, error=None):
        def launch(argv, **kwargs):
            self.env = kwargs["env"]
            reason = error
            if reason is None and (self.env["NXRT_DLSS_UPSCALER"] != "taau" or
                                   self.env["NXRT_DLSS_FRAME_GEN"] != "0" or
                                   self.env["NXRT_UPSCALE_MODE"] != "off"):
                reason = "dlss: streamline: [error] Streamline presentCommon() was not observed."
            log = Path(argv[argv.index("--log") + 1])
            log.write_text("[ 23.403 E t1 -] " + reason if reason else "[ 23.403 I t1 -] renderer ready")
            return self.child

        with patch.dict(os.environ, self.overrides), \
             patch.object(self.setup.subprocess, "Popen", side_effect=launch), \
             patch.object(self.setup, "time") as clock:
            clock.time.side_effect = [0, 121, 121, 121]
            self.setup.step_shaders_package(self.runner, self.root / "app", self.root, None, 1)
            for key, value in self.overrides.items():
                self.assertEqual(os.environ[key], value)
        self.child.kill.assert_called_once()
        self.assertEqual((self.cache / "existing.spv").read_bytes(), b"fixture")
        return self.runner.end_step.call_args.args

    def test_no_present_features_in_either_headless_child(self):
        result = self.run_upgrade()
        self.assertTrue(result[2], result)
        self.assertTrue((self.root / "build/prefilled").is_file())
        self.assertIn("--prepare-shaders", self.runner.run.call_args.args[0])
        for env in (self.env, self.runner.run.call_args.kwargs["env"]):
            self.assertEqual(env["NXRT_DLSS_UPSCALER"], "taau")
            self.assertEqual(env["NXRT_DLSS_FRAME_GEN"], "0")
            self.assertEqual(env["NXRT_UPSCALE_MODE"], "off")
            self.assertEqual(env["NXRT_UPSCALE_FRAME_GENERATION"], "0")
            self.assertEqual(env["NXRT_NVN_SHADER_CACHE"], str(self.cache))
        self.assertEqual(self.env["NXRT_AUDIO_SINK"], "paced")
        self.assertEqual((self.root / "nxrt.ini").read_text(), self.ini)
        for key in self.overrides:
            self.assertNotIn(key, (self.root / "launch.env").read_text())
            self.assertNotIn(key, self.setup.GAME_ENV)

    def test_recovery_launcher_uses_the_same_temporary_settings(self):
        script = (TOOLS / "run/XC3-Resume-Setup.cmd").read_text(encoding="ascii")
        self.assertIn("setlocal", script)
        overrides = dict(line[5:-1].split("=", 1) for line in script.splitlines()
                         if line.startswith('set "NXRT_'))
        env = self.setup.headless_launch_env(self.root)
        self.assertEqual(overrides, {key: env[key] for key in self.overrides})

    def test_no_error_is_suppressed_to_make_prefill_pass(self):
        result = self.run_upgrade("dlss: streamline: [error] Streamline presentCommon() was not observed.")
        self.assertFalse(result[2])
        self.assertIn("presentCommon", result[3])
        self.assertFalse((self.root / "build/prefilled").exists())

    def test_gpu_failure_keeps_the_existing_cache_incomplete(self):
        result = self.run_upgrade("device creation failed: no Vulkan loader found")
        self.assertFalse(result[2])
        self.assertIn("vulkan-1.dll", result[3])
        self.assertFalse((self.root / "build/prefilled").exists())
