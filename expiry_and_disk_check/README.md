# Certificate expiry and disk check

Checks two of the most common causes of avoidable outages: TLS certificates about to expire, and disks filling up. Each item is reported as OK, WARN or CRIT, and the script exits with code `1` if anything needs attention.

## Why

An expired certificate or a full log partition can take down a healthy service in seconds, and both are completely predictable. A daily check with sensible thresholds turns them into a planned task instead of a 2 a.m. incident.

## Run it

```bash
python expiry_and_disk_check.py --hosts github.com python.org --paths /
```

On Windows, check a drive with `--paths C:\`.

Example output:

```
[WARN] cert  github.com                     29 days left (expires 2027-01-09)
[OK  ] cert  python.org                    142 days left (expires 2027-05-01)
[OK  ] disk  /                              4.8% used, 60.0 GB free

2 OK, 1 need attention
```

## Thresholds

| Flag | Default | Meaning |
|---|---|---|
| `--cert-warn-days` | `30` | WARN when a certificate has this many days left or fewer |
| `--cert-crit-days` | `7` | CRIT when it has this many days left or fewer |
| `--disk-warn` | `80` | WARN when a disk is this % full or more |
| `--disk-crit` | `90` | CRIT when it is this % full or more |

A host that cannot be reached, or a path that does not exist, is reported as CRIT. A check that silently fails is worse than no check.

## Run it on a schedule

Linux or macOS (cron, every day at 08:00):

```
0 8 * * * /usr/bin/python3 /path/to/expiry_and_disk_check.py --hosts example.com --paths / >> /var/log/expiry_check.log 2>&1
```

On Windows, use Task Scheduler with the same command.

## Ideas to extend it

- Read hosts and paths from a config file
- Check certificates on non-standard ports (`host:8443`)
- Predict when a disk will be full from its growth over the last 7 days
