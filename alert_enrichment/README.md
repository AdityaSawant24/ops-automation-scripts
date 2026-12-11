# Alert enrichment

Adds the context an on-call engineer needs to raw monitoring alerts, before a ticket is created: the owning team, who to escalate to, the runbook link, any deployment shortly before the alert, and a priority based on how critical the service is.

## Why

A bare alert says *what* broke. The engineer then spends the first 10–20 minutes of an incident finding out who owns the service, where the runbook is and whether anything was just deployed. Enriching alerts automatically takes that work off the critical path and is one of the most reliable ways to cut mean time to resolve (MTTR).

## Run it

```bash
python enrich_alerts.py
```

Output with the sample data:

```
[P1] payment-service: Error rate above 5% for 5 minutes
     team:     Payments Platform
     escalate: payments-oncall@example.com
     runbook:  https://wiki.example.com/runbooks/payment-service
     check:    Deployment v2.14.0 14 min before alert

[P3] order-service: p95 latency above 1500 ms
     team:     Orders
     ...

[P2] recommendation-api: Pod restarts above 5 in 10 minutes (OOMKilled)
     team:     Personalization
     escalate: personalization-oncall@example.com
     runbook:  https://wiki.example.com/runbooks/recommendation-api
     check:    Deployment v1.8.0 25 min before alert

[P4] reporting-service: Nightly export finished late
     ...

Wrote 4 enriched alerts to enriched_alerts.json
```

Note the two things it catches:

- The P1 payment alert came 14 minutes after a deployment, so the deployment is the first thing to check.
- `recommendation-api` was missing from the service catalog at first. Its alert still went through, marked `UNKNOWN - add to service catalog` instead of being dropped. It has since been added as a tier 2 service.

## Inputs

| File | What it holds |
|---|---|
| `sample_alerts.json` | Raw alerts: id, timestamp, service, severity, title |
| `service_catalog.json` | Per service: owner team, escalation contact, runbook URL, tier (1 = most critical) |
| `deployments.json` | Recent deployments: service, version, time |

All data is made up for this demo.

## Priority rules

| Tier \ Severity | critical | warning | info |
|---|---|---|---|
| 1 | P1 | P2 | P4 |
| 2 | P2 | P3 | P4 |
| 3 | P3 | P4 | P4 |

Unknown services default to P3. Change `PRIORITY_MATRIX` in the script to match your own rules.

## Options

| Flag | Default | What it does |
|---|---|---|
| `--alerts` | `sample_alerts.json` | Raw alerts file |
| `--catalog` | `service_catalog.json` | Service catalog file |
| `--deployments` | `deployments.json` | Deployments file |
| `--window-minutes` | `60` | How far back to look for deployments |
| `--out` | `enriched_alerts.json` | Output file |

## Ideas to extend it

- Pull deployments from the GitHub Actions API instead of a file
- Create tickets through the ServiceNow or Jira REST API
- Group alerts for the same service within a few minutes into one incident
