# SPDX-License-Identifier: GPL-3.0-or-later
"""Small generated NUP archives and synthetic bytes. No external inputs."""
import hashlib
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/ci"))
sys.path.insert(0, str(ROOT / "tools/analysis"))
from portable_smoke import fixture, fixture_archive
from stage_portable import Package, check_name
import nup_extract as nup


class TestPortableSetup(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.input = self.root / "test.nup"

    def plan(self):
        data = nup.load(self.input)
        with data["f"]:
            return nup.xc3_plan(data)

    def test_plan_does_not_require_optional_packs(self):
        fixture_archive(self.input)
        first = self.plan()
        self.assertEqual(first["titles"], sorted([nup.PROGRAM, nup.DATA]))
        self.assertRegex(first["id"], r"^[a-f0-9]{20}$")
        fixture_archive(self.input, optional=True)
        second = self.plan()
        self.assertIn(nup.OPTIONAL[1], second["titles"])
        self.assertNotEqual(first["id"], second["id"])

    def test_missing_data_fails_before_extracting(self):
        fixture_archive(self.input, with_data=False)
        with self.assertRaisesRegex(SystemExit, nup.DATA):
            self.plan()
        self.assertEqual(list(self.root.iterdir()), [self.input])

    def test_stored_and_zstd_inputs_are_read_only_and_restore_same_size_corruption(self):
        for compressed in (False, True):
            fixture_archive(self.input, compressed=compressed)
            original = self.input.read_bytes()
            self.plan()
            dest = self.root / "destination"
            dest.mkdir(exist_ok=True)
            wrong = bytearray(fixture("main"))
            wrong[-1] ^= 1
            (dest / "main").write_bytes(wrong)
            subprocess.run([sys.executable, nup.__file__, "--nup", self.input, "--tid", nup.PROGRAM,
                            "--part", "exefs", "--out", dest], check=True, capture_output=True)
            self.assertEqual((dest / "main").read_bytes(), fixture("main"))
            self.assertEqual(self.input.read_bytes(), original)

    def test_bad_digest_preserves_prior_file(self):
        self.input.write_bytes(b"bad")
        target = self.root / "prior"
        target.write_bytes(b"old")
        with self.input.open("rb") as f, self.assertRaisesRegex(SystemExit, "SHA-256"):
            nup.extract_file(f, self.root, ("prior", 3, 0, 0, 3, hashlib.sha256(b"new").digest()))
        self.assertEqual(target.read_bytes(), b"old")
        self.assertFalse(list(self.root.glob("*.partial")))

    def test_unsafe_or_empty_component_rejected(self):
        for s in (b"", b"..", b"bad.d\\a", b"bad/a", b"bad:stream", b"nul", b"AUX.txt", b"foo "):
            data = dict(t=bytes(4) + len(s).to_bytes(4, "little") + s, pool_at=8, pool_n=len(s))
            with self.subTest(s=s), self.assertRaises(SystemExit):
                nup.name(data, 0)

    def test_package_rejects_misplaced_private_files(self):
        for name in ("x/../name", "x/keys.key", "game.nup", "app/Shader_Cache/data", "app/xc3_boot.exe",
                     "/file", "C:/data", "x\\escape", "save/data", "app/tool.log"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                check_name(name)
        with zipfile.ZipFile(io.BytesIO(), "w") as archive:
            package = Package(archive, "bundle")
            package.add("README.txt", b"sample")
            with self.assertRaises(ValueError):
                package.add("readme.TXT", b"duplicate")
            with self.assertRaises(ValueError):
                package.add("renamed.dat", fixture("main"))
