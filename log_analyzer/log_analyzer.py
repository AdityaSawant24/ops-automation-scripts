#!/usr/bin/env python3
"""
Log analyzer.

Reads an application log and summarizes it for incident triage:
  - count of lines by level (INFO, WARN, ERROR, ...)
  - top error messages, with IDs and numbers masked so similar errors group together
  - errors per minute, with minutes above a threshold flagged as spikes
  - which services produced the most errors

Expected line format (common in Java/Python apps):
    2026-03-15 14:30:02 ERROR [payment-service] Timeout calling bank-api after 3000 ms (txn=8f3a2c)

Uses only the Python standard library.

Usage:
    python log_analyzer.py sample.log
    python log_analyzer.py sample.log --top 5 --spike-threshold 4
"""

import argparse
import re
import sys
from collections import Counter

LINE_PATTERN = re.compile(
    r"^(?P<date>\d{4}-\d{2}-\d{2}) (?P<time>\d{2}:\d{2}):\d{2}\s+"
    r"(?P<level>[A-Z]+)\s+\[(?P<service>[^\]]+)\]\s+(?P<message>.*)$"
)

ERROR_LEVELS = {"ERROR", "FATAL", "CRITICAL"}

# Different apps spell the same level differently. Map them to one name.
LEVEL_ALIASES = {"WARNING": "WARN", "ERR": "ERROR", "CRIT": "CRITICAL"}


def normalize(message):
    """Mask the parts of a message that change every time (ids, numbers),
    so 'timeout after 3000 ms (txn=8f3a2c)' and 'timeout after 3100 ms (txn=91bd0e)'
    count as the same error."""
    message = re.sub(r"=\s*[\w-]+", "=<id>", message)               # key=value ids
    message = re.sub(r"\b[0-9a-f]{6,}\b", "<hex>", message)          # hex ids
    message = re.sub(r"\b\d+(\.\d+)?\b", "<n>", message)             # numbers
    return message.strip()


def analyze(lines):
    levels = Counter()
    error_messages = Counter()
    errors_per_minute = Counter()
    errors_by_service = Counter()
    unparsed = 0

    for line in lines:
        match = LINE_PATTERN.match(line.rstrip("\n"))
        if not match:
            if line.strip():
                unparsed += 1
            continue
        level = LEVEL_ALIASES.get(match["level"], match["level"])
        levels[level] += 1
        if level in ERROR_LEVELS:
            error_messages[normalize(match["message"])] += 1
            errors_per_minute[f"{match['date']} {match['time']}"] += 1
            errors_by_service[match["service"]] += 1

    return levels, error_messages, errors_per_minute, errors_by_service, unparsed


def print_report(levels, error_messages, errors_per_minute, errors_by_service,
                 unparsed, top, spike_threshold):
    total = sum(levels.values())
    print(f"Lines parsed: {total}" + (f"  (skipped {unparsed} unparsed lines)" if unparsed else ""))
    print()

    print("== Lines by level ==")
    for level, count in levels.most_common():
        print(f"  {level:<8} {count:>5}")
    print()

    print(f"== Top {top} error messages ==")
    if not error_messages:
        print("  No errors found.")
    for message, count in error_messages.most_common(top):
        print(f"  {count:>4} x  {message}")
    print()

    print("== Errors by service ==")
    for service, count in errors_by_service.most_common():
        print(f"  {service:<24} {count:>4}")
    print()

    print(f"== Errors per minute (spike = {spike_threshold} or more) ==")
    for minute in sorted(errors_per_minute):
        count = errors_per_minute[minute]
        bar = "#" * count
        flag = "  <-- SPIKE" if count >= spike_threshold else ""
        print(f"  {minute}  {count:>3} {bar}{flag}")


def main():
    parser = argparse.ArgumentParser(description="Summarize an application log for triage.")
    parser.add_argument("logfile", help="path to the log file")
    parser.add_argument("--top", type=int, default=5, help="how many top error messages to show")
    parser.add_argument("--spike-threshold", type=int, default=4,
                        help="errors in one minute that count as a spike")
    args = parser.parse_args()

    try:
        with open(args.logfile, encoding="utf-8", errors="replace") as f:
            results = analyze(f)
    except OSError as err:
        print(f"Could not read log file: {err}", file=sys.stderr)
        return 2

    print_report(*results, top=args.top, spike_threshold=args.spike_threshold)
    return 0


if __name__ == "__main__":
    sys.exit(main())
