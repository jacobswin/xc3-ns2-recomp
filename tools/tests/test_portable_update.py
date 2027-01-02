# SPDX-License-Identifier: GPL-3.0-or-later
"""Portable update tests: synthetic packages only, no user game assets."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "setup"))
import portable_update as update

COMMIT_A = "a" * 40
COMMIT_B = "b" * 40
SCRIPT = Path(update.__file__)


def payload(version, commit, files):
    result = {"PAYLOAD-VERSION": version.encode(),
              "SOURCE.txt": f"https://github.com/jacobswin/xc3-ns2-recomp/tree/{commit}".encode(),
              "app/.payload": json.dumps({"version": version, "commit": commit}).encode(),
              "xc3-isolated.flag": b"flag", "xc3-launcher.exe": b"launcher",
              **files}
    result["SHA256SUMS"] = "".join(
        f"{hashlib.sha256(value).hexdigest()}  {name}\n" for name, value in sorted(result.items())).encode()
    return result


class IncrementalUpdate(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = self.base / "install"
        self.old = payload("0.1.0", COMMIT_A, {
            "app/runtime/changed.dll": b"old", "app/runtime/unchanged.dll": b"same",
            "app/tools/remove.py": b"remove"})
        self.new = payload("0.2.0", COMMIT_B, {
            "app/runtime/changed.dll": b"new", "app/runtime/unchanged.dll": b"same",
            "app/tools/add.py": b"add"})
        self.protected = {"xc3_boot.exe": b"local", "save/a.dat": b"save",
                          "shader_cache/cache.bin": b"cache", "build/install-manifest.json": b"manifest",
                          "nxrt.ini": b"config", "work/code.cpp": b"generated",
                          "game/exefs/file": b"game", "app/tools/custom.py": b"custom"}
        for name, value in (self.old | self.protected).items():
            p = self.root / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(value)
        self.bundle = self.base / "candidate.zip"
        self.make_bundle()

    def make_bundle(self, extra=None):
        with zipfile.ZipFile(self.bundle, "w") as z:
            for name, value in (self.new | (extra or {})).items():
                z.writestr("XC3-Test-" + COMMIT_B[:7] + "/" + name, value)

    def cli(self, *args, expected=None):
        return subprocess.run([sys.executable, str(SCRIPT), "--install", str(self.root),
                               "--bundle", str(self.bundle), "--expected-sha256",
                               expected or update.digest(self.bundle), *args],
                              capture_output=True, text=True)

    def assert_files(self, expected):
        for name, value in expected.items():
            self.assertEqual((self.root / name).read_bytes(), value, name)

    def test_cli_dry_run_apply_rollback(self):
        old_stat = (self.root / "app/runtime/unchanged.dll").stat().st_mtime_ns
        dry = self.cli()
        self.assertEqual(dry.returncode, 0, dry.stderr)
        self.assertIn("No installed files changed", dry.stdout)
        self.assert_files(self.old | self.protected)
        self.assertFalse(update.transaction(self.root).exists())
        applied = self.cli("--apply")
        self.assertEqual(applied.returncode, 0, applied.stderr)
        self.assert_files(self.new | self.protected)
        self.assertEqual((self.root / "app/runtime/unchanged.dll").stat().st_mtime_ns, old_stat)
        self.assertFalse((self.root / "app/tools/remove.py").exists())
        recovered = self.cli("--rollback")
        self.assertEqual(recovered.returncode, 0, recovered.stderr)
        self.assert_files(self.old | self.protected)
        self.assertFalse((self.root / "app/tools/add.py").exists())
        self.assertEqual(self.cli("--archive-transaction").returncode, 0)
        self.assertFalse(update.transaction(self.root).exists())


    @unittest.skipUnless(sys.platform == "win32", "Windows PowerShell entry point")
    def test_powershell_entry_point(self):
        import shutil
        pwsh = shutil.which("pwsh")
        self.assertIsNotNone(pwsh)
        wrapper = SCRIPT.parents[1] / "run" / "Update-XC3.ps1"
        base = [pwsh, "-NoProfile", "-File", str(wrapper), "-Install", str(self.root)]
        args = ["-Bundle", str(self.bundle), "-ExpectedSha256", update.digest(self.bundle)]
        for command in (base + args, base + args + ["-Apply"], base + ["-Rollback"]):
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assert_files(self.old | self.protected)

    def test_concurrent_update_refused(self):
        with update.mutation_lock(self.root):
            result = self.cli("--apply")
            self.assertNotEqual(result.returncode, 0)
        self.assert_files(self.old | self.protected)


    def test_wrong_digest(self):
        self.assertNotEqual(self.cli("--apply", expected="0"*64).returncode, 0)
        self.assert_files(self.old | self.protected)

    def test_extra_game_content_refused(self):
        self.make_bundle({"save/a.dat": b"bad"})
        self.assertNotEqual(self.cli("--apply").returncode, 0)
        self.assert_files(self.old | self.protected)

    def test_traversal_and_ambiguous_paths(self):
        for name in ("app/tools/../escape", "app/tools/AUX.dat", "app/tools/a:stream",
                     "app/tools/add.py.", "app/tools/ADD.PY"):
            self.make_bundle({name: b"bad"})
            self.assertNotEqual(self.cli("--apply").returncode, 0, name)
        self.assert_files(self.old | self.protected)

    def test_modified_managed_file_refused(self):
        (self.root / "app/runtime/changed.dll").write_bytes(b"local mod")
        self.assertNotEqual(self.cli("--apply").returncode, 0)
        self.assertEqual((self.root / "app/runtime/changed.dll").read_bytes(), b"local mod")

    def test_untracked_collision_refused(self):
        (self.root / "app/tools/add.py").write_bytes(b"local mod")
        self.assertNotEqual(self.cli("--apply").returncode, 0)
        self.assertEqual((self.root / "app/tools/add.py").read_bytes(), b"local mod")

    def test_wrong_version(self):
        self.new = payload("0.0.9", COMMIT_B, {})
        self.make_bundle()
        self.assertNotEqual(self.cli("--apply").returncode, 0)
        self.assert_files(self.old | self.protected)

    def test_bad_member_hash(self):
        self.new["app/tools/add.py"] = b"corrupt"
        self.make_bundle()
        self.assertNotEqual(self.cli("--apply").returncode, 0)
        self.assert_files(self.old | self.protected)

    def test_low_disk_refusal(self):
        with zipfile.ZipFile(self.bundle) as z:
            changes, entries, *_ = update.plan(self.root, z)
            with patch.object(update.shutil, "disk_usage", return_value=type("Disk", (), {"free": 0})()):
                with self.assertRaises(ValueError):
                    update.apply(self.root, z, changes, entries)
        self.assertFalse(update.transaction(self.root).exists())
        self.assert_files(self.old | self.protected)

    def test_partial_failure_rolls_back(self):
        real_replace = update.os.replace
        failed = False
        def fail_once(src, dst):
            nonlocal failed
            if Path(dst) == self.root / "app/runtime/changed.dll" and not failed:
                failed = True
                raise OSError("simulated replace error")
            return real_replace(src, dst)
        with zipfile.ZipFile(self.bundle) as z:
            changes, entries, *_ = update.plan(self.root, z)
            with patch.object(update.os, "replace", side_effect=fail_once):
                with self.assertRaises(OSError):
                    update.apply(self.root, z, changes, entries)
        self.assertTrue(failed)
        self.assert_files(self.old | self.protected)

    def test_interruption_explicit_recovery(self):
        real_replace = update.os.replace
        def interrupt(src, dst):
            if Path(dst) == self.root / "app/runtime/changed.dll":
                raise KeyboardInterrupt
            return real_replace(src, dst)
        with zipfile.ZipFile(self.bundle) as z:
            changes, entries, *_ = update.plan(self.root, z)
            with patch.object(update.os, "replace", side_effect=interrupt):
                with self.assertRaises(KeyboardInterrupt):
                    update.apply(self.root, z, changes, entries)
        self.assertEqual(self.cli("--rollback").returncode, 0)
        self.assert_files(self.old | self.protected)

    def test_rollback_refuses_new_modification(self):
        self.assertEqual(self.cli("--apply").returncode, 0)
        (self.root / "app/runtime/changed.dll").write_bytes(b"mod")
        self.assertNotEqual(self.cli("--rollback").returncode, 0)
        self.assertEqual((self.root / "app/runtime/changed.dll").read_bytes(), b"mod")


if __name__ == "__main__":
    unittest.main()
