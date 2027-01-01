# SPDX-License-Identifier: GPL-3.0-or-later
"""Small generated NUP archives and synthetic bytes. No external inputs."""
import hashlib
import io
import json
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/ci"))
sys.path.insert(0, str(ROOT / "tools/analysis"))
sys.path.insert(0, str(ROOT / "tools/setup"))
import xc3_setup as setup
from portable_smoke import fixture, fixture_archive, isolated_windows_env
from stage_portable import Package, check_name, release_version, VERSION
import nup_extract as nup


class TestPortableSetup(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.input = self.root / "test.nup"

    def test_release_identity_requires_consistent_launcher_and_payload_versions(self):
        for name in ("package.json", "package-lock.json", "src-tauri/tauri.conf.json",
                     "src-tauri/Cargo.toml", "src-tauri/Cargo.lock"):
            dest = self.root / name
            dest.parent.mkdir(exist_ok=True)
            shutil.copyfile(ROOT / "launcher" / name, dest)
        self.assertEqual(release_version(self.root), VERSION)
        manifest = self.root / "package.json"
        manifest.write_text(json.dumps({"version": "999.0.0"}), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "package.json"):
            release_version(self.root)
        config = self.root / "src-tauri/tauri.conf.json"
        for bad in ("0.1", "v0.1.0", "0.1.0-rc.0", "0.1.0-rc.01", "00.1.0", "0.1.0-beta"):
            config.write_text(json.dumps({"version": bad}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unsupported launcher version"):
                release_version(self.root)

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

    def test_isolated_windows_path_handles_a_plain_environment_copy(self):
        for name in ("SystemRoot", "SYSTEMROOT", "windir"):
            original = {name: "Windows", "Path": "dev-tools", "PyThOnPath": "external", "Vulkan_Sdk": "sdk",
                        "LIB": "compiler libraries", "TEMP": "scratch"}
            cleaned = isolated_windows_env(original)
            self.assertEqual(set(cleaned), {name.upper(), "PATH", "TEMP"})
            self.assertIn("System32", cleaned["PATH"])
            self.assertNotIn("dev-tools", cleaned["PATH"])
            self.assertIn("PyThOnPath", original)

    def test_damaged_table_stops_before_extracting(self):
        fixture_archive(self.input)
        data = bytearray(self.input.read_bytes())
        data[180] ^= 1
        self.input.write_bytes(data)
        with self.assertRaisesRegex(SystemExit, "table SHA-256"):
            self.plan()
        self.assertEqual(list(self.root.iterdir()), [self.input])

    def test_loose_indexed_folder_matches_launcher_and_direct_folder_wins(self):
        addon = self.root / "dlc" / nup.DATA
        nested = addon / "0/romfs"
        nested.mkdir(parents=True)
        (nested / "bf3.ard").write_bytes(b"data")
        self.assertEqual(setup.find_dlc_romfs(self.root, 9), nested)
        direct = addon / "romfs"
        direct.mkdir()
        (direct / "bf3.ard").write_bytes(b"data")
        self.assertEqual(setup.find_dlc_romfs(self.root, 9), direct)

    def test_indexed_input_is_linked_read_only_with_literal_special_characters(self):
        source = self.root / "输入&source" / "dlc" / nup.DATA / "0" / "romfs"
        source.mkdir(parents=True)
        for name in ("bf3.arh", "bf3.ard"):
            (source / name).write_bytes(b"test")
        run = self.root / "test installation"
        runner = setup.Runner(run, False)
        with mock.patch.object(runner, "log"):
            setup.link_dlc(run, runner, dump_hint=self.root / "输入&source")
        self.assertTrue(setup.has_game_data(run))
        self.assertEqual(setup.dlc_present(run), [9])
        self.assertEqual((source / "bf3.ard").read_bytes(), b"test")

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
