"""Read-only, synthetic infrastructure evidence interpreter."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

FRESH_MINUTES = 45
BACKUP_MAX_HOURS = {"snapshot": 24, "integrity": 48, "restore": 168}


def timestamp(value):
    if not isinstance(value, str):
        raise ValueError("timestamp must be ISO 8601 text")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.utcoffset() is None:
        raise ValueError("timestamp requires a timezone")
    return parsed.astimezone(timezone.utc)


def utc_label(value):
    return value.isoformat().replace("+00:00", "Z")


def age(value, as_of):
    if value is None:
        return None, "MISSING"
    try:
        parsed = timestamp(value)
    except (ValueError, TypeError, OverflowError):
        return None, "INVALID"
    delta = (as_of - parsed).total_seconds() / 60
    return (delta, "PRESENT") if delta >= 0 else (None, "FUTURE")


def assess_backup(record, as_of, max_hours, current):
    if not current or not isinstance(record, dict):
        return "UNKNOWN", "telemetry unavailable or not current"
    minutes, state = age(record.get("observed_utc"), as_of)
    verdict = record.get("result")
    if state != "PRESENT":
        return "UNKNOWN", f"evidence timestamp {state.lower()}"
    if verdict not in ("PASS", "FAIL"):
        return "UNKNOWN", "no valid result"
    if minutes > max_hours * 60:
        return "UNKNOWN", f"{verdict} evidence expired ({minutes / 60:.1f}h old)"
    return ("FAILED" if verdict == "FAIL" else "VERIFIED",
            f"{minutes / 60:.1f}h old; maximum {max_hours}h")


def assess_storage(value, current):
    if not current:
        return "UNKNOWN", "telemetry unavailable or not current"
    if isinstance(value, bool) or not isinstance(value, (float, int)) or not 0 <= value <= 100:
        return "UNKNOWN", "missing or invalid observed percentage"
    status = "CRITICAL" if value >= 90 else "WARNING" if value >= 80 else "NORMAL"
    return status, f"{value:g}% used"


def analyze(payload, as_of):
    if not isinstance(payload, dict):
        raise ValueError("report root must be an object")
    if as_of.utcoffset() is None:
        raise ValueError("analysis clock requires a timezone")
    minutes, state = age(payload.get("collected_utc"), as_of)
    freshness = ("CURRENT" if minutes <= FRESH_MINUTES else "STALE") if state == "PRESENT" else state
    current = freshness == "CURRENT"
    lines = [
        "INFRASTRUCTURE EVIDENCE REVIEW | SYNTHETIC DEMO",
        f"As of: {utc_label(as_of.astimezone(timezone.utc))}",
        f"Collected: {utc_label(timestamp(payload['collected_utc'])) if state == 'PRESENT' else 'unknown'}",
        f"Freshness: {freshness}" + (f" ({minutes:.1f}m old; limit {FRESH_MINUTES}m)" if minutes is not None else ""),
        "", "BACKUP EVIDENCE (independent checks)",
    ]
    backup = payload.get("backup")
    if not isinstance(backup, dict):
        backup = {}
    statuses = []
    for key, max_hours in BACKUP_MAX_HOURS.items():
        status, detail = assess_backup(backup.get(key), as_of, max_hours, current)
        statuses.append(status)
        lines.append(f"  {key:<10} {status:<10} {detail}")
    lines.extend(["", "STORAGE CAPACITY (observed percentage used)"])
    storage = payload.get("storage")
    if not isinstance(storage, dict) or not storage:
        lines.append("  UNKNOWN    no storage observations")
        statuses.append("UNKNOWN")
    else:
        # Names are data, not commands or paths.
        for label, value in sorted(storage.items()):
            status, detail = assess_storage(value, current)
            statuses.append(status)
            lines.append(f"  {label!r:<20} {status:<10} {detail}")
    lines.extend(["", "REVIEW"])
    if any(s in ("CRITICAL", "FAILED") for s in statuses):
        lines.append("  ACTION REQUIRED: inspect critical or failed evidence.")
    if "WARNING" in statuses:
        lines.append("  WARNING: review capacity before it becomes critical.")
    if not current or "UNKNOWN" in statuses:
        lines.append("  INCOMPLETE: obtain fresh, missing, or valid evidence.")
    if current and all(s in ("NORMAL", "VERIFIED") for s in statuses):
        lines.append("  NO FLAGS in supplied evidence; this is not a recovery guarantee.")
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="synthetic input JSON")
    parser.add_argument("--as-of", required=True, help="explicit timezone-aware ISO 8601 clock")
    args = parser.parse_args(argv)
    try:
        reference = timestamp(args.as_of)
        payload = json.loads(args.report.read_text(encoding="utf-8"))
        print(analyze(payload, reference), end="")
    except (OSError, ValueError, OverflowError) as exc:
        parser.exit(2, f"Input rejected: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
