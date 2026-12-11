import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "spend_report", Path(__file__).with_name("spend_report.py")
)
REPORT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(REPORT)
FIXTURE = Path(__file__).parents[1] / "fixtures" / "ledger.json"
PRICING = {"fixture-model": {"input": 2, "output": 10, "cacheRead": 0.5}}


class SpendReportTests(unittest.TestCase):
    def ledger(self):
        return json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_estimate_deduplicates_history_and_exposes_budget_alert(self):
        ledger = self.ledger()
        out, history = REPORT.report(ledger, PRICING, ledger, key_budget=3)
        self.assertEqual(out["totals"]["rows"], 1)
        self.assertAlmostEqual(out["totals"]["estimatedCost"], 3.25)
        self.assertFalse(out["totals"]["partial"])
        self.assertEqual(len(out["alerts"]), 1)
        self.assertEqual(len(history["issue-example"]), 1)

    def test_missing_metrics_and_unpriced_model_are_not_zero_usage(self):
        ledger = self.ledger()
        row = ledger["issue-example"][0]
        row.pop("prompt")
        row["model"] = "unknown-model"
        out, _ = REPORT.report(ledger, {**PRICING, "default": PRICING["fixture-model"]}, {})
        self.assertIsNone(out["totals"]["prompt"])
        self.assertIsNone(out["totals"]["cacheHitRatio"])
        self.assertTrue(out["totals"]["partial"])
        self.assertEqual(out["totals"]["unpricedRows"], 1)

    def test_conflicting_duplicate_does_not_silently_keep_history(self):
        history = self.ledger()
        ledger = self.ledger()
        ledger["issue-example"][0]["completion"] = 2
        with self.assertRaisesRegex(ValueError, "conflicting duplicate"):
            REPORT.report(ledger, PRICING, history)

    def test_invalid_measurements_timestamps_and_shapes_fail(self):
        for value in (-1, True, float("nan"), float("inf"), "10"):
            with self.subTest(value=value):
                ledger = self.ledger()
                ledger["issue-example"][0]["prompt"] = value
                with self.assertRaises(ValueError):
                    REPORT.report(ledger, PRICING, {})
        ledger = self.ledger()
        ledger["issue-example"][0]["at"] = "2026-12-11T08:00:00"
        with self.assertRaisesRegex(ValueError, "timezone"):
            REPORT.report(ledger, PRICING, {})
        with self.assertRaisesRegex(ValueError, "row list"):
            REPORT.report({"key": {}}, PRICING, {})

    def test_explicit_missing_pricing_and_input_overwrite_fail(self):
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / "missing.json"
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(REPORT.main(["--ledger", str(FIXTURE), "--pricing", str(missing)]), 2)
                self.assertEqual(REPORT.main(["--ledger", str(FIXTURE), "--output", str(FIXTURE)]), 2)

    def test_output_and_history_writes_are_explicit_and_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            history = root / "history.json"
            pricing = root / "pricing.json"
            output = root / "output.json"
            history.write_text("{}", encoding="utf-8")
            pricing.write_text(json.dumps(PRICING), encoding="utf-8")
            result = REPORT.main([
                "--ledger", str(FIXTURE), "--pricing", str(pricing),
                "--history", str(history), "--write-history", "--output", str(output),
            ])
            self.assertEqual(result, 0)
            self.assertEqual(json.loads(output.read_text())["totals"]["rows"], 1)
            self.assertEqual(len(json.loads(history.read_text())["issue-example"]), 1)

    def test_day_bucket_uses_utc_not_original_offset(self):
        ledger = self.ledger()
        ledger["issue-example"][0]["at"] = "2026-12-11T00:30:00+02:00"
        out, _ = REPORT.report(ledger, PRICING, {})
        self.assertEqual(list(out["byDay"]), ["2026-12-10"])


if __name__ == "__main__":
    unittest.main()
