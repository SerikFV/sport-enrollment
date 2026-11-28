import json
import unittest
from datetime import date

from delivery_metrics import summarize, timestamp
from dora_metrics import summarize as dora
from finance import forecast, monthly_plan
from pm_assistant import verify


class ReportingTests(unittest.TestCase):
    def test_financial_scenarios(self):
        self.assertEqual(sum(row["planned_kzt"] for row in monthly_plan()), 240000)
        self.assertEqual(forecast()[-1]["cumulative_tco"], 360000)
        self.assertEqual(forecast()[-1]["cumulative_roi_pct"], 350)
        self.assertEqual(forecast(1.3)[-1]["cumulative_roi_pct"], 246.15)
        self.assertEqual(forecast(benefit_multiplier=0.5)[-1]["cumulative_roi_pct"], 125)

    def test_sprint_boundaries_and_reopening(self):
        events = [(timestamp(at), key, state) for at, key, state in [
            ("2026-11-01T00:00:00Z", "1", "In Progress"),
            ("2026-11-02T00:00:00Z", "1", "Done"),
            ("2026-11-02T01:00:00Z", "2", "In Progress"),
            ("2026-11-03T00:00:00Z", "2", "Done"),
            ("2026-11-04T00:00:00Z", "2", "In Progress"),
            ("2026-11-05T00:00:00Z", "2", "Done"),
        ]]
        result = summarize(events, date(2026, 11, 2), date(2026, 11, 5))
        self.assertEqual(result["done_issue_ids"], ["1"])
        self.assertEqual(result["wip_at_end"], 1)
        self.assertEqual(result["cycle_time_hours_median"], 24)
        self.assertEqual(len(result["cfd"]), 3)

    def test_dora_ignores_ci_and_reports_missing_metrics(self):
        result = dora([{"environment": "ci"}], date(2026, 11, 1), date(2026, 11, 8))
        self.assertEqual(result["deployment_count"], 0)
        self.assertIsNone(result["change_failure_rate_pct"])
        self.assertIsNone(result["time_to_restore_hours_median"])

    def test_pm_rejects_changed_claims(self):
        statements = ["Бекітілді: 1.", "Басқа есеп жоқ."]
        self.assertEqual(verify(json.dumps(statements[::-1]), statements), (statements[::-1], []))
        verified, errors = verify(json.dumps(["Бекітілді: 2.", statements[1]]), statements)
        self.assertIsNone(verified)
        self.assertTrue(errors)
