#!/usr/bin/env python3
"""
Certificate expiry and disk usage check.

Two of the most common causes of avoidable outages are an expired TLS
certificate and a full disk. This script checks both and reports
OK / WARN / CRIT for each item.

  - TLS certificates: connects to each host and reads how many days are left
  - Disk usage: checks how full each path's filesystem is

Exits with code 1 if anything is WARN or CRIT, so it can drive an alert.
Uses only the Python standard library.

Usage:
    python expiry_and_disk_check.py --hosts github.com python.org --paths /
    python expiry_and_disk_check.py --hosts example.com --cert-warn-days 30 --cert-crit-days 7 \
        --paths / /var --disk-warn 80 --disk-crit 90
"""

import argparse
import shutil
import socket
import ssl
import sys
from collections import Counter
from datetime import datetime, timezone


def cert_days_left(host, port=443, timeout=10):
    """Return days until the certificate for host:port expires."""
    context = ssl.create_default_context()
    with socket.create_connection((host, port), timeout=timeout) as sock:
        with context.wrap_socket(sock, server_hostname=host) as tls:
            cert = tls.getpeercert()
    expires = datetime.fromtimestamp(ssl.cert_time_to_seconds(cert["notAfter"]), tz=timezone.utc)
    return (expires - datetime.now(timezone.utc)).days, expires


def check_certs(hosts, warn_days, crit_days):
    results = []
    for host in hosts:
        try:
            days, expires = cert_days_left(host)
        except Exception as err:  # DNS, connection, TLS errors
            results.append(("CRIT", f"cert  {host:<28} could not check: {type(err).__name__}: {err}"))
            continue
        if days <= crit_days:
            level = "CRIT"
        elif days <= warn_days:
            level = "WARN"
        else:
            level = "OK"
        results.append((level, f"cert  {host:<28} {days:>4} days left (expires {expires:%Y-%m-%d})"))
    return results


def check_disks(paths, warn_pct, crit_pct):
    results = []
    for path in paths:
        try:
            usage = shutil.disk_usage(path)
        except OSError as err:
            results.append(("CRIT", f"disk  {path:<28} could not check: {err}"))
            continue
        used_pct = usage.used / usage.total * 100
        free_gb = usage.free / 1024**3
        if used_pct >= crit_pct:
            level = "CRIT"
        elif used_pct >= warn_pct:
            level = "WARN"
        else:
            level = "OK"
        results.append((level, f"disk  {path:<28} {used_pct:5.1f}% used, {free_gb:.1f} GB free"))
    return results


def main():
    parser = argparse.ArgumentParser(description="Check TLS certificate expiry and disk usage.")
    parser.add_argument("--hosts", nargs="*", default=[], help="hosts whose TLS certificate to check")
    parser.add_argument("--paths", nargs="*", default=[], help="filesystem paths to check, e.g. / or C:\\")
    parser.add_argument("--cert-warn-days", type=int, default=30)
    parser.add_argument("--cert-crit-days", type=int, default=7)
    parser.add_argument("--disk-warn", type=float, default=80, help="percent used that counts as WARN")
    parser.add_argument("--disk-crit", type=float, default=90, help="percent used that counts as CRIT")
    args = parser.parse_args()

    if not args.hosts and not args.paths:
        parser.error("give at least one --hosts or --paths value")

    results = check_certs(args.hosts, args.cert_warn_days, args.cert_crit_days)
    results += check_disks(args.paths, args.disk_warn, args.disk_crit)

    for level, line in results:
        print(f"[{level:<4}] {line}")

    counts = Counter(level for level, _ in results)
    problems = counts["WARN"] + counts["CRIT"]
    print(f"\n{counts['OK']} OK, {counts['WARN']} WARN, {counts['CRIT']} CRIT")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
