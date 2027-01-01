# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise the read-only Windows link report with synthetic append-only logs."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

CHECKER = Path(__file__).resolve().parents[1] / 'run' / 'Get-XC3Evidence.ps1'
COMMIT = 'cafe123' + '0' * 33
START = '[01:02:03] STEP: doctor\n[01:02:04] STEP: link\n'


@unittest.skipUnless(shutil.which('pwsh'), 'requires PowerShell 7')
class TestLinkReport(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / 'xc3_test'
        (self.root / 'app').mkdir(parents=True)
        (self.root / 'setup').mkdir()
        (self.root / 'xc3-isolated.flag').touch()
        (self.root / 'app/.payload').write_text(json.dumps({'commit': COMMIT, 'from': 'validation'}))
        (self.root / 'SOURCE.txt').write_text(
            f'Windows x64 test build from https://github.com/jacobswin/xc3-ns2-recomp/tree/{COMMIT}\n')

    def report(self, *args, reject=False):
        result = subprocess.run(['pwsh', '-NoProfile', '-File', str(CHECKER), '-Run', str(self.root), *args],
                                capture_output=True, text=True, timeout=30)
        if reject:
            self.assertNotEqual(result.returncode, 0)
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn('private', result.stdout)
        self.assertNotIn(str(self.root), result.stdout)
        return json.loads(result.stdout)

    def test_previous_failure_separate_from_retry(self):
        log = (START + '[01:02:05]   compiling 17 of 20 file(s), 8 at a time (3 module PCH)\n'
               'private.cpp failed: LLVM ERROR: out of memory\n'
               '[01:02:06] STEP: link FAILED 2s compiling private.cpp failed\n'
               'error: Setting up... failed (exit code: 1). private\n'
               '--- setup: dump exefs private\n> python.exe private\n')
        (self.root / 'setup.log').write_text(log)
        (self.root / 'setup/setup.log').write_text(log + START +
            '  $ C:/private/zig.exe c++ -target x86_64-windows-gnu @private/objects.rsp\n'
            'ld.lld: error: undefined symbol: private\n[01:03:22]   command exited 1 (full output in private)\n'
            '[01:03:22] STEP: link FAILED 78s the exe did not link\n')
        r = self.report('-LinkOnly')
        self.assertIsNone(r['LauncherLog']['Current'])
        old = r['LauncherLog']['PreviousFailure']
        self.assertEqual((old['Stage'], old['Cause'], old['Jobs'], old['PCH'], old['SetupExit']),
                         ('Compile', 'Memory', 8, 3, 1))
        new = r['EngineLog']['Current']
        self.assertEqual((new['Stage'], new['Cause'], new['Exit']), ('Link', 'MissingSymbol', 1))

    def test_exception_and_unrelated_later_output(self):
        (self.root / 'setup.log').write_text(
            START + 'OSError: [WinError 1455] private\nerror: Setting up... failed (exit code: 1).\n')
        (self.root / 'setup/setup.log').write_text(
            START + '[01:03:00] STEP: link done 56s\n[01:03:00] STEP: shaders\nerror: out of memory\n')
        r = self.report('-LinkOnly')
        self.assertEqual(r['LauncherLog']['Current']['WinError'], 1455)
        self.assertEqual(r['LauncherLog']['Current']['Cause'], 'Memory')
        self.assertEqual(r['EngineLog']['Current']['Cause'], 'Unknown')
        self.assertEqual(r['EngineLog']['Current']['Result'], 'Done')

    def test_renamed_folder_requires_matching_markers_and_link_mode(self):
        self.report(reject=True)
        (self.root / 'SOURCE.txt').write_text('unrelated')
        self.report('-LinkOnly', reject=True)
