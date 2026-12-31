# SPDX-License-Identifier: GPL-3.0-or-later
"""Synthetic files only. Exercise both the tracked-tree guard and the native archive boundary."""
import contextlib
import hashlib
import io
from pathlib import Path
import struct
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ci"))
import check_no_game_data as guard
import stage_p0 as artifact


def pe(dll=False):
    blob = bytearray(512)
    blob[:2] = b"MZ"
    struct.pack_into("<I", blob, 60, 64)
    struct.pack_into("<4sHH", blob, 64, b"PE\0\0", 0x8664, 1)
    struct.pack_into("<HHH", blob, 84, 240, 0x2002 if dll else 2, 0x20B)
    return bytes(blob)


class P0ArtifactTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def put(self, rel, data=b"test"):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def test_guard_rejects_local_outputs(self):
        for rel in ("prod.keys", "Title.KEYS", "save/slot", "save-backups/manual-123/slot",
                    "config-backups/123-nxrt.ini", "xc3/build/lift/main.cpp",
                    "xc3_boot.exe", "xc3_boot.names", "pipeline_keys.bin", "shader_cache/data", "file.spv"):
            with self.subTest(rel=rel), contextlib.redirect_stdout(io.StringIO()):
                self.put(rel)
                self.assertEqual(guard.main(["--root", str(self.root)]), 1)
                (self.root / rel).unlink()

    def test_wrong_architecture_or_type_rejected(self):
        for data in (pe(True), b"MZ", pe().replace(b"\x64\x86", b"\x4c\x01")):
            with self.assertRaises(ValueError):
                artifact.check_binary("xc3-launcher.exe", data)

    def test_archive_only_takes_named_files_and_has_valid_hashes(self):
        for rel in artifact.NOTICES:
            self.put(rel)
        for port in artifact.CODECS:
            self.put(f"build/vcpkg/installed/x64-windows-static/share/{port}/copyright")
        for rel in artifact.BINARIES:
            self.put(rel, b"!<arch>\n" + bytes(64) if rel.endswith(".lib") else pe(rel.endswith(".dll")))
        self.put("build/p0-dll/xc3_boot.exe", pe())
        self.put("build/p0-dll/shader_cache/private.spv")
        out = self.root / "p0.zip"
        artifact.stage(self.root, out, "a" * 40)
        with zipfile.ZipFile(out) as archive:
            self.assertEqual({n for n in archive.namelist() if not n.startswith("notices/")},
                             {"xc3-launcher.exe", "xc3_rt.dll", "xc3_rt.lib", "SOURCE.txt", "SHA256SUMS"})
            for row in archive.read("SHA256SUMS").decode().splitlines():
                digest, name = row.split("  ")
                self.assertEqual(hashlib.sha256(archive.read(name)).hexdigest(), digest)
        with self.assertRaises(FileExistsError):
            artifact.stage(self.root, out, "b" * 40)
