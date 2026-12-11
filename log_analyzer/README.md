# Log analyzer

Summarizes an application log for incident triage: how many lines at each level, which errors repeat most, which services produce them, and which minutes had an error spike.

## Why

During an incident, the first question is "what changed, and when?". Scrolling through thousands of log lines is slow. This script answers it in one screen. It masks IDs and numbers so that the same error with a different transaction ID counts as one error, not hundreds.

## Run it

```bash
python log_analyzer.py sample.log
```

`sample.log` is a generated 20-minute log with a burst of payment timeouts between 14:11 and 14:13. Output:

```
Lines parsed: 168

== Lines by level ==
  INFO       118
  ERROR       31
  WARN        19

== Top 5 error messages ==
    21 x  Timeout calling bank-api after <n> ms (txn=<id>)
     4 x  NullPointerException in StockUpdater.apply (sku=<id>)
     3 x  Token validation failed for user_id=<id>
     3 x  Failed to write order to database: connection refused (order_id=<id>)

== Errors by service ==
  payment-service            21
  inventory-service           4
  ...

== Errors per minute (spike = 4 or more) ==
  2026-03-15 14:08    1 #
  2026-03-15 14:11    7 #######  <-- SPIKE
  2026-03-15 14:12    7 #######  <-- SPIKE
  2026-03-15 14:13    7 #######  <-- SPIKE
  2026-03-15 14:15    1 #
```

In one screen it shows that payment-service timeouts to bank-api caused the spike, and when it started and stopped.

Options:

| Flag | Default | What it does |
|---|---|---|
| `--top` | `5` | How many top error messages to list |
| `--spike-threshold` | `4` | Errors in one minute that count as a spike |

## Log format

```
2026-03-15 14:30:02 ERROR [payment-service] Timeout calling bank-api after 3000 ms (txn=8f3a2c)
```

Date, time, level, service in square brackets, then the message. Lines in other formats are skipped and counted. To support another format, change `LINE_PATTERN` at the top of the script.

Level spellings are merged before counting: `WARNING` counts as `WARN`, `ERR` as `ERROR` and `CRIT` as `CRITICAL`. Add more in `LEVEL_ALIASES`.

## Ideas to extend it

- Read JSON logs (one object per line)
- Compare two time windows: before and after a deployment
- Use a rolling baseline instead of a fixed spike threshold
