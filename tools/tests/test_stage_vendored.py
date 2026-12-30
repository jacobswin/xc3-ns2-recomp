# SPDX-License-Identifier: GPL-3.0-or-later
import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("stage_vendored", ROOT / "tools/lifter/stage-vendored.py")
vendor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vendor)


class VendoredCompilerTest(unittest.TestCase):
    def test_stages_from_git_without_overwriting_an_existing_compiler(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "third_party") as tmp:
            target = Path(tmp) / "nxrecomp"
            vendor.stage(target)
            src = target / "recomp"
            self.assertEqual((src / "games/xc3ns2/config.py").read_bytes(),
                             (ROOT / "xc3/recomp/xc3/config.py").read_bytes())
            self.assertIn("code_entries", (src / "nxrecomp/program.py").read_text(encoding="utf-8"))
            self.assertIn("f16_to_f32", (src / "nxrecomp/lift/tier2/neon.py").read_text(encoding="utf-8"))
            self.assertTrue((src / "include/nxrecomp/ctx.h").is_file())
            self.assertTrue((src / "LICENSE").is_file())
            with self.assertRaises(FileExistsError):
                vendor.stage(target)
