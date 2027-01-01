# SPDX-License-Identifier: GPL-3.0-or-later
"""Fault injection at the compiler/installer boundary. All data is synthetic and local."""
import importlib.util
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

SPEC = importlib.util.spec_from_file_location("link_engine", Path(__file__).parents[1] / "setup/xc3_setup.py")
setup = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(setup)


class LinkRecoveryTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.exe = self.root / "app.exe"
        self.exe.write_bytes(b"previous")
        self.runner = Mock(dry=False, start_error="")
        self.obj = self.root / "sample.o"
        self.source = self.root / "c_0000.cpp"
        self.source.write_text("int sample() { return 1; }", encoding="utf-8")

    def test_detect_partial_or_wrong_architecture_cache(self):
        for contents in (b"", b"garbage", bytes(60),
                         struct.pack("<HHIIIH", 0x8664, 1, 0, 60, 1, 0).ljust(60, b"\0")):
            self.obj.write_bytes(contents)
            self.assertFalse(setup._object_ready(self.obj))
        self.obj.write_bytes(struct.pack("<HHIIIH", 0x8664, 1, 0, 60, 1, 0).ljust(78, b"\0"))
        self.assertTrue(setup._object_ready(self.obj))

    def test_failed_compile_keeps_existing_file(self):
        self.obj.write_bytes(b"previous")

        def compiler(cmd, **kwargs):
            Path(cmd[-1]).write_bytes(b"incomplete")
            return subprocess.CompletedProcess(cmd, 1, stderr="error: source syntax")

        with patch.object(setup.subprocess, "run", side_effect=compiler):
            code, message = setup._compile_to_file(["zig"], self.obj, self.root)
        self.assertEqual((code, message), (1, "error: source syntax"))
        self.assertEqual(self.obj.read_bytes(), b"previous")
        self.assertFalse(list(self.root.glob(".xc-*")))

    def test_recover_only_failed_object_without_pch(self):
        other = self.root / "good.cpp"
        todo = [(self.source, self.obj), (other, self.root / "good.o")]
        for error in ("out of memory", "PCH file was invalid", "AccessDenied", ""):
            calls = []

            def compiler(cmd, output, cwd):
                calls.append((cmd, output))
                if output == self.obj and "-include-pch" in cmd:
                    return 1, error
                return 0, ""

            with self.subTest(error=error), patch.object(setup, "_compile_to_file", side_effect=compiler):
                failure = setup._compile_pending(self.runner, todo, ["zig"], self.root, self.root,
                                                 {self.root.name: "test.pch"}, 2)
                self.assertFalse(failure)
                self.assertEqual([o for _, o in calls].count(todo[1][1]), 1)
                self.assertEqual(len(calls), 3)
                self.assertEqual(calls[-1][1], self.obj)
                self.assertNotIn("-include-pch", calls[-1][0])

    def test_non_transient_error_does_not_retry(self):
        for detail in ("invalid syntax", "NoSpaceLeft", "undefined symbol: f", "unresolved external",
                       "duplicate symbol: x", "file not found"):
            with self.subTest(detail=detail), patch.object(setup, "_compile_to_file", return_value=(1, detail)) as tool:
                self.assertIn("failed", setup._compile_pending(self.runner, [(self.source, self.obj)], ["zig"],
                                                              self.root, self.root, {}, 1))
                tool.assert_called_once()

    def test_invalid_or_incomplete_executable_never_replaces_previous(self):
        def link(cmd, on_line):
            Path(cmd[-1]).write_bytes(b"partial")
            return 0

        self.runner.run.side_effect = link
        self.assertIn("incomplete", setup._link_to_staging(self.runner, ["zig"], self.exe))
        self.assertEqual(self.exe.read_bytes(), b"previous")

    def test_transient_link_failure_retries_in_a_new_directory(self):
        def link(cmd, on_line):
            output = Path(cmd[-1])
            self.assertEqual(self.exe.read_bytes(), b"previous")
            if self.runner.run.call_count == 1:
                on_line("lld-link: error: out of memory")
                output.write_bytes(b"partial")
                return 1
            output.write_bytes(b"new")
            return 0

        self.runner.run.side_effect = link
        with patch.object(setup, "pe_imported_symbols", return_value=["symbol"]), \
             patch.object(setup, "clear_high_entropy_va", return_value=False), patch.object(setup.time, "sleep"):
            self.assertFalse(setup._link_to_staging(self.runner, ["zig"], self.exe))
        first, second = self.runner.run.call_args_list
        self.assertNotEqual(first.args[0][-1], second.args[0][-1])
        self.assertEqual(self.exe.read_bytes(), b"new")
        self.assertFalse(list(self.root.glob(".xc-*")))

    def test_link_retry_is_bounded_and_real_errors_stop(self):
        for reason, attempts in (("access is denied", 2), ("undefined reference", 1), ("", 2)):
            self.runner.run.reset_mock()

            def link(cmd, on_line):
                on_line(reason)
                return 1

            self.runner.run.side_effect = link
            with self.subTest(reason=reason), patch.object(setup.time, "sleep"):
                self.assertIn("did not link", setup._link_to_staging(self.runner, ["zig"], self.exe))
                self.assertEqual(self.runner.run.call_count, attempts)
                self.assertEqual(self.exe.read_bytes(), b"previous")

    def test_brief_file_lock_retries_and_persistent_lock_preserves_previous(self):
        source = self.root / "source"
        source.write_bytes(b"new")
        replace = setup.os.replace
        attempts = []

        def transient(src, dest):
            attempts.append(dest)
            if len(attempts) < 3:
                raise PermissionError("temporarily locked")
            return replace(src, dest)

        with patch.object(setup.time, "sleep"), patch.object(setup.os, "replace", side_effect=transient):
            setup._copy_runtime_file(source, self.exe)
            self.assertEqual(self.exe.read_bytes(), b"new")
            self.assertEqual(len(attempts), 3)
        source.write_bytes(b"next")
        with patch.object(setup.time, "sleep"), patch.object(setup.os, "replace", side_effect=PermissionError) as publish:
            with self.assertRaises(PermissionError):
                setup._copy_runtime_file(source, self.exe)
            self.assertEqual(publish.call_count, 5)
        self.assertEqual(self.exe.read_bytes(), b"new")

    def test_reused_matching_runtime_is_not_rewritten(self):
        source = self.root / "source"
        source.write_bytes(self.exe.read_bytes())
        with patch.object(setup.shutil, "copy2") as copy:
            setup._copy_runtime_file(source, self.exe)
            copy.assert_not_called()

    def test_io_error_records_failure_in_step_status(self):
        with patch.object(setup, "_step_link_package", side_effect=PermissionError("locked")):
            setup.step_link_package(self.runner, None, None, None, None, 1)
        args = self.runner.end_step.call_args.args
        self.assertEqual(args[0], "link")
        self.assertFalse(args[2])
        self.assertIn("locked", args[3])
