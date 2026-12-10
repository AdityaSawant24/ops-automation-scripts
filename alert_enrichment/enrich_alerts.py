#!/usr/bin/env python3
"""
Alert enrichment.

Takes raw monitoring alerts and adds the context an on-call engineer needs
before a ticket is created:
  - owning team, escalation contact and runbook link (from a service catalog)
  - any deployment to that service shortly before the alert (a likely cause)
  - a priority, worked out from the service tier and the alert severity

Uses only the Python standard library.

Usage:
    python enrich_alerts.py
    python enrich_alerts.py --alerts sample_alerts.json --catalog service_catalog.json \
        --deployments deployments.json --window-minutes 60 --out enriched_alerts.json
"""

import argparse
import json
import sys
from datetime import datetime, timedelta

# Priority by (service tier, alert severity). Tier 1 = most business-critical.
PRIORITY_MATRIX = {
    (1, "critical"): "P1", (1, "warning"): "P2", (1, "info"): "P4",
    (2, "critical"): "P2", (2, "warning"): "P3", (2, "info"): "P4",
    (3, "critical"): "P3", (3, "warning"): "P4", (3, "info"): "P4",
}


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def parse_time(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def recent_deployments(service, alert_time, deployments, window):
    """Deployments to this service in the window before the alert, newest first."""
    found = []
    for d in deployments:
        if d["service"] != service:
            continue
        deployed_at = parse_time(d["deployed_at"])
        if alert_time - window <= deployed_at <= alert_time:
            minutes_before = int((alert_time - deployed_at).total_seconds() // 60)
            found.append({**d, "minutes_before_alert": minutes_before})
    return sorted(found, key=lambda d: d["minutes_before_alert"])


def enrich(alert, catalog, deployments, window):
    service = alert["service"]
    info = catalog.get(service)
    alert_time = parse_time(alert["timestamp"])
    severity = alert.get("severity", "warning").lower()

    enriched = dict(alert)
    if info is None:
        # Unknown service: still pass the alert on, but make the gap visible.
        enriched.update({
            "owner_team": "UNKNOWN - add to service catalog",
            "escalation": None,
            "runbook": None,
            "tier": None,
            "priority": "P3",
        })
    else:
        enriched.update({
            "owner_team": info["owner_team"],
            "escalation": info["escalation"],
            "runbook": info["runbook"],
            "tier": info["tier"],
            "priority": PRIORITY_MATRIX.get((info["tier"], severity), "P3"),
        })

    deploys = recent_deployments(service, alert_time, deployments, window)
    enriched["recent_deployments"] = deploys
    enriched["likely_cause"] = (
        f"Deployment {deploys[0]['version']} {deploys[0]['minutes_before_alert']} min before alert"
        if deploys else None
    )
    return enriched


def print_summary(enriched_alerts):
    for a in enriched_alerts:
        print(f"[{a['priority']}] {a['service']}: {a['title']}")
        print(f"     team:     {a['owner_team']}")
        if a["escalation"]:
            print(f"     escalate: {a['escalation']}")
        if a["runbook"]:
            print(f"     runbook:  {a['runbook']}")
        if a["likely_cause"]:
            print(f"     check:    {a['likely_cause']}")
        print()


def main():
    parser = argparse.ArgumentParser(description="Add owner, runbook and deployment context to alerts.")
    parser.add_argument("--alerts", default="sample_alerts.json")
    parser.add_argument("--catalog", default="service_catalog.json")
    parser.add_argument("--deployments", default="deployments.json")
    parser.add_argument("--window-minutes", type=int, default=60,
                        help="how far back to look for deployments before each alert")
    parser.add_argument("--out", default="enriched_alerts.json", help="where to write the enriched alerts")
    args = parser.parse_args()

    try:
        alerts = load_json(args.alerts)
        catalog = load_json(args.catalog)
        deployments = load_json(args.deployments)
    except (OSError, json.JSONDecodeError) as err:
        print(f"Could not read input: {err}", file=sys.stderr)
        return 2

    window = timedelta(minutes=args.window_minutes)
    enriched_alerts = [enrich(a, catalog, deployments, window) for a in alerts]
    enriched_alerts.sort(key=lambda a: a["priority"])

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(enriched_alerts, f, indent=2)

    print_summary(enriched_alerts)
    print(f"Wrote {len(enriched_alerts)} enriched alerts to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
