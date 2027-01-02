# SPDX-License-Identifier: GPL-3.0-or-later
"""Synthetic rollback/setup-boundary acceptance; never executes real game or compiler."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/setup"))
import xc3_setup as setup
import portable_update as update


def portable(version, commit, token):
    files = {
        "xc3-launcher.exe": b"synthetic launcher (never executed)",
        "xc3-isolated.flag": b"synthetic portable",
        "PAYLOAD-VERSION": version.encode(),
        "SOURCE.txt": ("https://github.com/jacobswin/xc3-ns2-recomp/tree/" + commit).encode(),
        "app/.payload": json.dumps({"version": version, "commit": commit}).encode(),
        "app/tools/python/python.exe": b"synthetic sentinel",
        "app/tools/build/zig/zig.exe": b"synthetic sentinel",
        "app/tools/python/Lib/site-packages/nxrecomp/program.py": b"# synthetic lifter " + token,
        "app/runtime/xc3_rt.lib": b"synthetic import library " + token,
        "app/runtime/xc3_rt.dll": b"synthetic runtime " + token,
        "app/xc3/sites/sites-main.txt": b"# dummy sites " + token,
        "app/xc3/src/xc3_stub.cpp": b"// dummy entry " + token,
        "app/tools/spirv_harness/translator.dll": b"synthetic shader tool " + token,
    }
    files["SHA256SUMS"] = "".join(f"{hashlib.sha256(data).hexdigest()}  {name}\n"
                                   for name, data in sorted(files.items())).encode()
    return files


class RollbackSetupBoundary(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="xc3-rollback-synthetic-")
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.install = self.base / "install"
        self.payload = self.install / "app"
        self.bundle = self.base / "candidate.zip"
        old_commit, new_commit = "a" * 40, "b" * 40
        self.old = portable("0.1.0", old_commit, b"old")
        self.new = portable("0.2.0", new_commit, b"new")
        for name, data in self.old.items():
            self.write(name, data)
        with zipfile.ZipFile(self.bundle, "w") as z:
            for name, data in self.new.items():
                z.writestr("XC3-Test-" + new_commit[:7] + "/" + name, data)
        # Synthetic disjoint profile roots, including an external save root akin to a custom profile.
        self.jacob = self.write("save/Jacob/slot.dat", b"Jacob synthetic save")
        self.rey = self.base / "external_profiles/Rey/slot.dat"
        self.rey.parent.mkdir(parents=True)
        self.rey.write_bytes(b"Rey synthetic save")
        self.settings = self.write("nxrt.ini", b"[game]\nprofile=synthetic\n")
        self.profiles = [self.jacob, self.rey, self.settings]
        self.profile_hashes = self.hashes(self.profiles)
        self.generated = [
            self.install / "xc3_boot.exe", self.install / "xc3_rt.dll",
            self.install / "shader_cache/spirv/results.tsv", self.install / "shader_cache/spirv/a.spv",
            self.install / "build/prefilled", setup.manifest_path(self.install),
        ]
        for module in setup.MODULES:
            self.write("exefs/" + module, b"not a real game module:" + module.encode())
            self.generated.append(self.install / "build/lift" / module / ("module_" + module + ".cpp"))
        self.simulate_finish_setup(b"old")
        self.old_generated = self.hashes(self.generated)
        self.assertTrue(self.gate()["ok"])

    def write(self, name, data):
        path = self.install / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def hashes(self, paths):
        return {str(path): update.digest(path) for path in paths}

    def assert_profiles_unchanged(self):
        self.assertEqual(self.hashes(self.profiles), self.profile_hashes)
        self.assertNotEqual(update.digest(self.jacob), update.digest(self.rey))

    def assert_payload(self, expected, version, commit):
        for name in ("PAYLOAD-VERSION", "app/.payload", "SOURCE.txt", "SHA256SUMS"):
            self.assertEqual((self.install / name).read_bytes(), expected[name], name)
        self.assertEqual((self.install / "PAYLOAD-VERSION").read_bytes().decode(), version)
        self.assertEqual(json.loads((self.payload / ".payload").read_text())["commit"], commit)
        self.assertEqual(json.loads((self.payload / ".payload").read_text())["version"], version)

    def gate(self):
        # Real fingerprint, runtime DLL sync and cache check. CPU variant fixed so dummy Zig never runs.
        return setup.check_package_manifest(self.payload, self.install, cpu_var="synthetic",
                                            seed_legacy=False, package=True)

    def simulate_finish_setup(self, token):
        # Deliberately simulate compiler/cache outputs; no real game or executable is executed.
        self.write("xc3_boot.exe", b"synthetic local executable " + token)
        self.write("xc3_rt.dll", (self.payload / "runtime/xc3_rt.dll").read_bytes())
        self.write("shader_cache/spirv/results.tsv", b"synthetic shader list " + token)
        self.write("shader_cache/spirv/a.spv", b"synthetic shader " + token)
        self.write("build/prefilled", b"synthetic prefill " + token)
        for module in setup.MODULES:
            self.write("build/lift/" + module + "/module_" + module + ".cpp", b"// synthetic " + token)
        lift = setup.lift_inputs_hash(self.payload, self.install / "exefs")
        rtlib = self.payload / "runtime/xc3_rt.lib"
        shaders = setup.shader_inputs_hash(self.payload, self.install)
        setup.save_install_manifest(self.install, {
            "lift": lift, "link": setup.link_inputs_hash(self.payload, self.install, rtlib, lift, "synthetic"),
            "runtime_dlls": ["xc3_rt.dll"], "shaders": shaders,
            "prefill": setup.prefill_inputs_hash(shaders), "shader_count": 1,
        })

    def cli(self, *args):
        cmd = [sys.executable, "-B", str(ROOT / "tools/setup/portable_update.py"),
               "--install", str(self.install), "--bundle", str(self.bundle),
               "--expected-sha256", update.digest(self.bundle), *args]
        result = subprocess.run(cmd, capture_output=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def assert_stale(self):
        result = self.gate()
        self.assertFalse(result["ok"], result)
        self.assertTrue(result["upgrade_needed"], result)
        self.assertEqual(result["stale_steps"], ["lift", "link", "shaders"], result)

    def test_rollback_before_finish_upgrade_preserves_consistent_old_generated_outputs(self):
        self.cli("--apply")
        self.assert_payload(self.new, "0.2.0", "b" * 40)
        self.assertEqual(self.hashes(self.generated), self.old_generated)
        self.assert_profiles_unchanged()
        self.assert_stale()  # New package, old generated inputs; do not allow Play yet.
        self.cli("--rollback")
        self.assert_payload(self.old, "0.1.0", "a" * 40)
        self.assertEqual(self.hashes(self.generated), self.old_generated)
        self.assert_profiles_unchanged()
        self.assertTrue(self.gate()["ok"])  # Consistent old generated state recovered without rebuild.

    def test_rollback_after_finish_upgrade_requires_old_setup_not_restoration_of_new_outputs(self):
        self.cli("--apply")
        self.assert_stale()
        self.simulate_finish_setup(b"new")
        self.assertTrue(self.gate()["ok"])
        self.assert_payload(self.new, "0.2.0", "b" * 40)
        new_generated = self.hashes(self.generated)
        self.assertTrue(all(new_generated[k] != v for k, v in self.old_generated.items()))
        self.assert_profiles_unchanged()

        self.cli("--rollback")
        self.assert_payload(self.old, "0.1.0", "a" * 40)
        # Payload rollback intentionally leaves newer generated artifacts/cache/manifest untouched.
        self.assertEqual(self.hashes(self.generated), new_generated)
        self.assert_profiles_unchanged()
        self.assert_stale()  # Existing real setup fingerprint gate detects old/new mismatch.

        self.simulate_finish_setup(b"old")
        self.assertTrue(self.gate()["ok"])
        self.assert_payload(self.old, "0.1.0", "a" * 40)
        self.assertEqual(self.hashes(self.generated), self.old_generated)
        self.assert_profiles_unchanged()


if __name__ == "__main__":
    unittest.main()
