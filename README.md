# Infrastructure Intelligence | Evidence Review

A small, offline Python demonstration of infrastructure monitoring logic: classify report freshness, interpret independent backup evidence and identify storage pressure without reporting unavailable measurements as healthy.

**Portfolio demonstration only.** Every record, timestamp and storage label in this repository is invented. It does not contain employer or personal infrastructure data, production code, credentials or attachments. The program does not connect to any infrastructure and is not a backup verifier.

## Quick start

Requires Python 3.11 or later; no third-party packages, accounts, services or installation steps.

```bash
python infra_demo.py sample_telemetry.json --as-of 2030-04-15T12:15:00Z
python -m unittest -v
```

The example intentionally uses a fictional future date and an explicit reference clock for deterministic output. See [DEMO_REPORT.txt](DEMO_REPORT.txt) for the full example report.

| Observation | Demonstration finding |
|---|---|
| Collection 15 minutes ago | Current report |
| Snapshot and integrity evidence | Verified against their individual evidence windows |
| Restore evidence older than 7 days | Unknown current restore readiness |
| Archive capacity 94% | Critical |
| Workspace capacity 83% | Warning |
| Empty fixture at 0% | Observed normal, not missing |
| Unreported storage | Unknown |

## How it works

```text
Synthetic JSON -> timestamp / evidence checks -> status classification -> review text
```

The report has three fields: `collected_utc`, an independent `backup` observation map and a `storage` map of percentages used. The backup map recognizes `snapshot`, `integrity` and `restore`, each with its own `observed_utc` timestamp and a `PASS` or `FAIL` result.

All input timestamps require a UTC or explicit offset. The reference clock is mandatory. An unresolved or stale report never produces a current health guarantee. Stale, missing, future relative to the reference clock and invalid timestamps are distinguished. Reports collected exactly 45 minutes ago are current by the demonstration rule; older reports are stale.

Backup evidence expires after independent example windows: 24 hours for snapshots, 48 hours for integrity checks and 168 hours for restores. A timely FAIL is actionable, and unknown evidence never becomes an implicit PASS. A snapshot can be verified while restoration remains unknown.

Storage values must be numbers between 0 and 100 inclusive; 80% triggers WARNING and 90% triggers CRITICAL. Null, invalid values and booleans are UNKNOWN. Zero is an actual observation and is not equivalent to null. Any missing or stale parent report suppresses current storage and backup claims.

## Verification

The unit suite includes deterministic timestamp and boundary checks, stale/future report handling, absent sections, expired/failed backup evidence, 0% versus null, invalid measurement types, UTC-offset handling and actual CLI execution against the saved example. The CLI exits 2 for invalid input files or reference clocks. Valid report analysis exits 0 even when the report contains operational flags; the exit code does not represent infrastructure health.

## Design decisions

- Read-only by design: the analyzer only reads a local JSON file and writes its interpretation to standard output.
- Separate observation, evidence age and interpretation; an artifact existing does not establish recoverability.
- Demonstration thresholds are decision rules, not universal infrastructure policies.
- Deliberately no live agent, external telemetry, firewall, network, or automated remediation.

## Limitations

The program does not authenticate, sign or independently corroborate observations, validate an entire telemetry schema, check evidence chronology against collection time, inspect real backups, perform restoration, detect anomalies over time, forecast capacity, or implement notifications. It never verifies a physical disk, a backup checksum or a disaster recovery objective. A commercial system would additionally need source authentication, schema/version checks, complete expected inventory, evidence lineage, retention, escalation and role-based access controls. A currently passing evidence item is not proof that recovery will succeed.

## Guided interview question

Why should a successful snapshot and a successful integrity check not be reported as a successful restore test? Modify the fictional fixture so integrity fails while snapshot remains current, then run the CLI. Contrast that result with an expired restore record and with a stale entire report. Explain which findings are actionable and which require more evidence rather than a guess.

## Project ownership and development

Andrew VanArman defined the infrastructure evidence-review goal, read-only boundary,
and acceptance priorities. The code and test suite were developed with AI
assistance and reviewed through reproducible, fictional fixtures. This is a
portfolio demonstration, not a claim of independently authored production
infrastructure or an implemented employer system.
