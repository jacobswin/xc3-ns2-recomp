# SPDX-License-Identifier: GPL-3.0-or-later
from io import StringIO
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "perf"))
from frame_report import report


class FrameReportTest(unittest.TestCase):
    def test_nearest_rank_and_frame_budget(self):
        data = "MsBetweenPresents\n" + "10\n" * 95 + "25\n" * 3 + "40\n100\n"
        stats = report(StringIO(data))
        self.assertEqual([stats[k] for k in ("p50_ms", "p95_ms", "p99_ms", "max_ms")], [10, 10, 40, 100])
        self.assertEqual(stats["over_two_frame_budgets"], 2)
        self.assertAlmostEqual(stats["mean_fps"], 100000 / 1165, places=3)

    def test_filter_non_game_and_separate_display_timing(self):
        data = ("Application,MsBetweenPresents,MsBetweenDisplayChange\n"
                "other.exe,1,1\n"
                "C:\\private\\xc3_boot.exe,16,8\nXC3_BOOT.EXE,16,NA\n")
        stats = report(StringIO(data), "display", 120)
        self.assertEqual(stats["samples"], 1)
        self.assertEqual(stats["skipped_intervals"], 1)
        self.assertEqual(stats["mean_fps"], 125)
        self.assertNotIn("private", str(stats))
        self.assertEqual(report(StringIO(data))["mean_fps"], 62.5)

    def test_reject_missing_invalid_and_mixed_streams(self):
        for data in ["FPS\n60", "MsBetweenPresents\nNaN\n0\n-1\ninf",
                     "ProcessID,MsBetweenPresents\n1,12\n2,14",
                     "SwapChainAddress,MsBetweenPresents\nA,12\nB,14"]:
            with self.subTest(data=data), self.assertRaises(ValueError):
                report(StringIO(data))
