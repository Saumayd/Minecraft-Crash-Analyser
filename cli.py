#!/usr/bin/env python3
"""
Minecraft Crash Log Analyzer - CLI

Usage:
    python cli.py path/to/crash-report.txt
    python cli.py path/to/latest.log
    cat crash.txt | python cli.py -
"""

import sys
import argparse
import json

from mc_crash_analyzer import analyze, format_report


def main():
    parser = argparse.ArgumentParser(description="Analyze a Minecraft crash log and suggest fixes.")
    parser.add_argument("logfile", help="Path to crash-report/latest.log, or '-' to read from stdin")
    parser.add_argument("--json", action="store_true", help="Output raw JSON instead of a formatted report")
    args = parser.parse_args()

    if args.logfile == "-":
        text = sys.stdin.read()
    else:
        with open(args.logfile, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()

    result = analyze(text)

    if args.json:
        # rules contain lambdas, strip before serializing
        serializable = dict(result)
        serializable["matches"] = [
            {k: v for k, v in m.items() if k != "match"} for m in result["matches"]
        ]
        print(json.dumps(serializable, indent=2))
    else:
        print(format_report(result))


if __name__ == "__main__":
    main()
