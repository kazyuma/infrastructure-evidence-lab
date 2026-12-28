import copy
from pathlib import Path
import json
import subprocess
import sys
import unittest
from infra_demo import analyze, assess_storage, assess_backup, timestamp

HERE = Path(__file__).parent
AT = timestamp("2030-04-15T12:15:00Z")


class InfrastructureTests(unittest.TestCase):
    def setUp(self):
        self.payload = json.loads((HERE / "sample_telemetry.json").read_text())

    def test_sample_distinguishes_evidence(self):
        report = analyze(self.payload, AT)
        for line in ("snapshot   VERIFIED", "integrity  VERIFIED", "restore    UNKNOWN", "ACTION REQUIRED", "INCOMPLETE"):
            self.assertIn(line, report)

    def test_freshness_boundary(self):
        for when, expected in [("12:45:00", "CURRENT"), ("12:45:01", "STALE")]:
            self.assertIn("Freshness: " + expected,
                          analyze(self.payload, timestamp(f"2030-04-15T{when}Z")))

    def test_stale_never_claims_current_health(self):
        report = analyze(self.payload, timestamp("2030-04-15T15:00:00Z"))
        self.assertNotIn("VERIFIED", report)
        self.assertNotIn("CRITICAL", report)
        self.assertIn("INCOMPLETE", report)

    def test_future_and_missing_reports(self):
        for value, name in [(None, "MISSING"), ("2030-04-16T00:00:00Z", "FUTURE"), ("tomorrow", "INVALID")]:
            payload = copy.deepcopy(self.payload)
            payload["collected_utc"] = value
            report = analyze(payload, AT)
            self.assertIn("Freshness: " + name, report)
            self.assertNotIn("VERIFIED", report)

    def test_storage_zero_thresholds_and_types(self):
        for value, expected in [(0, "NORMAL"), (79.9, "NORMAL"), (80, "WARNING"), (90, "CRITICAL"),
                                (100, "CRITICAL"), (None, "UNKNOWN"), (False, "UNKNOWN"),
                                ("0", "UNKNOWN"), (-1, "UNKNOWN"), (101, "UNKNOWN"),
                                (float("nan"), "UNKNOWN")]:
            with self.subTest(value=value):
                self.assertEqual(assess_storage(value, True)[0], expected)

    def test_failed_backup_is_independent(self):
        self.payload["backup"]["integrity"]["result"] = "FAIL"
        report = analyze(self.payload, AT)
        self.assertIn("snapshot   VERIFIED", report)
        self.assertIn("integrity  FAILED", report)
        self.assertIn("restore    UNKNOWN", report)

    def test_backup_future_missing_and_expired(self):
        for record in [None, {"result": "PASS"}, {"result": "PASS", "observed_utc": "2030-04-16T00:00:00Z"},
                       {"result": "PASS", "observed_utc": "2030-04-13T12:00:00Z"},
                       {"result": "MAYBE", "observed_utc": "2030-04-15T12:00:00Z"}]:
            self.assertEqual(assess_backup(record, AT, 24, True)[0], "UNKNOWN")

    def test_absent_sections(self):
        report = analyze({"collected_utc": "2030-04-15T12:00:00Z"}, AT)
        self.assertIn("no storage observations", report)
        self.assertNotIn("NO FLAGS", report)

    def test_timezones(self):
        self.assertEqual(timestamp("2030-04-15T08:15:00-04:00"), AT)
        with self.assertRaises(ValueError):
            timestamp("2030-04-15T12:15:00")

    def test_cli_matches_saved_report(self):
        result = subprocess.run([sys.executable, str(HERE / "infra_demo.py"),
                                 str(HERE / "sample_telemetry.json"), "--as-of", "2030-04-15T12:15:00Z"],
                                capture_output=True, text=True, check=True)
        self.assertEqual(result.stdout, (HERE / "DEMO_REPORT.txt").read_text())

    def test_cli_rejects_naive_clock(self):
        result = subprocess.run([sys.executable, str(HERE / "infra_demo.py"),
                                 str(HERE / "sample_telemetry.json"), "--as-of", "2030-04-15T12:15:00"],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("requires a timezone", result.stderr)


if __name__ == "__main__":
    unittest.main()
