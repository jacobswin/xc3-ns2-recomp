#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Summarize one local PresentMon capture without printing file paths or row contents."""
import argparse
import csv
import json
import math
from pathlib import Path, PureWindowsPath
import statistics

COLUMNS = {"present": "MsBetweenPresents", "display": "MsBetweenDisplayChange"}


def report(stream, metric="present", target=60):
    rows = csv.DictReader(stream)
    column = COLUMNS[metric]
    if not rows.fieldnames or column not in rows.fieldnames:
        raise ValueError(f"Missing {column}. Use PresentMon v1 CSV metrics.")
    samples = []
    skipped = 0
    streams = set()
    for row in rows:
        if "Application" in row and PureWindowsPath(row["Application"] or "").name.lower() != "xc3_boot.exe":
            continue
        try:
            ms = float(row[column])
        except (TypeError, ValueError):
            ms = 0
        if not math.isfinite(ms) or ms <= 0:
            skipped += 1
            continue
        streams.add((row.get("ProcessID"), row.get("SwapChainAddress")))
        if len(streams) > 1:
            raise ValueError("Capture a single process and swap chain per run.")
        samples.append(ms)
    if not samples:
        raise ValueError("No valid positive frame intervals for this capture.")
    samples.sort()
    n = len(samples)
    mean = statistics.fmean(samples)
    # Nearest-rank percentiles. The reciprocal of P99 is not a mean of the slowest 1%.
    return {
        "metric": column,
        "samples": n,
        "skipped_intervals": skipped,
        "mean_fps": round(1000 / mean, 3),
        "mean_ms": round(mean, 3),
        **{f"p{q}_ms": round(samples[math.ceil(n * q / 100) - 1], 3) for q in (50, 95, 99)},
        "max_ms": round(samples[-1], 3),
        "target_fps": target,
        "over_two_frame_budgets": sum(ms > 2000 / target for ms in samples),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--metric", choices=COLUMNS, default="present")
    parser.add_argument("--target", type=int, choices=[30, 60, 90, 120, 144, 165, 240], default=60)
    args = parser.parse_args()
    try:
        with args.capture.open(encoding="utf-8-sig", newline="") as stream:
            result = report(stream, args.metric, args.target)
    except (OSError, UnicodeError, csv.Error):
        parser.error("Cannot read the capture. Use a local UTF-8 CSV.")
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
