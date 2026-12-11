#!/usr/bin/env python3
"""
Service health checker.

Reads a list of HTTP endpoints from a JSON file, calls each one, and reports
status code, response time and whether it passed. Exits with code 1 if any
check fails, so it can run in cron, CI or a monitoring agent.

Uses only the Python standard library.

Usage:
    python health_check.py --config services.json
    python health_check.py --config services.json --timeout 5 --json
"""

import argparse
import json
import sys
import time
import urllib.error
import urllib.request


def check_service(name, url, expected_status, max_latency_ms, timeout):
    """Call one endpoint and return a result dict."""
    result = {
        "name": name,
        "url": url,
        "status": None,
        "latency_ms": None,
        "healthy": False,
        "reason": "",
    }
    start = time.perf_counter()
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "health-check/1.0"})
        with urllib.request.urlopen(request, timeout=timeout) as response:
            result["status"] = response.status
    except urllib.error.HTTPError as err:
        # The server answered, but with an error code.
        result["status"] = err.code
    except Exception as err:  # timeout, DNS failure, connection refused, TLS error
        result["latency_ms"] = round((time.perf_counter() - start) * 1000)
        result["reason"] = f"no response: {type(err).__name__}: {err}"
        return result

    result["latency_ms"] = round((time.perf_counter() - start) * 1000)

    if result["status"] != expected_status:
        result["reason"] = f"expected status {expected_status}, got {result['status']}"
    elif result["latency_ms"] > max_latency_ms:
        result["reason"] = f"slow: {result['latency_ms']} ms > {max_latency_ms} ms limit"
    else:
        result["healthy"] = True
        result["reason"] = "ok"
    return result


def load_config(path):
    with open(path, encoding="utf-8") as f:
        config = json.load(f)
    if "services" not in config or not config["services"]:
        raise ValueError(f"{path} has no 'services' list")
    return config["services"]


def print_table(results, only_failures=False):
    print(f"{'SERVICE':<22} {'STATUS':<8} {'LATENCY':<10} {'RESULT':<8} REASON")
    print("-" * 80)
    for r in results:
        if only_failures and r["healthy"]:
            continue
        status = r["status"] if r["status"] is not None else "-"
        latency = f"{r['latency_ms']} ms" if r["latency_ms"] is not None else "-"
        verdict = "PASS" if r["healthy"] else "FAIL"
        print(f"{r['name']:<22} {str(status):<8} {latency:<10} {verdict:<8} {r['reason']}")
    failed = sum(1 for r in results if not r["healthy"])
    print("-" * 80)
    print(f"{len(results) - failed} passed, {failed} failed")


def main():
    parser = argparse.ArgumentParser(description="Check HTTP health endpoints.")
    parser.add_argument("--config", default="services.json", help="path to the services JSON file")
    parser.add_argument("--timeout", type=float, default=10, help="seconds to wait per request")
    parser.add_argument("--json", action="store_true", help="print results as JSON instead of a table")
    parser.add_argument("--only-failures", action="store_true", help="show only failed checks in the table")
    args = parser.parse_args()

    try:
        services = load_config(args.config)
    except (OSError, ValueError, json.JSONDecodeError) as err:
        print(f"Could not read config: {err}", file=sys.stderr)
        return 2

    results = [
        check_service(
            name=s["name"],
            url=s["url"],
            expected_status=s.get("expected_status", 200),
            max_latency_ms=s.get("max_latency_ms", 2000),
            timeout=args.timeout,
        )
        for s in services
    ]

    if args.json:
        print(json.dumps(results, indent=2))
    else:
        print_table(results, only_failures=args.only_failures)

    return 0 if all(r["healthy"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
