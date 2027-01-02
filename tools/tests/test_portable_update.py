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



    def test_json_preview_and_version_binding(self):
        result = self.cli("--json-preview", "--expected-version", "0.2.0")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual((report["old"], report["new"]), ("0.1.0", "0.2.0"))
        self.assertGreater(report["replaced"], 0)
        self.assertEqual(report["added"], 1)
        self.assertEqual(report["removed"], 1)
        self.assert_files(self.old | self.protected)
        self.assertNotEqual(self.cli("--json-preview", "--expected-version", "0.3.0").returncode, 0)

    def test_rollback_preview_read_only(self):
        self.assertEqual(self.cli("--apply").returncode, 0)
        result = self.cli("--rollback-preview")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["state"], "committed")
        self.assertGreater(report["replaced"], 0)
        self.assert_files(self.new | self.protected)

    def test_bridge_copies_only_manifested_current_generic_components(self):
        extra = {"Update-XC3.ps1": b"wrapper", "app/engine/portable_update.py": b"helper",
                 "app/tools/python/python.exe": b"interpreter", "app/tools/python/Lib/std.py": b"stdlib",
                 "app/tools/python/Lib/site-packages/other.py": b"third-party"}
        old = payload("0.1.0", COMMIT_A, extra)
        for name, data in old.items():
            p = self.root / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
        bridge = update.create_bridge(self.root)
        self.assertEqual(bridge.parent, self.root.parent)
        self.assertEqual((bridge / "app/tools/python/python.exe").read_bytes(), b"interpreter")
        self.assertEqual((bridge / "app/tools/python/Lib/std.py").read_bytes(), b"stdlib")
        self.assertFalse((bridge / "app/tools/python/Lib/site-packages/other.py").exists())
        self.assertFalse((bridge / "save").exists())
        self.assertFalse((bridge / "xc3-launcher.exe").exists())
        self.assert_files(old | self.protected)
        (self.root / "app/tools/python/python.exe").write_bytes(b"modified")
        with self.assertRaises(ValueError):
            update.create_bridge(self.root)

    def test_readonly_preview_from_install_but_apply_refused(self):
        helper = self.root / "portable_update.py"
        helper.write_bytes(SCRIPT.read_bytes())
        install_arg = str(self.root)
        if sys.platform == "win32":
            import ctypes
            buf = ctypes.create_unicode_buffer(32768)
            if ctypes.windll.kernel32.GetShortPathNameW(install_arg, buf, len(buf)):
                install_arg = buf.value
        cmd = [sys.executable, "-B", str(helper), "--install", install_arg,
               "--bundle", str(self.bundle), "--expected-sha256", update.digest(self.bundle)]
        preview = subprocess.run(cmd + ["--json-preview"], capture_output=True, text=True)
        self.assertEqual(preview.returncode, 0, preview.stderr)
        applied = subprocess.run(cmd + ["--apply"], capture_output=True, text=True)
        self.assertNotEqual(applied.returncode, 0)
        self.assert_files(self.old | self.protected)



    @unittest.skipUnless(sys.platform == "win32", "PowerShell 7 scripts")
    def test_stable_metadata_policy_and_handoff_confirmation(self):
        import os
        import shutil
        pwsh = shutil.which("pwsh")
        scripts = SCRIPT.parents[2] / "launcher/src-tauri/src"
        meta = scripts / "portable_metadata.ps1"
        command = """
$ErrorActionPreference='Stop'
. $env:TEST_METADATA_SCRIPT
$asset=@{name='XC3-Recomp-0.2.0-Windows-x64.zip';digest=('sha256:'+('a'*64));size=123}
$r=@{tag_name='v0.2.0';draft=$false;prerelease=$false;assets=@($asset)}
$a=Select-PortableAsset $r
if($a.version -ne '0.2.0' -or $a.size -ne 123){exit 2}
$r.prerelease=$true
try { Select-PortableAsset $r; exit 3 } catch {}
$r.prerelease=$false
$r.assets=@($asset,$asset)
try { Select-PortableAsset $r; exit 4 } catch {}
$r.assets=@($asset)
$asset.digest='invalid'
try { Select-PortableAsset $r; exit 5 } catch {}
exit 0
"""
        env = os.environ | {"TEST_METADATA_SCRIPT": str(meta)}
        result = subprocess.run([pwsh, "-NoProfile", "-Command", command], capture_output=True,
                                text=True, env=env)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        bridge = self.base / "mock-bridge"
        bridge.mkdir()
        shutil.copy2(scripts / "portable_handoff.ps1", bridge / "portable_handoff.ps1")
        marker = bridge / "called.txt"
        (bridge / "Update-XC3.ps1").write_text(
            "param([string]$Install,[string]$Bundle,[string]$ExpectedSha256,[switch]$Apply,[switch]$Rollback)\n"
            "if($Apply){'apply' | Set-Content -LiteralPath $env:TEST_CONFIRM_MARKER}\n"
            "if($Rollback){'rollback' | Set-Content -LiteralPath $env:TEST_CONFIRM_MARKER}\n",
            encoding="utf-8")
        env = os.environ | {"XC3_HANDOFF_INSTALL": str(self.root),
                            "XC3_HANDOFF_BUNDLE": str(self.bundle),
                            "XC3_HANDOFF_SHA256": update.digest(self.bundle),
                            "XC3_HANDOFF_ACTION": "apply", "TEST_CONFIRM_MARKER": str(marker)}
        cmd = [pwsh, "-NoProfile", "-File", str(bridge / "portable_handoff.ps1")]
        cancelled = subprocess.run(cmd, input="NO\n", capture_output=True, encoding="utf-8", env=env)
        self.assertEqual(cancelled.returncode, 0, cancelled.stderr)
        self.assertFalse(marker.exists())
        confirmed = subprocess.run(cmd, input="YES\n", capture_output=True, encoding="utf-8", env=env)
        self.assertEqual(confirmed.returncode, 0, confirmed.stdout + confirmed.stderr)
        self.assertEqual(marker.read_text().strip(), "apply")
        env["XC3_HANDOFF_ACTION"] = "rollback"
        recovered = subprocess.run(cmd, input="YES\n", capture_output=True, encoding="utf-8", env=env)
        self.assertEqual(recovered.returncode, 0, recovered.stdout + recovered.stderr)
        self.assertEqual(marker.read_text().strip(), "rollback")



    def test_archive_committed_after_explicit_identity_and_keeps_backup(self):
        self.assertEqual(self.cli("--apply").returncode, 0)
        tx = update.transaction(self.root)
        journal = (tx / "journal.json").read_bytes()
        # Same installed helper path used by the GUI: safe for archive because it
        # renames only the sibling transaction, never the running installation.
        helper = self.root / "portable_update.py"
        helper.write_bytes(SCRIPT.read_bytes())
        gui = [sys.executable, "-B", str(helper), "--install", str(self.root)]
        before = subprocess.run(gui + ["--archive-preview"], capture_output=True, text=True)
        self.assertEqual(before.returncode, 0, before.stderr)
        info = json.loads(before.stdout)
        self.assertEqual(info["state"], "committed")
        self.assertTrue(info["can_archive"])
        self.assertTrue(tx.exists())
        self.assertNotEqual(self.cli("--archive-transaction", "--expected-transaction", "f"*64).returncode, 0)
        self.assertTrue(tx.exists())
        archived = subprocess.run(gui + ["--archive-transaction", "--expected-transaction", info["identity"], "--json-preview"], capture_output=True, text=True)
        self.assertEqual(archived.returncode, 0, archived.stderr)
        result = json.loads(archived.stdout)
        self.assertTrue(result["next_update_ready"])
        path = Path(result["archived"])
        self.assertTrue(path.parent.samefile(tx.parent))
        self.assertEqual((path / "journal.json").read_bytes(), journal)
        self.assertEqual((path / "backup/app/runtime/changed.dll").read_bytes(), b"old")
        self.assertFalse(tx.exists())
        self.assert_files(self.new | self.protected)
        ready = json.loads(self.cli("--archive-preview").stdout)
        self.assertEqual(ready, {"state":"none","can_archive":False,"next_update_ready":True})
        self.new = payload("0.3.0", COMMIT_B, {"app/runtime/changed.dll": b"next", "app/runtime/unchanged.dll": b"same"})
        self.make_bundle()
        self.assertEqual(self.cli("--apply").returncode, 0)
        self.assert_files(self.new | self.protected)
        self.assertEqual((path / "journal.json").read_bytes(), journal)

    def test_archive_prepared_is_blocked_until_rollback(self):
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
        info = json.loads(self.cli("--archive-preview").stdout)
        self.assertEqual(info["state"], "prepared")
        self.assertFalse(info["can_archive"])
        self.assertNotEqual(self.cli("--archive-transaction").returncode, 0)
        self.assertEqual(self.cli("--rollback").returncode, 0)
        info = json.loads(self.cli("--archive-preview").stdout)
        self.assertEqual(info["state"], "rolled-back")
        self.assertTrue(info["can_archive"])
        self.assertEqual(self.cli("--archive-transaction", "--expected-transaction", info["identity"]).returncode, 0)
        self.assert_files(self.old | self.protected)

    def test_verified_staging_without_journal_can_archive_but_not_if_installed_changed(self):
        with zipfile.ZipFile(self.bundle) as z:
            changes, entries, *_ = update.plan(self.root, z)
            with patch.object(update, "durable_copy", side_effect=OSError("staging failed")):
                with self.assertRaises(OSError):
                    update.apply(self.root, z, changes, entries)
        tx = update.transaction(self.root)
        self.assertFalse((tx / "journal.json").exists())
        self.assertTrue((tx / "staging.json").exists())
        info = json.loads(self.cli("--archive-preview").stdout)
        self.assertEqual(info["state"], "staging")
        self.assertTrue(info["can_archive"])
        self.assert_files(self.old | self.protected)
        added = self.root / "app/tools/add.py"
        added.write_bytes(b"unexpected file")
        self.assertNotEqual(self.cli("--archive-preview").returncode, 0)
        self.assertNotEqual(self.cli("--archive-transaction", "--expected-transaction", info["identity"]).returncode, 0)
        added.unlink()
        self.assertEqual(self.cli("--archive-transaction", "--expected-transaction", info["identity"]).returncode, 0)

    def test_missing_journal_without_marker_must_not_be_archived(self):
        tx = update.transaction(self.root)
        tx.mkdir()
        info = json.loads(self.cli("--archive-preview").stdout)
        self.assertEqual(info["state"], "unverified")
        self.assertFalse(info["can_archive"])
        self.assertNotEqual(self.cli("--archive-transaction").returncode, 0)
        self.assertTrue(tx.exists())
        self.assert_files(self.old | self.protected)

    def test_committed_changed_file_blocks_archive(self):
        self.assertEqual(self.cli("--apply").returncode, 0)
        (self.root / "app/runtime/changed.dll").write_bytes(b"post-update modification")
        self.assertNotEqual(self.cli("--archive-preview").returncode, 0)
        self.assertNotEqual(self.cli("--archive-transaction").returncode, 0)
        self.assertTrue(update.transaction(self.root).exists())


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
