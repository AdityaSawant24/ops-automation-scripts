# Health check

Calls a list of HTTP endpoints and reports status code, response time and pass/fail for each one. It exits with code `1` when any check fails, so it can run from cron, a CI pipeline or a monitoring agent and raise an alert.

## Why

Most production incidents are first noticed as "the endpoint is down or slow". A scripted check with a latency limit catches both, and gives the on-call engineer a clear table instead of a guess.

## Run it

```bash
python health_check.py --config services.json
```

Example output:

```
SERVICE                STATUS   LATENCY    RESULT   REASON
--------------------------------------------------------------------------------
github-status          200      182 ms     PASS     ok
python-org             200      241 ms     PASS     ok
httpbin-500-demo       500      310 ms     FAIL     expected status 200, got 500
--------------------------------------------------------------------------------
2 passed, 1 failed
```

The third service fails on purpose, to show what a failure looks like.

Options:

| Flag | Default | What it does |
|---|---|---|
| `--config` | `services.json` | File listing the endpoints to check |
| `--timeout` | `10` | Seconds to wait for each request |
| `--json` | off | Print results as JSON, for piping into other tools |
| `--only-failures` | off | Show only failed checks in the table. The summary and exit code still count every check |

## Config format

```json
{
  "services": [
    {"name": "my-api", "url": "https://example.com/health", "expected_status": 200, "max_latency_ms": 2000}
  ]
}
```

`expected_status` defaults to 200 and `max_latency_ms` to 2000.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | All checks passed |
| 1 | At least one check failed |
| 2 | The config file could not be read |

## Ideas to extend it

- Send failures to Slack or a webhook
- Run checks in parallel with `concurrent.futures`
- Export results as Prometheus metrics
