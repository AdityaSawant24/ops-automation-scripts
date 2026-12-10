# Ops automation scripts

Small, dependency-free Python tools for the routine checks and triage work of production operations: health checks, log triage, alert enrichment, and certificate and disk monitoring.

Each tool is a single script that runs with Python 3.9+ and nothing else installed. The two check tools (health_check and expiry_and_disk_check) exit with a non-zero code on problems, so they can be dropped into cron, a CI pipeline or a monitoring agent as is.

| Tool | What it does | Operations problem it addresses |
|---|---|---|
| [health_check](health_check/) | Calls HTTP endpoints and checks status code and latency | Detecting outages and slowdowns |
| [log_analyzer](log_analyzer/) | Summarizes a log: levels, top errors, errors per service, per-minute spikes | Finding what broke and when during an incident |
| [alert_enrichment](alert_enrichment/) | Adds owner, runbook, recent deployments and priority to raw alerts | Cutting the time from alert to the right person (MTTR) |
| [expiry_and_disk_check](expiry_and_disk_check/) | Flags TLS certificates near expiry and disks near full | Preventing two common avoidable outages |

## Quick start

```bash
git clone https://github.com/AdityaSawant24/ops-automation-scripts.git
cd ops-automation-scripts

python log_analyzer/log_analyzer.py log_analyzer/sample.log
python expiry_and_disk_check/expiry_and_disk_check.py --hosts github.com --paths /
```

The health check and alert enrichment scripts read their config from their own folder, so run them from there:

```bash
cd health_check && python health_check.py
cd ../alert_enrichment && python enrich_alerts.py
```

Each folder has its own README with example output and options.

## Design choices

- **Standard library only.** No install step, so the scripts run on any server that has Python.
- **Exit codes mean something.** For the check tools, `0` = all good, `1` = something needs attention, `2` = bad input. That is what lets a scheduler or pipeline act on the result. The two triage tools return `0` when the report runs and `2` on bad input.- **Failures are loud.** A host that cannot be reached or a service missing from the catalog is reported, never skipped silently.
- **Sample data included.** Every tool runs out of the box on made-up data, so it can be tried without access to real systems.

## Roadmap

- [ ] Send results to Slack or a webhook
- [ ] Export health and expiry results as Prometheus metrics
- [ ] Package the tools in a Docker image and run them as Kubernetes CronJobs
- [ ] Add unit tests with pytest and run them in GitHub Actions

## License

MIT
